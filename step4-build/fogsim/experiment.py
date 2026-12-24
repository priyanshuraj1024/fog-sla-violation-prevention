"""One run = one workload replayed under one method. Results are appended to a CSV after
every run, and runs already in the file are skipped, so a stopped batch simply resumes."""
import csv
from dataclasses import asdict, astuple, dataclass, fields
from multiprocessing import Pool
from pathlib import Path

import joblib
import numpy as np

from . import baselines as B
from . import policies as P
from .config import WARMUP_SHARE, CheckConfig, SystemConfig
from .simulator import Simulation
from .trace import Trace
from .workload import make_workload

ROOT = Path(__file__).resolve().parents[1]
TRACE_FILE = ROOT / "data" / "raw" / "trace.npz"
MODEL_DIR = ROOT / "models"


@dataclass(frozen=True)
class RunSpec:
    """Everything that identifies a run. 'tracelog' is the trace with fitted statistics."""
    workload: str
    condition: str
    cap: str
    training: str
    seed: int
    method: str
    load: float = 0.7
    fog_nodes: int = 5
    cloud_delay: float = 0.06
    jitter: float = 0.0
    theta: float = SystemConfig.theta
    rule: str = "A"
    draw: int = 0

    @property
    def key(self):
        return tuple(str(v) for v in astuple(self))

    @classmethod
    def key_of_row(cls, row):
        """Key of a saved row. Files of the go or no-go test lack the later settings; they
        were run with a threshold of 0.5."""
        old = {f.name: str(f.default) for f in fields(cls)} | {"theta": "0.5"}
        return tuple(row.get(f.name, old[f.name]) for f in fields(cls))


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


PLAIN = {"formulaplain": "formula", "learnedplain": "learned", "formulacalplain": "formulacal"}
SIMPLE = {"leastloaded": P.LeastLoaded, "cloudonly": P.CloudOnly, "perfect": P.PerfectKnowledge,
          "formula": P.FormulaRisk, "roundrobin": B.RoundRobin, "greedy": B.GreedyFinish,
          "safe": B.SafeHeuristic, "fcfs": lambda: B.CentralQueue(False),
          "edf": lambda: B.CentralQueue(True)}


def make_policy(method, kind, training, seed):
    """Names such as 'check_w100_m0.05' or 'recal_w200' set the window and margin."""
    name, *options = method.split("_")
    settings = {o[0]: float(o[1:]) for o in options if o[0] in "wm" and o[1:2].isdigit()}
    if name in SIMPLE:
        return SIMPLE[name]()
    if name == "psgm":
        return B.PSGM(seed)
    if name == "twostage":
        return B.TwoStage(load_model(kind, "twostage"), seed)
    if name == "uctas":
        return B.UCTAS(load_model(kind, "uctas"))
    if name == "formulacal":
        return P.CalibratedFormula(load_model(kind, "formulacal"))
    if name in ("learnednofinish", "learnedboth"):
        model = load_model(kind, name)
        return P.LearnedBoth(model) if name == "learnedboth" else P.LearnedOnly(model)
    if name == "learned" and options:  # E14, e.g. learned_n300: five training samples in turn
        return P.LearnedOnly(load_model(kind, f"{options[0]}_{seed % 5}"))
    model = load_model(kind, training)
    if name == "learned":
        return P.LearnedOnly(model)
    if name == "learnedraw":
        return P.LearnedOnly(model.without_calibration())
    if name == "average":
        return P.AverageRisk(model)
    window = int(settings.get("w", CheckConfig.window))
    if name == "recal":
        return P.Recalibrating(model, window)
    if name == "check":
        return P.SelfChecking(model, CheckConfig(
            window=window, margin=settings.get("m", CheckConfig.margin),
            probe_share=0.02 if "probe" in options else 0.0,
            shared_evidence="shared" in options, shared_recent="recent" in options,
            full_feedback="full" in options), seed)
    raise ValueError(method)


def measure(sim):
    w, cfg = sim.w, sim.cfg
    n = len(w)
    response = sim.finish - w.arrival
    missed = ~(response <= w.deadline)  # a lost task counts as missed
    done = ~np.isnan(response)          # response times cover completed tasks only
    index = np.arange(n)
    counted, late = index >= WARMUP_SHARE * n, index >= n // 2
    cloud = sim.target == sim.cloud
    span = np.nanmax(sim.finish)
    power = np.array(cfg.fog_active_power)
    busy = np.array([node.busy_time for node in sim.nodes])
    energy = np.sum(power * (busy + cfg.idle_power_ratio * (span - busy)))
    cost = (cfg.cloud_price_per_s * w.work[cloud].sum() / cfg.cloud_speed
            + cfg.cloud_price_per_mb * w.size[cloud].sum() / 1e6)
    row = dict(
        miss_all=missed[counted].mean(), miss_before=missed[counted & ~late].mean(),
        miss_after=missed[late].mean(), mean_response=response[counted & done].mean(),
        p95_response=np.quantile(response[counted & done], 0.95),
        p99_response=np.quantile(response[counted & done], 0.99),
        tardiness=np.maximum(response - w.deadline, 0)[counted & done].sum(),
        lost_share=1 - done[counted].mean(),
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
    """Methods ending in 'plain' see the plain average and SD of each trace function;
    the task stream is the same as for every other method."""
    kind, method = spec.workload, spec.method
    if method in PLAIN:
        if kind != "tracelog":
            raise ValueError("the plain variants exist only beside the fitted trace statistics")
        kind, method = "trace", PLAIN[method]
    cfg = (SystemConfig(cloud_share_cap=None if spec.cap == "none" else float(spec.cap),
                        cloud_delay_s=spec.cloud_delay, theta=spec.theta,
                        rule=spec.rule)
           .with_fog_nodes(spec.fog_nodes))
    workload = make_workload(kind, spec.condition, spec.seed, spec.load, cfg,
                             load_trace() if kind != "synthetic" else None, jitter=spec.jitter,
                             draw=spec.draw)
    policy = make_policy(method, kind, spec.training, spec.seed)
    sim = Simulation(workload, policy, cfg, use_cap=policy.uses_cap).run()
    return asdict(spec) | measure(sim)


FIELDS = [*(f.name for f in fields(RunSpec)), "miss_all", "miss_before", "miss_after", "mean_response",
          "p95_response", "p99_response", "tardiness", "lost_share", "cloud_share",
          "cloud_share_after", "energy_j_per_task", "cost_per_task", "fog_utilisation",
          "decision_ms_median", "decision_ms_p95", "switches_before", "switches_after",
          "formula_time_before", "formula_time_after", "cloud_formula_after"]


def run_batch(specs, path, workers=4):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    done, header = set(), FIELDS
    if path.exists():
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            done = {RunSpec.key_of_row(r) for r in reader}
            header = reader.fieldnames
    todo = [s for s in dict.fromkeys(specs) if s.key not in done]
    print(f"{len(done)} runs already saved, {len(todo)} to do", flush=True)
    if not todo:
        return
    if header != FIELDS:
        raise SystemExit(f"{path} was written by an older version; start a new file")
    new = not path.exists()
    with open(path, "a", newline="") as f, Pool(workers) as pool:
        writer = csv.DictWriter(f, FIELDS, restval="", lineterminator="\n")
        if new:
            writer.writeheader()
        for i, row in enumerate(pool.imap_unordered(run_one, todo, chunksize=1), 1):
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})
            f.flush()
            if i % 100 == 0:
                print(f"{i}/{len(todo)}", flush=True)
