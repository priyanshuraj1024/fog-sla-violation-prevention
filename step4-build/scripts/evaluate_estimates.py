"""E1: accuracy and calibration of the risk estimates, without any scheduling effect.

Usage: python scripts/evaluate_estimates.py rehearsal|final
Tasks are placed at random, as for training, so that all estimates are judged on the same
tasks. Scores use the tasks after warm-up (C0) or in the second half (C1-C8)."""
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import average_precision_score, fbeta_score, roc_auc_score  # noqa: E402

from fogsim.config import CONDITIONS, WARMUP_SHARE  # noqa: E402
from fogsim.experiment import ROOT, load_model, load_trace  # noqa: E402
from fogsim.plan import REHEARSAL_SEEDS  # noqa: E402
from fogsim.policies import RandomDispatch  # noqa: E402
from fogsim.risk import formula_risk  # noqa: E402
from fogsim.simulator import FEATURES, Simulation  # noqa: E402
from fogsim.trace import FREEZE_FILE, TEST_SEEDS  # noqa: E402
from fogsim.workload import make_workload  # noqa: E402


def calibration_error(y, p, bins=10):
    """Expected calibration error with ten equal-width bins."""
    b = np.minimum((p * bins).astype(int), bins - 1)
    return sum(abs(y[b == i].mean() - p[b == i].mean()) * (b == i).mean()
               for i in range(bins) if (b == i).any())


def estimates(kind, x, mean, variance, room):
    x = x[:, :len(FEATURES)]
    out = {"formula": formula_risk(mean, variance, room), "learned": load_model(kind, "nominal")(x)}
    out["formulacal"] = np.interp(out["formula"], *load_model(kind, "formulacal"))
    if kind != "trace":
        for name, (learner, calibrator) in load_model(kind, "others").items():
            out[name] = np.interp(learner.predict_proba(x)[:, 1], *calibrator)
        return out
    return {f"{k}plain": v for k, v in out.items()}


def score(spec):
    kind, condition, seed = spec
    rows, reference = [], None
    for k in ("synthetic",) if kind == "synthetic" else ("tracelog", "trace"):
        w = make_workload(k, condition, seed, 0.7, trace=load_trace() if k != "synthetic" else None)
        sim = Simulation(w, RandomDispatch(seed), use_cap=False).run()
        n = len(w)
        order = [i for i, *_ in sim.policy.features]
        chosen = [(s[0][sim.target[i]], *(v[sim.target[i]] for v in s[1:]))
                  for i, _, s in sim.policy.features]
        keep = np.array(order) >= (WARMUP_SHARE * n if condition == "C0" else n // 2)
        x, mean, variance, room = (np.array(v)[keep] for v in zip(*chosen))
        y = (sim.finish > sim.absolute_deadline)[order][keep].astype(int)
        assert reference is None or np.array_equal(y, reference)  # same tasks, same outcomes
        reference = y
        both = 0 < y.sum() < len(y)
        for method, p in estimates(k, x, mean, variance, room).items():
            rows.append(dict(workload=kind, condition=condition, seed=seed, method=method,
                             miss_rate=y.mean(), brier=np.mean((p - y) ** 2),
                             calibration_error=calibration_error(y, p),
                             roc_auc=roc_auc_score(y, p) if both else np.nan,
                             pr_auc=average_precision_score(y, p) if both else np.nan,
                             f2=fbeta_score(y, p >= 0.5, beta=2, zero_division=0)))
    return rows


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "rehearsal"
    if mode == "final" and not FREEZE_FILE.exists():
        raise SystemExit("results/FREEZE.md is missing: freeze code, models and settings first")
    seeds = TEST_SEEDS if mode == "final" else REHEARSAL_SEEDS
    specs = [(k, c, s) for k in ("tracelog", "synthetic") for c in CONDITIONS for s in seeds]
    with Pool(4) as pool:
        d = pd.DataFrame([r for rows in pool.imap(score, specs) for r in rows])
    d.round(6).to_csv(ROOT / "results" / f"{mode}_estimates_v1.csv", index=False)
    print(d.pivot_table(index=["workload", "condition"], columns="method", values="brier").round(4).to_string())


if __name__ == "__main__":
    main()
