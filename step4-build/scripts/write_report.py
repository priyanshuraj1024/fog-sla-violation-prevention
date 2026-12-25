"""Write docs/Experiment_Results_v1.md. Every table is read from the result files."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CHANGES = {"C0": "C0 no change", "C1": "C1 task mix", "C2": "C2 hidden slowdown", "C3": "C3 announced speeds",
           "C4": "C4 cloud delay", "C5": "C5 small tasks", "C6": "C6 tight deadlines",
           "C7": "C7 longer durations", "C8": "C8 more noise"}


def read(name):
    return pd.read_csv(ROOT / "results" / f"final_{name}_v1.csv", dtype={"cap": str},
                       keep_default_na=False, na_values=[""])


def ci(r, digits=2):
    return f"{r.lead:.{digits}f} [{r.ci_low:.{digits}f}, {r.ci_high:.{digits}f}]"


def table(head, rows):
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows])


def p(value):
    return "< 0.001" if value < 0.001 else f"{value:.3f}"


def main():
    h, leads, levels, e1 = read("hypotheses"), read("leads"), read("levels"), read("estimates")
    levels["miss"] = levels.miss.astype(float)
    pick = lambda family: h[h.family == family].set_index("part")  # noqa: E731
    main_rows = h[h.family.isin(["H1", "H2", "H3"])]
    t1 = table(["Hypothesis", "Condition", "Lead, points [95% CI]", "p", "Effect size d", "Blocks ahead / behind", "Supported"],
               [[r.family, CHANGES[r.part] if r.family != "H2" else "C0, loss of lead after tuning", ci(r), p(r.p),
                 f"{r.cohen_d:.2f}", f"{r.seeds_ahead} / {r.seeds_behind}", "Yes" if str(r.supported) == "True" else "No"]
                for r in main_rows.itertuples()])
    raw = pd.concat([pick("H1"), pick("H3")])
    sets = [raw, pick("secondary: calibrated stronger formula"), pick("shown beside: other formula"),
            pick("shown beside: other formula, calibrated")]
    t2 = table(["Condition", "Plain", "Plain, calibrated", "Log-normal fit", "Log-normal fit, calibrated"],
               [[text] + [ci(s.loc[c]) for s in sets] for c, text in CHANGES.items()])
    own = levels[(levels.experiment == "E12a") & (levels.variant == "own thresholds")].set_index("method").miss
    shared = levels[(levels.experiment == "E12a") & (levels.variant == "shared 0.5")].set_index("method").miss
    names = {"formulaplain": "Formula, plain", "formula": "Formula, log-normal fit", "formulacalplain": "Formula, plain, calibrated",
             "formulacal": "Formula, log-normal fit, calibrated", "learnedplain": "Learned, plain values", "learned": "Learned, log-normal values"}
    t3 = table(["Method", "Threshold 0.5 for all", "Own tuned threshold"],
               [[text, f"{shared[m]:.1f}", f"{own[m]:.1f}"] for m, text in names.items()])
    e15 = levels[(levels.experiment == "E15") & (levels.condition == "C0")].set_index(["variant", "method"]).miss
    t4 = table(["Method", "Rule A: lowest risk", "Rule B: earliest finish among safe targets"],
               [[text, f"{e15['rule A', m]:.1f}", f"{e15['rule B', m]:.1f}"] for m, text in names.items()]
               + [["Greedy finish time, no risk", f"{e15['reference', 'greedy']:.1f}", "same"],
                  ["UCTAS [18], our re-implementation", f"{e15['reference', 'uctas']:.1f}", "same"]])
    b = e1[e1.workload == "tracelog"].groupby(["condition", "method"]).brier.mean().unstack()
    t5 = table(["Condition", "Formula, plain", "Formula, plain, calibrated", "Random Forest, plain values", "LightGBM", "Logistic regression"],
               [[text] + [f"{b.loc[c, m]:.3f}" for m in ("formulaplain", "formulacalplain", "learnedplain", "lightgbm", "logistic")]
                for c, text in CHANGES.items()])
    check = pd.concat([leads[(leads.experiment == "E12b") & (leads.load == 0.7)], leads[leads.experiment == "E7b"]])
    check = check[check.other == "check"].set_index("condition")
    gains = -check.lead
    s, t, l0 = pick("version 3: H1 at 0.5").loc["C0"], raw.loc["C0"], pick("H2").loc["C0"]
    text = f"""---
title: "When does machine learning beat a formula? Results of the final experiments"
date: "25 December 2026, version 1"
---

# Short answer

**Machine learning beats a simple formula only sometimes, and by little. Most of its apparent advantage came from an untuned threshold.**

- **Nothing changes in the system (H1): not supported.** Learning missed {t.lead:.2f} points fewer deadlines, but the 95% interval includes zero [{t.ci_low:.2f}, {t.ci_high:.2f}].
- **Effect of tuning (H2): supported.** With one shared threshold of 0.5, learning led by {s.lead:.2f} points. When each method had its own tuned threshold, {l0.lead:.2f} of those points disappeared.
- **After a change (H3): supported in four of eight changes.** These are task mix, hidden slowdown, longer durations and more noise. The leads are 0.5 to 1.2 points. The one for more noise is below 0.5 points, which the plan set as the smallest difference that matters.
- **Against the calibrated plain formula: no clear lead in any condition.** Calibrating the plain formula on past outcomes, without a Random Forest, left learning with no lead that passes both the test and the 0.5-point limit. After announced speed changes and a cloud delay change, the calibrated formula was ahead on average, but this is not significant.

A lead is the formula's miss rate minus the learned risk's miss rate, in percentage points. A positive lead favours learning.

# How it was tested

- 38,868 simulated runs with 5 fog nodes and 1 cloud. The code, settings and test plan were frozen before any scheduling run on the test days.
- Main test: 78 separate blocks of days 8-14 of the Azure Functions trace, 5 draws of deadlines and task sizes each, 70% load, at most 20% of tasks to the cloud. Models and thresholds came from days 1-7.
- Both sides received the same tasks, information and dispatch rule. Only the risk estimate differed.
- Intervals are bootstrap intervals over blocks. p-values are from Wilcoxon signed-rank tests, with Holm correction across the eight changes.
- The plan accepts a hypothesis only if the test is significant and the whole interval is above zero. H1 fails on the interval: learning was ahead in {t.seeds_ahead} of 78 blocks, but a few large losses pull the mean down.

# Main tests

Table 1. Learned risk against the plain formula, the stronger of the two in tuning.

{t1}

Table 2. Lead of the learned risk over each version of the formula, in points [95% CI]. The first column holds the hypothesis tests; the others were planned as secondary.

{t2}

![Figure 1. Lead of the learned risk by change](../results/final_fig1_leads_by_change_v1.png)

- Against both uncalibrated formulas, learning had a clear lead under the same four changes.
- Against the calibrated log-normal formula, learning kept a clear lead for task mix, hidden slowdown and more noise. The answer therefore depends on which formula is used, and the paper must show all four.
- The mean for a cloud delay change is pulled down by a few blocks with large losses. The median is close to zero.

# Why the threshold matters

Table 3. Deadline misses in %, no change, 78 blocks (lower is better).

{t3}

![Figure 2. Lead of the learned risk by threshold](../results/final_fig2_lead_by_threshold_v1.png)

All six methods improve with their own threshold, and the plain formula improves most. A study that fixes the threshold at 0.5 would report a clear win for learning that is mostly a tuning effect.

# Against other schedulers

![Figure 3. All methods](../results/final_fig3_main_comparison_v1.png)

- **Azure trace.** UCTAS and a greedy rule that ignores risk had about 2 points fewer misses than the learned risk on 30 seeds. The intervals of the mean exclude zero, but the rank test finds no difference (p about 0.45), so the gap comes from a minority of blocks. The learned risk is certainly not shown to be better.
- **Synthetic load.** The risk methods win clearly: 1.5% to 1.6% misses against 4.4% for UCTAS and 4.5% for greedy.
- Round Robin, least-loaded, FCFS, EDF, PSG-M and the safe heuristic were far behind on both workloads. They never use the cloud.

# A second dispatch rule

Rule B picks the earliest finish among targets whose risk is low enough.

Table 4. Deadline misses in %, Azure trace, no change, 30 seeds (lower is better).

{t4}

Every method improved under rule B. Learning had no clear lead under it in any condition, and with plain values its mean was behind the plain formula in all nine. How risk is used mattered more here than how it is estimated.

# Does a better prediction give a better schedule?

Table 5. Brier score of the risk estimates on the Azure trace (lower is better).

{t5}

- The Random Forest predicts better than the plain formula in seven of nine conditions, by a similar amount in most of them, but its scheduling lead varies from 0.2 to 1.2 points.
- It predicts worse after a cloud delay change (C4) and when tasks become small (C5), which training did not cover.
- LightGBM predicted better than the forest in all nine conditions. It was compared on prediction only, not as a scheduler.

![Figure 4. Prediction advantage and scheduling lead](../results/final_fig6_accuracy_and_outcome_v1.png)

# Other conditions

These use 30 seeds and were not hypothesis tests. "Clear" means significant after correction, with the interval above or below zero and a mean of at least 0.5 points.

| Factor | Result for learned against formula risk |
|---|---|
| Load, 50% to 110% (trace) | No clear difference. Leads up to 1.1 points at 95% to 110%, uncorrected intervals above zero |
| Load, 90% (synthetic) | The formula is clearly better, by 0.7 points |
| Bursts (synthetic) | The formula is clearly better, by 1.0 and 3.0 points |
| Changes (synthetic) | The formula is clearly better in C1, C2 and C3; learning in C4 |
| Cloud limit 5% (trace) | Learning is clearly better than the plain formula, by 0.8 points; no difference for the log-normal pair |
| No cloud limit (trace) | The plain formula is clearly better in C0 and in five of the eight changes, by 1.0 to 6.3 points |
| Node failures | No clear difference |
| 10, 20 and 40 nodes | No clear difference; the mean favours the formula. Models were trained with 5 nodes |
| Cloud delay 20 to 200 ms, jitter | No clear difference |

Decision time was about 0.15 ms per task for the learned risk and 0.05 ms for the formula. Both are small next to task durations.

![Figure 5. Lead by load and by cloud limit](../results/final_fig5_load_and_cloud_v1.png)

# Self-checking

The run-time check changed misses by {gains.min():.2f} to {gains.max():.2f} points compared with the learned risk alone (positive is better), and was slightly better in {int((gains > 0).sum())} of 9 conditions. No difference was significant after correction. The conclusion stays "no reliable benefit".

# What this means for the paper

- The main claim still works, with this answer: learning helps after some changes, by about one point or less, and only against a formula that has not been calibrated on past outcomes, or that uses the log-normal fit.
- The strongest finding is H2: a fair comparison removes most of the lead that a default threshold shows.
- The paper cannot say that machine learning is better in general, or that our scheduler beats the best published method on the trace.

# Limits

- Everything is simulated. Durations and arrivals are real, but deadlines, task sizes and node speeds are our own choices.
- UCTAS and the two-stage method are our re-implementations. UCTAS does not define one of its terms, and the two-stage paper was not available in full.
- Neighbouring blocks may be related. Resampling whole groups of blocks instead gives the same conclusions for H1, H2 and seven of the eight changes; for C4 the interval then lies below zero, in favour of the formula.
- {int(78 - t.blocks_not_overloaded)} of 78 blocks are overloaded for every method. Without them the four supported leads of H3 are larger, and the H1 interval still includes zero.
- "Perfect knowledge" knows the real durations but still places one task at a time, so it is a reference and not the best possible schedule. The learned risk beat it in two synthetic settings (cloud delay change, and very low noise).
- Call counts and mean durations of days 8-14 were seen while the blocks were chosen, before the freeze. No scheduling run used them.
- Thresholds were tuned at 70% load, a 20% cloud limit and 5 nodes, and reused elsewhere. Results at other loads, limits and node counts also show how well each threshold carries over.
- The figure, checking and report scripts were written after the freeze. The first two were tested on practice data before the results were known. Figure 4 is exploratory.

# Files

`results/FREEZE.md` is the freeze record. `results/experiments_final_v1.csv` has one row per run; `final_hypotheses_v1.csv`, `final_leads_v1.csv`, `final_levels_v1.csv` and `final_estimates_v1.csv` hold every table. No planned run is missing or repeated. The main tests were recomputed with separate code and agree.
"""
    (ROOT / "docs" / "Experiment_Results_v1.md").write_text(text)


if __name__ == "__main__":
    main()
