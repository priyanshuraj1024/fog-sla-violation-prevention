"""Check a results file before it is analysed. Usage: python scripts/audit_experiments.py rehearsal|final"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.experiment import ROOT, RunSpec  # noqa: E402
from fogsim.plan import REHEARSAL_SEEDS, all_runs, experiments, load_thresholds  # noqa: E402


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "rehearsal"
    path = ROOT / "results" / f"experiments_{mode}_v1.csv"
    d = pd.read_csv(path, dtype={"cap": str}, keep_default_na=False, na_values=[""])
    text = pd.read_csv(path, dtype=str, keep_default_na=False)
    thresholds = load_thresholds()
    plan = experiments(thresholds) if mode == "final" else experiments(thresholds, REHEARSAL_SEEDS, (), draws=(0, 1))
    wanted = {s.key for s in all_runs(plan)}
    found = [RunSpec.key_of_row(row) for row in text.to_dict("records")]
    checks = {
        "every planned run is present": wanted <= set(found),
        "no run outside the plan": set(found) <= wanted,
        "no run appears twice": len(found) == len(set(found)),
        "miss rates are between 0 and 1": bool(d.miss_all.between(0, 1).all()),
        "main measures have no gaps": not d[["miss_all", "p95_response", "cloud_share", "energy_j_per_task",
                                              "cost_per_task"]].isna().any().any(),
    }
    capped = d[(d.cap != "none") & (d.method != "cloudonly")]
    excess = (capped.cloud_share - capped.cap.astype(float)).max()
    checks["cloud share stays within its limit (+0.5 points)"] = excess <= 0.005
    for name, ok in checks.items():
        print("ok  " if ok else "FAIL", name)
    print(f"{len(d)} runs, {len(wanted)} planned, largest excess over the cloud limit {100 * excess:.2f} points")
    sys.exit(not all(checks.values()))


if __name__ == "__main__":
    main()
