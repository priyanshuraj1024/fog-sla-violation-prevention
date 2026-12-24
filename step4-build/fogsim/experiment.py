"""One run = one workload replayed under one method. Results are appended to a CSV after
every run, and runs already in the file are skipped, so a stopped batch simply resumes."""
import csv
from multiprocessing import Pool
from pathlib import Path

import joblib
import numpy as np

from . import policies as P
from .config import WARMUP_SHARE, CheckConfig, SystemConfig
from .simulator import Simulation
from .trace import Trace
from .workload import make_workload

ROOT = Path(__file__).resolve().parents[1]
TRACE_FILE = ROOT / "data" / "raw" / "trace.npz"
MODEL_DIR = ROOT / "models"
KEY = ("workload", "condition", "cap", "training", "seed", "method")

_models, _trace = {}, None


def load_trace():
    global _trace
    if _trace is None:
        _trace = Trace(TRACE_FILE)
    return _trace


def load_model(kind, training):
    if (kind, training) not in _models:
        _models[kind, training] = joblib.load(MODEL_DIR / f"{kind}_{training}.joblib")
    return _models[kind, training]


def make_policy(method, kind, training, seed):
    """Names such as 'check_w100_m0.05' or 'recal_w200' set the window and margin."""
    name, *options = method.split("_")
    settings = {o[0]: float(o[1:]) for o in options if o[0] in "wm" and o[1:2].isdigit()}
    simple = {"leastloaded": P.LeastLoaded, "cloudonly": P.CloudOnly,
              "perfect": P.PerfectKnowledge, "formula": P.FormulaRisk}
    if name in simple:
        return simple[name]()
    model = load_model(kind, training)
    if name == "learned":
        return P.LearnedOnly(model)
    if name == "average":
        return P.AverageRisk(model)
    window = int(settings.get("w", CheckConfig.window))
    if name == "recal":
        return P.Recalibrating(model, window)
    if name == "check":
        return P.SelfChecking(model, CheckConfig(
            window=window, margin=settings.get("m", CheckConfig.margin),
            probe_share=0.02 if "probe" in options else 0.0,
            shared_evidence="shared" in options, shared_recent="recent" in options, full_feedback="full" in options), seed)
    raise ValueError(method)


def measure(sim):
    w, cfg = sim.w, sim.cfg
    n = len(w)
    response = sim.finish - w.arrival
    missed = ~(response <= w.deadline)  # an unfinished task counts as missed
    index = np.arange(n)
    counted, late = index >= WARMUP_SHARE * n, index >= n // 2
    cloud = sim.target == sim.cloud
    span = np.nanmax(sim.finish)
    speeds = np.array(cfg.fog_speeds)
    low, high = cfg.fog_power_w
    power = low + (high - low) * (speeds - speeds.min()) / np.ptp(speeds)
    busy = np.array([node.busy_time for node in sim.nodes])
    energy = np.sum(power * (busy + cfg.idle_power_ratio * (span - busy)))
    cost = (cfg.cloud_price_per_s * w.work[cloud].sum() / cfg.cloud_speed
            + cfg.cloud_price_per_mb * w.size[cloud].sum() / 1e6)
    row = dict(
        miss_all=missed[counted].mean(), miss_before=missed[counted & ~late].mean(),
        miss_after=missed[late].mean(), mean_response=response[counted].mean(),
        p95_response=np.quantile(response[counted], 0.95),
        p99_response=np.quantile(response[counted], 0.99),
        tardiness=np.maximum(response - w.deadline, 0)[counted].sum(),
        cloud_share=cloud[counted].mean(), cloud_share_after=cloud[late].mean(),
        energy_j_per_task=energy / n, cost_per_task=cost / n,
        fog_utilisation=busy.sum() / (len(busy) * span),
        decision_ms_median=1e3 * np.median(sim.decision_time),
        decision_ms_p95=1e3 * np.quantile(sim.decision_time, 0.95))
    log = getattr(sim.policy, "switch_log", None)
    if log is not None:
        before = [s for s in log if s[0] < w.change_time]
        row |= dict(switches_before=len(before), switches_after=len(log) - len(before),
                    formula_time_before=_formula_share(log, 0, w.change_time, sim.cloud + 1),
                    formula_time_after=_formula_share(log, w.change_time, w.arrival[-1], sim.cloud + 1),
                    cloud_formula_after=_formula_share(
                        [s for s in log if s[1] == sim.cloud], w.change_time, w.arrival[-1], 1))
    return row


def _formula_share(log, start, end, targets):
    """Share of (target x time) in which the formula was in use between start and end."""
    since, total = {}, 0.0
    for t, i, on in list(log) + [(end, i, False) for i in {s[1] for s in log}]:
        if on:
            since[i] = t
        elif i in since:
            total += max(min(t, end) - max(since.pop(i), start), 0.0)
    return total / (targets * (end - start))


def run_one(spec):
    kind, condition, cap, training, seed, method, load = spec
    cfg = SystemConfig(cloud_share_cap=None if cap == "none" else float(cap))
    workload = make_workload(kind, condition, seed, load, cfg,
                             load_trace() if kind != "synthetic" else None)
    policy = make_policy(method, kind, training, seed)
    sim = Simulation(workload, policy, cfg, use_cap=policy.uses_cap).run()
    return dict(zip(KEY, spec)) | {"load": load} | measure(sim)


FIELDS = [*KEY, "load", "miss_all", "miss_before", "miss_after", "mean_response",
          "p95_response", "p99_response", "tardiness", "cloud_share", "cloud_share_after",
          "energy_j_per_task", "cost_per_task", "fog_utilisation", "decision_ms_median",
          "decision_ms_p95", "switches_before", "switches_after", "formula_time_before",
          "formula_time_after", "cloud_formula_after"]


def run_batch(specs, path, workers=4):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if path.exists():
        with open(path, newline="") as f:
            done = {tuple(r[k] for k in KEY) for r in csv.DictReader(f)}
    todo = [s for s in specs if tuple(str(v) for v in s[:len(KEY)]) not in done]
    print(f"{len(specs) - len(todo)} runs already saved, {len(todo)} to do", flush=True)
    new = not path.exists()
    with open(path, "a", newline="") as f, Pool(workers) as pool:
        writer = csv.DictWriter(f, FIELDS, restval="")
        if new:
            writer.writeheader()
        for i, row in enumerate(pool.imap_unordered(run_one, todo, chunksize=1), 1):
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})
            f.flush()
            if i % 100 == 0:
                print(f"{i}/{len(todo)}", flush=True)
