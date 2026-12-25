"""E16, exploratory: a forest that also receives the variance of the waiting work.
Rule: docs/Extra_Variance_Rule_v1.md. The frozen modules are not changed.

Usage: python scripts/run_extra_variance.py check|train|tune|final
Runs are saved one by one; start the same command again to resume."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import brier_score_loss  # noqa: E402

from fogsim import experiment as X  # noqa: E402
from fogsim.config import CONDITIONS  # noqa: E402
from fogsim.experiment import MODEL_DIR, ROOT, RunSpec, load_model, load_trace, run_batch  # noqa: E402
from fogsim.plan import load_thresholds  # noqa: E402
from fogsim.policies import LearnedOnly, RandomDispatch  # noqa: E402
from fogsim.risk import fit_learned_risk  # noqa: E402
from fogsim.simulator import FEATURES, Simulation  # noqa: E402
from fogsim.trace import EXTRA_SEEDS, TEST_SEEDS, TRAIN_SEEDS  # noqa: E402
from fogsim.workload import make_workload  # noqa: E402
from scripts.train import LOADS, SPLIT  # noqa: E402
from scripts.tune_thresholds import GRID, SEEDS  # noqa: E402

RESULTS = ROOT / "results"
TUNING, FINAL = RESULTS / "extra_variance_tuning_v1.csv", RESULTS / "extra_variance_final_v1.csv"
THRESHOLDS = RESULTS / "extra_variance_thresholds_v1.json"
METHODS = ("learnedvarplain", "learnedvar")
BASE = len(FEATURES)


def waiting_sd(sim):
    """Standard deviation of the work waiting on each target, as the formula uses it."""
    now = sim.env.now
    return np.sqrt([node.observe(now)[1] for node in sim.nodes] + [0.0]).astype(np.float32)


class LearnedVariance(LearnedOnly):
    def choose(self, sim, k):
        forest, sd = self.model, waiting_sd(sim)
        self.model = lambda x: forest(np.column_stack([x, sd]))
        target = super().choose(sim, k)
        self.model = forest
        return target


class RandomWithVariance(RandomDispatch):
    def choose(self, sim, k):
        sd = waiting_sd(sim)
        target = super().choose(sim, k)
        self.features[-1] += (sd,)
        return target


_make = X.make_policy


def make_policy(method, kind, training, seed):
    if method == "learnedvar":
        return LearnedVariance(load_model(kind, "variance"))
    return _make(method, kind, training, seed)


X.make_policy = make_policy  # workers are forked and inherit this
X.PLAIN["learnedvarplain"] = "learnedvar"


def collect(spec):
    kind, seed = spec
    w = make_workload(kind, "C0", seed, LOADS[seed % 4], trace=load_trace())
    sim = Simulation(w, RandomWithVariance(seed), use_cap=False).run()
    x, y = [], []
    for k, _, (features, *_), sd in sim.policy.features:
        i = sim.target[k]
        x.append(np.append(features[i][:BASE], sd[i]))
        y.append(sim.finish[k] > sim.absolute_deadline[k])
    return np.array(x, dtype=np.float32), np.array(y, dtype=int)


def train():
    for kind in ("trace", "tracelog"):
        with X.Pool(4) as pool:
            parts = {k: pool.map(collect, [(kind, s) for s in TRAIN_SEEDS[v]]) for k, v in SPLIT.items()}
        data = {k: tuple(np.concatenate(a) for a in zip(*p)) for k, p in parts.items()}
        old = load_model(kind, "nominal")
        leaves = (5, 20, 50, 100)
        # the old procedure without the new input must give back the frozen forest
        again = {q: fit_learned_risk(*data["fit"], *data["calibrate"], min_leaf=q, columns=list(range(BASE))) for q in leaves}
        x, y = data["select"]
        best = min(again, key=lambda q: brier_score_loss(y, again[q](x)))
        xr, yr = data["report"]
        same = np.abs(again[best](xr) - old(xr)).max()
        new = {q: fit_learned_risk(*data["fit"], *data["calibrate"], min_leaf=q) for q in leaves}
        scores = {q: brier_score_loss(y, m(x)) for q, m in new.items()}
        leaf = min(scores, key=scores.get)
        joblib.dump(new[leaf], MODEL_DIR / f"{kind}_variance.joblib")
        print(f"{kind}: largest difference between repeated and frozen forest {same:.2e}; new leaf {leaf}; "
              f"held-out Brier old {brier_score_loss(yr, old(xr)):.4f}, new {brier_score_loss(yr, new[leaf](xr)):.4f}", flush=True)


def check():
    """Repeats old runs and compares them with the saved file."""
    saved = pd.read_csv(RESULTS / "experiments_final_v1.csv", dtype={"cap": str})
    part = saved[(saved.workload == "tracelog") & saved.method.isin(["learned", "learnedplain", "formulaplain", "formula",
                 "formulacal", "formulacalplain"]) & (saved.cap == "0.2") & (saved.training == "nominal")]
    part = part.groupby(["method", "condition", "rule"]).sample(1, random_state=0).head(120)
    names = list(RunSpec.__dataclass_fields__)
    with X.Pool(4) as pool:
        rows = pool.map(X.run_one, [RunSpec(**r) for r in part[names].to_dict("records")])
    d = np.abs(pd.DataFrame(rows).miss_all.round(6).to_numpy() - part.miss_all.to_numpy())
    print(f"{len(d)} old runs repeated; largest difference in miss rate {d.max():.6f}")


def tune():
    run_batch([RunSpec("tracelog", "C0", "0.2", "nominal", s, m, theta=t, rule=r, draw=d)
               for r in "AB" for m in METHODS for t in GRID for s in SEEDS for d in range(3)], TUNING)
    table = pd.read_csv(TUNING).groupby(["rule", "method", "theta"]).miss_all.mean().unstack() * 100
    best = {f"{r}|{m}": float(row.idxmin()) for (r, m), row in table.iterrows()}
    THRESHOLDS.write_text(json.dumps(best, indent=1) + "\n")
    print(table.round(2).to_string(), "\n", best)


def final():
    own = json.loads(THRESHOLDS.read_text())
    every = (*TEST_SEEDS, *EXTRA_SEEDS)

    def runs(conditions, seeds, draws, rule="A", theta=None):
        return [RunSpec("tracelog", c, "0.2", "nominal", s, m, theta=own[f"{rule}|{m}"] if theta is None else theta,
                        rule=rule, draw=d) for c in conditions for s in seeds for m in METHODS for d in draws]
    run_batch(runs(CONDITIONS, every, range(5)) + runs(["C0"], every, range(5), theta=0.5)
              + runs(CONDITIONS, TEST_SEEDS, (0,), "B"), FINAL)


if __name__ == "__main__":
    {"check": check, "train": train, "tune": tune, "final": final}[sys.argv[1]]()
