"""Choose the risk threshold of the dispatch rule on the ten tuning seeds (days 1-7).

Usage: python scripts/tune_theta.py
One threshold is used for all risk methods, so that they still share one rule. It is the
value with the lowest deadline-miss rate, averaged over the four risk methods, the two
workloads (equal weight) and the seeds, under no change at 70% load."""
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd  # noqa: E402

from fogsim.experiment import ROOT, RunSpec, run_batch  # noqa: E402
from fogsim.trace import TUNING_SEEDS  # noqa: E402

RISK = {"synthetic": ("formula", "learned"),
        "tracelog": ("formulaplain", "formula", "learnedplain", "learned")}
THETAS = (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7)
OUT = ROOT / "results" / "tune_theta_v1.csv"


def main():
    base = dict(condition="C0", cap="0.2", training="nominal", load=0.7)
    specs = [RunSpec(workload=k, seed=s, method=m, theta=t, **base)
             for k, methods in RISK.items() for m in methods for t in THETAS for s in TUNING_SEEDS]
    # V1 (formula with the forest's calibration step) is shown but does not affect the choice
    specs += [RunSpec(workload=k, seed=s, method="formulacal", theta=t, **base)
              for k in RISK for t in THETAS for s in TUNING_SEEDS]
    specs += [RunSpec(workload=k, seed=s, method=m, theta=0.5, **base) for k in RISK
              for m in ("greedy", "twostage", "uctas", "perfect") for s in TUNING_SEEDS]
    run_batch(specs, OUT)
    d = pd.read_csv(OUT)
    d["miss"] = 100 * d.miss_all
    d["cloud"] = 100 * d.cloud_share
    risk = d[d.method.isin((*RISK["tracelog"], "formulacal"))]
    table = risk.pivot_table(index=["workload", "method"], columns="theta", values="miss")
    print("Deadline misses, % (lower is better)\n", table.round(2).to_string())
    print("\nShare of tasks sent to the cloud, %\n", risk.pivot_table(
        index=["workload", "method"], columns="theta", values="cloud").round(1).to_string())
    print("\nOther methods\n", d[~d.index.isin(risk.index)].groupby(["workload", "method"])[["miss", "cloud"]].mean().round(2).to_string())
    average = table.drop("formulacal", level=1).groupby(level=0).mean().mean()
    print("\nAverage of the two workloads\n", average.round(3).to_string())
    print("\nChosen threshold:", average.idxmin())


if __name__ == "__main__":
    main()
