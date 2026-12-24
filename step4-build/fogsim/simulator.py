"""Discrete-event model of the fog nodes, the shared uplink and the cloud (SimPy)."""
import time
from bisect import bisect_right

import numpy as np
import simpy

from .config import SystemConfig

FEATURES = ("run_time", "cv", "slack", "margin", "slack_ratio", "backlog",
            "queue_length", "elapsed", "speed", "is_cloud", "transfer_time", "link_delay")
PLAIN_FEATURES = ("plain_run_time", "plain_cv", "plain_margin", "plain_slack_ratio", "plain_backlog")


class StepFunction:
    """Piecewise-constant value over time, given as [(start, value), ...]."""

    def __init__(self, steps):
        self.times = [t for t, _ in steps]
        self.values = [v for _, v in steps]

    def at(self, t):
        return self.values[bisect_right(self.times, t) - 1]

    def time_to_do(self, start, work):
        """Time at which `work` is finished when started at `start` at this speed."""
        i = bisect_right(self.times, start) - 1
        t = start
        while i + 1 < len(self.times):
            possible = (self.times[i + 1] - t) * self.values[i]
            if possible >= work:
                break
            work -= possible
            i += 1
            t = self.times[i]
        return t + work / self.values[i]


class FogNode:
    """One task at a time, first come first served."""

    def __init__(self, env, true_speed, told_speed, delay, outage=None, notice=0.0):
        self.env, self.delay = env, delay
        self.outage = outage or (np.inf, np.inf)  # (start, end); tasks held then are lost
        self.notice = notice
        self.true_speed, self.told_speed = StepFunction(true_speed), StepFunction(told_speed)
        self.queue = simpy.Store(env)
        self.waiting_estimate = self.waiting_variance = self.waiting_work = 0.0
        self.waiting_plain = self.running_plain = 0.0  # work by the plain averages
        self.waiting = 0
        self.running = None       # (start, estimate, variance, true end)
        self.busy_time = 0.0

    def is_down(self, now):
        return self.outage[0] <= now < self.outage[1]

    def seems_up(self, now):
        """What the scheduler believes; it hears of a failure and of the repair late."""
        return not self.outage[0] + self.notice <= now < self.outage[1] + self.notice

    def is_idle(self):
        return self.running is None and self.waiting == 0

    def put(self, task, estimate, variance, work, plain=0.0):
        if self.is_down(self.env.now):
            return  # lost: it never finishes and counts as missed
        self.waiting += 1
        self.waiting_estimate += estimate
        self.waiting_variance += variance
        self.waiting_work += work
        self.waiting_plain += plain
        self.queue.put((task, estimate, variance, work, plain))

    def serve(self, on_finish):
        while True:
            task, estimate, variance, work, plain = yield self.queue.get()
            self.waiting -= 1
            self.waiting_estimate -= estimate
            self.waiting_variance -= variance
            self.waiting_work -= work
            self.waiting_plain -= plain
            self.running_plain = plain
            start = self.env.now
            end = self.true_speed.time_to_do(start, work)
            self.running = (start, estimate, variance, end)
            down, repaired = self.outage
            if start <= down < end:
                yield self.env.timeout(down - start)
                self.busy_time += down - start
                self.running = None
                self.queue.items.clear()
                self.waiting = 0
                self.waiting_estimate = self.waiting_variance = self.waiting_work = 0.0
                self.waiting_plain = 0.0
                yield self.env.timeout(repaired - down)
                continue
            yield self.env.timeout(end - start)
            self.running = None
            self.busy_time += end - start
            on_finish(task, end + self.delay)

    def observe(self, now):
        """Backlog as the scheduler sees it: (seconds, variance, tasks, elapsed)."""
        speed = self.told_speed.at(now)
        backlog, variance = max(self.waiting_estimate, 0.0), max(self.waiting_variance, 0.0)
        count, elapsed = self.waiting, 0.0
        if self.running:
            start, estimate, var, _ = self.running
            elapsed = now - start
            backlog += max(estimate - elapsed * speed, 0.1 * estimate)
            variance += var
            count += 1
        return backlog / speed, variance / speed ** 2, count, elapsed, speed

    def plain_backlog(self, now):
        speed, work = self.told_speed.at(now), max(self.waiting_plain, 0.0)
        if self.running:
            done = (now - self.running[0]) * speed
            work += max(self.running_plain - done, 0.1 * self.running_plain)
        return work / speed

    def true_finish(self, now, work):
        """When a task put here now would really finish. Hidden from normal schedulers."""
        begin = self.running[3] if self.running else now
        end = self.true_speed.time_to_do(begin, max(self.waiting_work, 0.0) + work)
        if self.is_down(now) or now <= self.outage[0] < end:
            return np.inf
        return end + self.delay


class CloudLink:
    """First-come-first-served uplink in front of a cloud with ample capacity."""

    def __init__(self, env, cfg, delay_steps):
        self.env, self.rate, self.speed = env, cfg.uplink_bytes_per_s, cfg.cloud_speed
        self.delay = StepFunction(delay_steps)
        self.queue = simpy.Store(env)
        self.free_at = 0.0

    def put(self, task, size, work, now, factor):
        self.free_at = max(self.free_at, now) + size / self.rate
        self.queue.put((task, size, work, factor * self.delay.at(now)))

    def serve(self, on_finish):
        while True:
            task, size, work, delay = yield self.queue.get()
            yield self.env.timeout(size / self.rate)
            self.env.process(self._execute(task, work, delay, on_finish))

    def _execute(self, task, work, delay, on_finish):
        yield self.env.timeout(work / self.speed + delay)
        on_finish(task, self.env.now)

    def true_finish(self, now, size, work, factor):
        return (max(self.free_at, now) + size / self.rate + work / self.speed
                + factor * self.delay.at(now))


class Simulation:
    """Replays one workload under one scheduling policy."""

    def __init__(self, workload, policy, cfg=SystemConfig(), use_cap=True):
        self.w, self.policy, self.cfg = workload, policy, cfg
        self.env = simpy.Environment()
        self.cloud = cfg.n_fog  # index of the cloud among the targets
        outages = {i: (start, end) for i, start, end in workload.outages}
        self.nodes = [FogNode(self.env, workload.true_speed[i], workload.told_speed[i],
                              cfg.fog_delay_s[i], outages.get(i), cfg.failure_notice_s)
                      for i in range(cfg.n_fog)]
        self.link = CloudLink(self.env, cfg, workload.cloud_delay)
        n = len(workload)
        self.finish = np.full(n, np.nan)
        self.target = np.full(n, -1)
        self.sent = np.full(n, np.nan)
        self.cap = cfg.cloud_share_cap if use_cap else None
        self.tokens = cfg.cap_burst if self.cap != 0 else 0.0
        self.absolute_deadline = workload.arrival + workload.deadline
        self.pending = []
        self.wake = self.env.event()
        self.decision_time = []

    def observe(self, k):
        """Features of task k for every target, plus the inputs of the formula."""
        w, now, cfg = self.w, self.env.now, self.cfg
        slack = self.absolute_deadline[k] - now
        estimate, cv, size = w.estimate[k], w.cv[k], w.size[k]
        rows, mean, variance, room = [], [], [], []
        for node in self.nodes:
            backlog, var, count, elapsed, speed = node.observe(now)
            run = estimate / speed
            total, left = backlog + run, slack - node.delay
            rows.append((run, cv, slack, left - total, left / total, backlog, count,
                         elapsed, speed, 0.0, 0.0, node.delay))
            mean.append(total); variance.append(var + (cv * run) ** 2); room.append(left)
        backlog = max(self.link.free_at - now, 0.0)
        send, run, delay = size / cfg.uplink_bytes_per_s, estimate / cfg.cloud_speed, self.link.delay.at(now)
        total, left = backlog + send + run, slack - delay
        rows.append((run, cv, slack, left - total, left / total, backlog, 0, 0.0,
                     cfg.cloud_speed, 1.0, send, delay))
        mean.append(total); variance.append((cv * run) ** 2); room.append(left)
        return (np.array(rows, dtype=np.float32), np.array(mean), np.array(variance),
                np.array(room))

    def observe_plain(self, k, features):
        """The same features with the plain averages, for the forest that sees both."""
        w, now = self.w, self.env.now
        run = w.plain_estimate[k] / features[:, 8]
        backlog = np.array([node.plain_backlog(now) for node in self.nodes] + [features[-1, 5]])
        total = backlog + run + features[:, 10]
        left = features[:, 2] - features[:, 11]
        return np.column_stack([run, np.full(len(run), w.plain_cv[k]), left - total,
                                left / total, backlog]).astype(np.float32)

    def true_finish(self, k):
        now, w = self.env.now, self.w
        return np.array([node.true_finish(now, w.work[k]) for node in self.nodes]
                        + [self.link.true_finish(now, w.size[k], w.work[k], w.delay_factor[k])])

    def usable_fog(self):
        """Fog nodes the scheduler believes to be up (all of them if none seems up)."""
        now = self.env.now
        up = [i for i, node in enumerate(self.nodes) if node.seems_up(now)]
        return up or list(range(self.cloud))

    def usable(self):
        return self.usable_fog() + ([self.cloud] if self.cloud_allowed() else [])

    def cloud_allowed(self):
        return self.cap is None or self.tokens >= 1.0

    def _arrivals(self):
        for k, t in enumerate(self.w.arrival):
            if t > self.env.now:
                yield self.env.timeout(t - self.env.now)
            self.pending.append(k)
            if not self.wake.triggered:
                self.wake.succeed()

    def _dispatcher(self):
        step, left = self.cfg.dispatch_interval_s, len(self.w)
        while left:
            if not self.pending:
                self.wake = self.env.event()
                yield self.wake
            tick = (np.floor(self.env.now / step) + 1) * step
            yield self.env.timeout(tick - self.env.now)
            begin = time.perf_counter()
            batch = self.policy.order(self, self.pending)
            spent = (time.perf_counter() - begin) / len(batch)
            self.pending = []
            for position, k in enumerate(batch):
                begin = time.perf_counter()
                target = self.policy.choose(self, k)
                self.decision_time.append(time.perf_counter() - begin + spent)
                if target is None:  # central queue: hold the rest until a node is free
                    self.pending = batch[position:]
                    self.wake = self.env.event()
                    yield self.wake
                    break
                self._send(k, int(target))
                left -= 1

    def _send(self, k, target):
        w = self.w
        if self.cap is not None:
            self.tokens = min(self.tokens + self.cap, self.cfg.cap_burst)
        self.target[k] = target
        self.sent[k] = self.env.now
        if target == self.cloud:
            self.tokens -= 1.0
            self.link.put(k, w.size[k], w.work[k], self.env.now, w.delay_factor[k])
        else:
            e = w.estimate[k]
            plain = 0.0 if w.plain_estimate is None else w.plain_estimate[k]
            self.nodes[target].put(k, e, (w.cv[k] * e) ** 2, w.work[k], plain)

    def _finished(self, k, when):
        self.finish[k] = when
        if self.policy.central_queue and self.pending and not self.wake.triggered:
            self.wake.succeed()

    def notify(self, when, function):
        """Call `function` at time `when`; used for outcomes that become known later."""
        def wait():
            yield self.env.timeout(max(when - self.env.now, 0.0))
            function()
        self.env.process(wait())

    def run(self):
        for node in self.nodes:
            self.env.process(node.serve(self._finished))
        self.env.process(self.link.serve(self._finished))
        self.env.process(self._arrivals())
        self.env.process(self._dispatcher())
        self.policy.start(self)
        self.env.run()
        return self
