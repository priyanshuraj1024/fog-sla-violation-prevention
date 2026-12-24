"""Simple and published baselines. Table 4 of Test_Plan_v2 lists them; choices marked
(ours) are not given in the source paper."""
from collections import deque

import numpy as np

from .policies import Policy


class CentralQueue(Policy):
    """FCFS or EDF: tasks wait at the scheduler and go to the fastest fog node that is free."""
    central_queue = True

    def __init__(self, by_deadline):
        self.by_deadline = by_deadline

    def order(self, sim, tasks):
        return super().order(sim, tasks) if self.by_deadline else sorted(tasks)

    def choose(self, sim, k):
        now = sim.env.now
        free = [i for i in sim.usable_fog() if sim.nodes[i].is_idle()]
        return max(free, key=lambda i: sim.nodes[i].told_speed.at(now)) if free else None


class RoundRobin(Policy):
    def start(self, sim):
        self.last = -1

    def choose(self, sim, k):
        up = sim.usable_fog()
        self.last = next((i for i in up if i > self.last), up[0])
        return self.last


class GreedyFinish(Policy):
    """Earliest estimated finish over the fog nodes and the cloud."""

    def choose(self, sim, k):
        _, mean, _, room = sim.observe(k)
        return min(sim.usable(), key=lambda i: mean[i] - room[i])


def marginal_energy(sim, run_time):
    """Extra joules of running a task on each fog node instead of leaving it idle."""
    power = np.array(sim.cfg.fog_active_power) * (1 - sim.cfg.idle_power_ratio)
    return power * run_time[:sim.cloud]


class SafeHeuristic(Policy):
    """Safe deadline-aware heuristic in the style of [13]: among nodes expected to meet the
    deadline, lowest equal-weight mix of response time, queue and energy (weights ours)."""

    def choose(self, sim, k):
        features, mean, _, room = sim.observe(k)
        fog = sim.usable_fog()
        safe = [i for i in fog if mean[i] <= room[i]]
        if not safe:
            return min(fog, key=lambda i: mean[i])
        parts = (mean[:sim.cloud], features[:sim.cloud, 6], marginal_energy(sim, features[:, 0]))
        score = sum(p / max(p[safe].max(), 1e-9) for p in parts)
        return min(safe, key=score.__getitem__)


class PSGM(Policy):
    """PSG-M, Azizi et al. [P5], Algorithms 1-4: semi-greedy placement by energy among nodes
    that meet the deadline, repeated from random starts; the best plan for the waiting
    batch is used. alpha = 0.4 and 100 iterations as in the paper. Fog nodes only."""
    alpha, iterations = 0.4, 100

    def __init__(self, seed):
        self.rng = np.random.default_rng([seed, 37])

    def order(self, sim, tasks):
        batch = super().order(sim, tasks)
        fog = np.array(sim.usable_fog())
        run, energy, room = [], [], []
        for k in batch:
            features, mean, _, left = sim.observe(k)
            run.append(features[fog, 0])
            energy.append(marginal_energy(sim, features[:, 0])[fog])
            room.append(left[fog])
        available = (mean - features[:, 0])[fog]
        best = None
        # with a single waiting task every start gives an equally good plan
        for _ in range(self.iterations if len(batch) > 1 else 1):
            plan, met = self._plan(available.copy(), run, energy, room)
            if best is None or met > best[1]:
                best = plan, met
            if met == len(batch):
                break
        self.target = {k: int(fog[i]) for k, i in zip(batch, best[0])}
        return batch

    def _plan(self, available, run, energy, room):
        plan, met = [], 0
        for r, e, left in zip(run, energy, room):
            late = available + r - left
            ok = np.flatnonzero(late <= 0)
            if len(ok):
                shortlist = ok[np.argsort(e[ok], kind="stable")][:1 + int(self.alpha * len(ok))]
                i = shortlist[self.rng.integers(len(shortlist))]
                met += 1
            else:
                i = int(np.argmin(late))
            available[i] += r[i]
            plan.append(i)
        return plan, met

    def choose(self, sim, k):
        return self.target.pop(k)


class TwoStage(Policy):
    """Two-stage orchestrator of [20], after its public code: a neural network per target
    predicts success, a linear regression per target predicts service time; the fastest
    target predicted to succeed is used, or a random one if there is none."""

    def __init__(self, model, seed):
        self.model, self.rng = model, np.random.default_rng([seed, 41])

    def choose(self, sim, k):
        features, *_ = sim.observe(k)
        success, service = self.model(features)
        usable = sim.usable()
        good = [i for i in usable if success[i] >= 0.5]
        return min(good, key=service.__getitem__) if good else self.rng.choice(usable)


class UCTAS(Policy):
    """UCTAS [18] without its thermal part. Targets whose 95% latency bound misses the
    deadline are dropped; the lowest weighted score wins. Weights are those of the paper,
    rescaled after removing the thermal term. The risk term (bound / deadline), the rule
    when no target qualifies and the cloud's energy (fog average) are ours."""
    weights = dict(latency=0.375, energy=0.25, risk=0.3125, width=0.0625)
    recalibrate_s, min_outcomes = 300.0, 20

    def __init__(self, model):
        self.model = model

    def start(self, sim):
        self.offset = self.model.offset.copy()
        self.recent = [deque() for _ in self.offset]
        self.next_update = self.recalibrate_s

    def choose(self, sim, k):
        now = sim.env.now
        if now >= self.next_update:
            self._recalibrate(now)
        features, *_ = sim.observe(k)
        log_latency = self.model.log_latency(features)
        latency, bound = np.exp(log_latency), np.exp(log_latency + self.offset)
        slack = max(sim.absolute_deadline[k] - now, 1e-9)
        energy = marginal_energy(sim, features[:, 0])
        energy = np.append(energy, energy.mean())
        w = self.weights
        score = (w["latency"] * latency / slack + w["energy"] * energy / energy.max()
                 + w["risk"] * bound / slack + w["width"] * (bound - latency) / slack)
        usable = sim.usable()
        good = [i for i in usable if bound[i] <= slack]
        target = min(good, key=score.__getitem__) if good else min(usable, key=bound.__getitem__)
        finish = sim.true_finish(k)[target]
        if np.isfinite(finish):  # the latency is learned only when the task completes
            residual = np.log(finish - now) - log_latency[target]
            sim.notify(finish, lambda: self.recent[target].append((sim.env.now, residual)))
        return target

    def _recalibrate(self, now):
        self.next_update = now + self.recalibrate_s
        for i, seen in enumerate(self.recent):
            while seen and seen[0][0] < now - self.recalibrate_s:
                seen.popleft()
            if len(seen) >= self.min_outcomes:
                self.offset[i] = conformal_offset([r for _, r in seen])


def conformal_offset(residuals, coverage=0.95):
    """One-sided split conformal bound."""
    n = len(residuals)
    return float(np.quantile(residuals, min(np.ceil((n + 1) * coverage) / n, 1.0), method="higher"))
