"""Tune the risk threshold of every risk method, dispatch rule and workload (test plan
version 4, Section 5.2). Uses days 1-7 only. Safe to stop and restart.

Usage: python scripts/tune_thresholds.py [workers]
Writes results/tune_thresholds_v1.csv (all runs) and results/thresholds_v1.json."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd  # noqa: E402

from fogsim.experiment import ROOT, RunSpec, run_batch  # noqa: E402
from fogsim.plan import (SECONDARY, SIX, SMALL_FORESTS, THREE, THRESHOLD_FILE,  # noqa: E402
                         VARIANTS, threshold_name)
from fogsim.trace import TUNING_SEEDS  # noqa: E402

GRID = (0.0, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7)
SEEDS = (*TUNING_SEEDS, *range(944, 960))  # 944-959: training-week blocks no model was fitted on
OUT = ROOT / "results" / "tune_thresholds_v1.csv"


def specs():
    out = []

    def add(kind, rule, methods, draws, training="nominal"):
        out.extend(RunSpec(kind, "C0", "0.2", training, s, m, theta=t, rule=rule, draw=d)
                   for m in methods for t in GRID for s in SEEDS for d in draws)

    for rule in "AB":
        add("tracelog", rule, SIX, range(3))
        add("synthetic", rule, THREE, (0,))
    add("tracelog", "A", SECONDARY + VARIANTS, range(3))
    add("tracelog", "A", ("learned",), range(3), "varied")
    add("tracelog", "A", SMALL_FORESTS, range(3))
    return out


def main():
    run_batch(specs(), OUT, int(sys.argv[1]) if len(sys.argv) > 1 else 4)
    d = pd.read_csv(OUT)
    d["name"] = [threshold_name(r.workload, r.rule, r.method, r.training) for r in d.itertuples()]
    d["miss"] = 100 * d.miss_all
    table = d.pivot_table(index="name", columns="theta", values="miss")
    best = table.idxmin(axis=1)
    lowest = table.min(axis=1)
    plain, fitted = (lowest[f"tracelog|A|{m}"] for m in ("formulaplain", "formula"))
    THRESHOLD_FILE.write_text(json.dumps(dict(
        own={k: float(v) for k, v in best.items()},
        stronger_formula="formulaplain" if plain < fitted else "formula"), indent=1) + "\n")
    pd.set_option("display.width", 200)
    print("Deadline misses, % (lower is better), and the chosen threshold")
    print(table.round(2).assign(best=best).to_string())
    print("\nShare sent to the cloud at the chosen threshold, %")
    cloud = 100 * d.pivot_table(index="name", columns="theta", values="cloud_share")
    print(pd.Series({k: cloud.loc[k, v] for k, v in best.items()}).round(1).to_string())
    print(f"\nStronger uncalibrated formula on the trace, rule A: "
          f"{'plain' if plain < fitted else 'log-normal fit'} ({plain:.2f} plain, {fitted:.2f} log-normal fit)")
    blocks = d[d.workload == "tracelog"].groupby(["name", "theta", "seed"]).miss.mean()
    for pair in (("formulaplain", "learnedplain"), ("formula", "learned")):
        f, m = (blocks[f"tracelog|A|{x}", best[f"tracelog|A|{x}"]] for x in pair)
        lead = f - m
        print(f"Lead of {pair[1]} over {pair[0]} at own thresholds, {len(lead)} blocks, three draws averaged: "
              f"mean {lead.mean():.2f}, SD {lead.std(ddof=1):.2f} points")


if __name__ == "__main__":
    main()
