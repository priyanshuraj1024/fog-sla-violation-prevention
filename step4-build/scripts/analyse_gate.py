"""Apply docs/Gate_Rule_v1.md and write the summary tables.

Usage: python scripts/analyse_gate.py            (main test, gate_v1)
       python scripts/analyse_gate.py followup   (gate_followup_v1)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parents[1] / "results"
CHANGES = [f"C{i}" for i in range(1, 9)]


def interval(x, rng, resamples=10_000):
    means = x[rng.integers(len(x), size=(resamples, len(x)))].mean(axis=1)
    return np.quantile(means, [0.025, 0.975])


def differences(d, measure="miss_after"):
    """Misses of the learned risk minus misses of each method, in points, per seed.
    Positive means fewer misses than the learned risk."""
    t = d.pivot_table(index=["workload", "cap", "training", "condition", "seed"],
                      columns="method", values=measure) * 100
    return t.rsub(t["learned"], axis=0).drop(columns="learned")


def judge(gain, method, rivals=("recal", "average")):
    """gain: mean points per condition (rows) and method (columns) in one panel."""
    helped = [c for c in CHANGES if gain.loc[c, method] >= 0.5]
    harmless = gain.loc["C0", method] >= -0.5
    best = all(gain.loc[helped, method].mean() > gain.loc[helped, r].mean() for r in rivals) if helped else False
    return dict(helps_in=" ".join(helped) or "none", c0_gain=round(gain.loc["C0", method], 2),
                harmless=harmless, beats_A7_and_A8=best,
                passes=len(helped) >= 2 and harmless and best)


def read(name):
    return pd.read_csv(RESULTS / f"{name}.csv", dtype={"cap": str}, keep_default_na=False,
                       na_values=[""])


def main(name):
    d = read("gate_v1")
    panels = [("trace", "0.2"), ("trace", "none"), ("synthetic", "0.2"), ("synthetic", "none")]
    if name != "gate_v1":  # same streams, so the main test supplies the missing methods
        d = pd.concat([read(name), d[d.training == "nominal"]])
        panels = [("tracelog", "0.2"), ("tracelog", "none"), *panels]
    rng = np.random.default_rng(0)
    rows = []
    for measure in ("miss_after", "miss_all"):
        diff = differences(d, measure)
        for (kind, cap, training, condition), g in diff.groupby(level=[0, 1, 2, 3]):
            for method in g:
                x = g[method].dropna().to_numpy()
                if len(x):
                    low, high = interval(x, rng)
                    rows.append(dict(measure=measure, workload=kind, cap=cap, training=training,
                                     condition=condition, method=method, n=len(x), gain=x.mean(),
                                     ci_low=low, ci_high=high, sd=x.std(ddof=1),
                                     seeds_better=int((x > 0).sum()), seeds_worse=int((x < 0).sum())))
    gains = pd.DataFrame(rows)
    gains.round(3).to_csv(RESULTS / f"{name}_gains.csv", index=False)
    level = d.groupby(["workload", "cap", "training", "condition", "method"])[
        ["miss_after", "miss_all"]].mean().mul(100).round(2)
    level.reset_index().to_csv(RESULTS / f"{name}_miss_rates.csv", index=False)

    verdicts = []
    for measure in ("miss_after", "miss_all"):
        for kind, cap in panels:
            q = gains.query("measure == @measure and workload == @kind and cap == @cap and training == 'nominal'")
            table = q.pivot(index="condition", columns="method", values="gain")
            for method in [m for m in table if m.startswith("check")]:
                verdicts.append(dict(measure=measure, workload=kind, cap=cap, method=method) | judge(table, method))
    verdicts = pd.DataFrame(verdicts)
    verdicts.to_csv(RESULTS / f"{name}_verdicts.csv", index=False)

    pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_rows", 200)
    show = ["check", "recal", "average", "formula", "check_shared", "check_probe", "check_full", "check_shared_recent", "perfect"]
    for kind, cap in panels:
        q = gains.query("measure == 'miss_after' and workload == @kind and cap == @cap and training == 'nominal'")
        print(f"\n{kind}, cloud limit {cap}: points fewer misses than the learned risk (positive is better)")
        t = q.pivot(index="condition", columns="method", values="gain").reindex(columns=show).round(2)
        t.insert(0, "learned miss %", level.loc[(kind, cap, "nominal")].miss_after.unstack().learned)
        c = q[q.method == "check"].set_index("condition")
        t["check 95% CI"] = [f"[{a:.2f}, {b:.2f}]" for a, b in zip(c.ci_low, c.ci_high)]
        print(t.to_string())
    if name == "gate_v1":
        print("\nC4 with training on varied delays")
        print(gains.query("training == 'varied' and measure == 'miss_after'")[
            ["workload", "cap", "method", "gain", "ci_low", "ci_high"]].round(2).to_string(index=False))
    print("\nVerdicts, misses after the change")
    print(verdicts.query("measure == 'miss_after'").drop(columns="measure").to_string(index=False))
    print("\nVerdicts of the main version, whole run")
    print(verdicts.query("measure == 'miss_all' and method == 'check'").drop(columns="measure").to_string(index=False))


if __name__ == "__main__":
    main("gate_followup_v1" if "followup" in sys.argv else "gate_v1")
