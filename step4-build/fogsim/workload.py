"""Task streams. Everything random about a run is drawn here, once per seed, so every
scheduling method replays exactly the same arrivals, sizes, deadlines, durations and
node changes."""
from dataclasses import dataclass, field

import numpy as np

from .config import REFERENCE_MIPS, TASKS_PER_RUN, SystemConfig

SYNTHETIC_CV = 0.5
CLOUD_DELAY_AFTER_C4 = 0.300
SLOWDOWN_FACTOR_C2 = 0.4
ANNOUNCED_MIPS_C3 = (2400.0, 5000.0, 4000.0, 3000.0, 2000.0)
BURST_SWING = {"B1": 0.5, "B2": 0.9}  # arrival rate is (1 + swing) or (1 - swing) times the mean
BURST_PERIOD_S = 10.0                 # mean length of a busy or quiet spell (assumption)


@dataclass
class Workload:
    arrival: np.ndarray    # s
    estimate: np.ndarray   # expected work, s on the reference node
    cv: np.ndarray         # known variation of the work (SD / mean), from training data
    work: np.ndarray       # true work, s on the reference node; hidden from schedulers
    deadline: np.ndarray   # relative deadline, s
    size: np.ndarray       # bytes sent if the task goes to the cloud
    change_time: float
    recover_time: float
    # (time, factor) steps per node: true speed, and the speed the scheduler is told
    true_speed: list = field(default_factory=list)
    told_speed: list = field(default_factory=list)
    cloud_delay: list = field(default_factory=list)
    delay_factor: np.ndarray | None = None        # per-task jitter of the cloud delay
    outages: list = field(default_factory=list)   # (node, start, end)
    # plain average and variation, kept beside the fitted values for the forest that uses both
    plain_estimate: np.ndarray | None = None
    plain_cv: np.ndarray | None = None

    def __len__(self):
        return len(self.arrival)


def lognormal_unit_mean(rng, cv, n):
    s2 = np.log1p(cv ** 2)
    return rng.lognormal(-s2 / 2, np.sqrt(s2), n)


def synthetic_tasks(rng, n, firm_share):
    firm = rng.random(n) < firm_share
    mi = np.where(firm, rng.uniform(1028, 4280, n), rng.uniform(100, 372, n))
    deadline = np.where(firm, rng.uniform(0.5, 2.5, n), rng.uniform(0.1, 0.5, n))
    estimate = mi / REFERENCE_MIPS
    return estimate, np.full(n, SYNTHETIC_CV), estimate * lognormal_unit_mean(rng, SYNTHETIC_CV, n), deadline


def _bursty(rng, gaps, swing):
    """Turn Poisson gaps into on-off arrivals with the same mean rate."""
    arrival = np.cumsum(gaps)
    out, busy, start, passed = np.empty_like(arrival), rng.random() < 0.5, 0.0, 0.0
    i = 0
    while i < len(arrival):
        length = rng.exponential(BURST_PERIOD_S)
        rate = 1 + swing if busy else 1 - swing
        while i < len(arrival) and arrival[i] <= passed + length * rate:
            out[i] = start + (arrival[i] - passed) / rate
            i += 1
        passed += length * rate
        start += length
        busy = not busy
    return np.diff(out, prepend=0.0)


def _scaled_arrivals(starts, work, load, capacity):
    """Keep the real arrival pattern but stretch time so that work / capacity = load."""
    gaps = np.diff(starts, prepend=starts[0])
    span = max(gaps.sum(), 1e-9)
    return gaps * (work.sum() / (load * capacity) / span)


def make_workload(kind, condition, seed, load, cfg=SystemConfig(), trace=None,
                  n=TASKS_PER_RUN, cloud_delay=None, jitter=0.0, draw=0):
    """kind: 'synthetic', 'trace' or 'tracelog'. For the trace, `seed` picks a block of
    invocations. 'tracelog' is the same task stream, but schedulers know each function's
    mean and variation from a log-normal fit instead of the plain average and SD."""
    # `draw` gives new deadlines, data sizes and added noise for the same trace block
    rng = np.random.default_rng([seed, 11, draw] if draw else [seed, 11])
    half = n // 2
    capacity = sum(cfg.fog_speeds)
    if kind == "synthetic":
        first = synthetic_tasks(rng, half, 0.5)
        second = synthetic_tasks(rng, n - half, 0.8 if condition == "C1" else 0.5)
        estimate, cv, work, deadline = (np.concatenate(p) for p in zip(first, second))
        mean_work = 0.5 * (np.mean([1028, 4280]) + np.mean([100, 372])) / REFERENCE_MIPS
        gaps = rng.exponential(mean_work / (load * capacity), n)
        if condition in BURST_SWING:
            gaps = _bursty(np.random.default_rng([seed, 13]), gaps, BURST_SWING[condition])
        elif condition.startswith("N"):
            work = estimate * lognormal_unit_mean(np.random.default_rng([seed, 17]), float(condition[1:]), n)
    elif condition in BURST_SWING or condition.startswith("N"):
        raise ValueError(f"{condition} is defined for synthetic load only")
    elif kind in ("trace", "tracelog"):
        fid, starts, work = trace.block(seed, n)
        plain = None
        if condition == "C1":
            fid2, starts2, work2 = trace.other_mix_block(seed, n)
            gaps = np.concatenate([
                _scaled_arrivals(starts[:half], work[:half], load, capacity),
                _scaled_arrivals(starts2[half:], work2[half:], load, capacity)])
            fid = np.concatenate([fid[:half], fid2[half:]])
            work = np.concatenate([work[:half], work2[half:]])
        else:
            gaps = _scaled_arrivals(starts, work, load, capacity)
        estimate, cv = trace.mean[fid], trace.cv[fid]
        deadline = estimate * rng.uniform(1.5, 5.0, n) + 0.1
        if kind == "tracelog":
            plain = [estimate, cv]
            estimate, cv = trace.log_mean[fid], trace.log_cv[fid]
    else:
        raise ValueError(kind)
    arrival = np.cumsum(gaps)
    size = rng.uniform(0.02e6, 0.30e6, n)  # assumption
    noise = lognormal_unit_mean(rng, 2.0, n)

    work = np.maximum(work, 0.001)
    late = np.arange(n) >= half
    if condition == "C5":
        estimate = np.where(late, 0.2 * estimate, estimate)
        if kind == "tracelog":
            plain[0] = np.where(late, 0.2 * plain[0], plain[0])
        work = np.where(late, 0.2 * work, work)
        deadline = np.where(late, 0.2 * deadline, deadline)
    elif condition == "C6":
        deadline = np.where(late, 0.4 * deadline, deadline)
    elif condition == "C7":
        work = np.where(late, 2.5 * work, work)
    elif condition == "C8":
        # synthetic: variation 0.5 becomes 2; trace: extra noise on the real durations
        base = estimate if kind == "synthetic" else work
        work = np.where(late, base * noise, work)

    t1, t2 = float(arrival[half]), float(arrival[int(0.8 * n)])
    speeds = cfg.fog_speeds
    true_speed = [[(0.0, s)] for s in speeds]
    told_speed = [[(0.0, s)] for s in speeds]
    delay = [(0.0, cfg.cloud_delay_s if cloud_delay is None else cloud_delay)]
    if condition == "C2":
        fast = int(np.argmax(speeds))
        true_speed[fast] += [(t1, SLOWDOWN_FACTOR_C2 * speeds[fast]), (t2, speeds[fast])]
    elif condition == "C3":
        for i in range(cfg.n_fog):
            mips = ANNOUNCED_MIPS_C3[i % len(ANNOUNCED_MIPS_C3)]
            true_speed[i].append((t1, mips / REFERENCE_MIPS))
            told_speed[i].append((t1, mips / REFERENCE_MIPS))
    elif condition == "C4":
        delay.append((t1, CLOUD_DELAY_AFTER_C4))
    down = {"F1": [int(np.argmax(speeds))],
            "F2": [int(np.argmax(speeds)), int(np.argmin(speeds))]}.get(condition, [])
    factor = (lognormal_unit_mean(np.random.default_rng([seed, 19]), jitter, n) if jitter
              else np.ones(n))
    return Workload(arrival, estimate, cv, work, deadline, size, t1, t2, true_speed,
                    told_speed, delay, factor, [(i, t1, t2) for i in down],
                    *(plain if kind == "tracelog" else ()))
