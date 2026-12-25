---
title: "When does machine learning beat a formula? Results of the final experiments"
date: "25 December 2026, version 2"
---

# Short answer

**Machine learning beats a formula only after some changes in the system, and by little. Calibrating the simplest formula on past outcomes is enough to remove every clear lead over it.**

- **Nothing changes in the system (H1): not supported.** Learning missed 0.27 points fewer deadlines than the plain formula. The 95% interval includes zero [-0.12, 0.64].
- **Effect of tuning (H2): supported, for the plain formula.** With one shared threshold of 0.5, learning led the plain formula by 1.63 points. When each method had its own tuned threshold, 1.36 of those points disappeared. The lead over the log-normal formula was small from the start (0.34) and did not change (0.35).
- **After a change (H3): supported for some changes, four of eight.** Task mix, hidden slowdown and longer durations give leads of 0.6 to 1.2 points. More noise gives 0.48, which is significant but below 0.5 points, the smallest difference the plan counts as relevant.
- **Calibration, and not the forest, explains the lead over the plain formula.** The plain formula with the same calibration step has no clear disadvantage in any condition.
- **Where the formula clearly wins.** On synthetic load it is better under bursts (1.0 and 3.0 points) and at 90% load (0.7 points). On the trace with no cloud limit, the plain formula is better with no change and in five of eight changes.

A lead is the formula's miss rate minus the learned risk's miss rate, in percentage points. A positive lead favours learning.

# How it was tested

- 38,868 simulated runs with 5 fog nodes and 1 cloud. The code, settings and test plan were frozen before any scheduling run on the test days.
- Main test: 78 separate blocks of days 8-14 of the Azure Functions trace, 5 draws of deadlines and task sizes each, 70% load, at most 20% of tasks to the cloud. Models and thresholds came from days 1-7.
- Both sides received the same tasks, information and dispatch rule. Only the risk estimate differed.
- Intervals are bootstrap intervals over blocks. p-values are from Wilcoxon signed-rank tests, with Holm correction across the eight changes.
- The plan accepts a hypothesis only if the test is significant and the whole interval is above zero. H1 fails on the interval: learning was ahead in 51 of 78 blocks, but a few large losses pull the mean down.
- Labels: "better" needs significance, an interval that excludes zero and at least 0.5 points. "No relevant difference" means that the 90% interval lies within one point of zero. Anything else is "unclear".
- **Version 2 of this report** corrects version 1, which named tuning as the reason for learning's lead in general. It also adds labels and planned results that were missing. No run or test changed.

# Main tests

Table 1. Learned risk against the plain formula, the stronger of the two in tuning.

| Hypothesis | Condition | Lead, points [95% CI] | p | Effect size d | Blocks ahead / behind | Supported | Label |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | C0 no change | 0.27 [-0.12, 0.64] | 0.006 | 0.16 | 51 / 27 | No | No relevant difference |
| H2 | C0, loss of lead after tuning | 1.36 [0.83, 1.95] | < 0.001 | 0.53 | 59 / 19 | Yes | - |
| H3 | C1 task mix | 0.76 [0.23, 1.31] | 0.005 | 0.31 | 55 / 22 | Yes | Learning better |
| H3 | C2 hidden slowdown | 1.20 [0.80, 1.63] | < 0.001 | 0.63 | 54 / 24 | Yes | Learning better |
| H3 | C3 announced speeds | 0.28 [-0.02, 0.61] | 0.522 | 0.19 | 43 / 35 | No | No relevant difference |
| H3 | C4 cloud delay | -0.92 [-2.28, 0.08] | 0.732 | -0.17 | 41 / 37 | No | Unclear |
| H3 | C5 small tasks | 0.18 [-0.31, 0.73] | 0.732 | 0.07 | 31 / 45 | No | No relevant difference |
| H3 | C6 tight deadlines | 0.25 [-0.23, 0.70] | 0.522 | 0.12 | 43 / 35 | No | No relevant difference |
| H3 | C7 longer durations | 0.59 [0.27, 0.95] | < 0.001 | 0.38 | 54 / 23 | Yes | Learning better |
| H3 | C8 more noise | 0.48 [0.07, 0.85] | 0.034 | 0.27 | 46 / 32 | Yes | No relevant difference |

Table 2. Lead of the learned risk over each version of the formula, in points [95% CI]. The first column holds the hypothesis tests; the others were planned as secondary.

| Condition | Plain | Plain, calibrated | Log-normal fit | Log-normal fit, calibrated |
| --- | --- | --- | --- | --- |
| C0 no change | 0.27 [-0.12, 0.64] | -0.33 [-0.87, 0.10] | 0.35 [0.00, 0.69] | 0.29 [-0.08, 0.65] |
| C1 task mix | 0.76 [0.23, 1.31] | 0.39 [-0.16, 0.99] | 1.25 [0.54, 2.09] | 1.15 [0.52, 1.85] |
| C2 hidden slowdown | 1.20 [0.80, 1.63] | 0.36 [-0.29, 0.94] | 1.10 [0.65, 1.60] | 0.94 [0.42, 1.53] |
| C3 announced speeds | 0.28 [-0.02, 0.61] | -0.58 [-1.12, -0.10] | 0.07 [-0.22, 0.38] | -0.17 [-0.72, 0.33] |
| C4 cloud delay | -0.92 [-2.28, 0.08] | -0.75 [-1.42, -0.18] | -0.35 [-1.04, 0.21] | -0.48 [-1.50, 0.31] |
| C5 small tasks | 0.18 [-0.31, 0.73] | -0.11 [-0.43, 0.21] | 0.14 [-0.46, 0.70] | 0.11 [-0.35, 0.58] |
| C6 tight deadlines | 0.25 [-0.23, 0.70] | 0.05 [-0.56, 0.60] | 0.55 [0.00, 1.21] | 0.33 [-0.18, 0.89] |
| C7 longer durations | 0.59 [0.27, 0.95] | 0.32 [0.08, 0.58] | 0.53 [0.29, 0.80] | 0.36 [0.02, 0.71] |
| C8 more noise | 0.48 [0.07, 0.85] | 0.10 [-0.53, 0.67] | 0.80 [0.45, 1.16] | 0.60 [0.12, 1.05] |

![Figure 1. Lead of the learned risk by change](../results/final_fig1_leads_by_change_v1.png)

- **H1 depends on a near-tie.** In tuning, the plain formula was ahead of the log-normal one by only 0.02 points. The log-normal pair gives 0.35 points with p < 0.001, and the lower end of its interval lies at zero. This is borderline, and below 0.5 points.
- **Task mix, hidden slowdown and longer durations.** Learning was better than both uncalibrated formulas. For more noise it was better than the log-normal formula, and ahead of the plain one by less than 0.5 points.
- **Calibrated plain formula.** No condition gives a clear lead. For announced speeds (C3) and cloud delay (C4) the intervals lie below zero, in favour of the formula, but the tests are not significant. Both are labelled unclear.
- **Calibrated log-normal formula.** Learning kept a clear lead for task mix, hidden slowdown and more noise. The answer depends on which formula is used, so the paper must show all four.
- **Cloud delay (C4).** A few blocks with large losses pull the mean down; the median is close to zero.

# Why the threshold matters

Table 3. Deadline misses in %, no change, 78 blocks (lower is better).

| Method | Threshold 0.5 for all | Own tuned threshold |
| --- | --- | --- |
| Formula, plain | 33.2 | 29.7 |
| Formula, log-normal fit | 31.7 | 29.6 |
| Formula, plain, calibrated | 31.6 | 29.1 |
| Formula, log-normal fit, calibrated | 31.5 | 29.5 |
| Learned, plain values | 31.6 | 29.5 |
| Learned, log-normal values | 31.4 | 29.2 |

![Figure 2. Lead of the learned risk by threshold](../results/final_fig2_lead_by_threshold_v1.png)

All six methods improve with their own threshold, and the plain formula improves most (3.5 points). At a shared 0.5, a study that uses only the plain formula would report a clear win for learning. That win is mostly a tuning effect.

A better fit of the formula has a similar effect: at 0.5, the lead over the log-normal formula is 1.30 points [0.83, 1.78] smaller than the lead over the plain one. This was a hypothesis of plan version 3 and is reported for completeness. Under the eight changes at a shared 0.5 (log-normal pair, 30 seeds), no lead was clear.

# Against other schedulers

![Figure 3. All methods](../results/final_fig3_main_comparison_v1.png)

- **Azure trace.** UCTAS and a greedy rule that ignores risk had about 2 points fewer misses than the learned risk on 30 seeds. The intervals of the mean exclude zero, but the rank test finds no difference (p about 0.45), so the gap comes from a minority of blocks. The learned risk is certainly not shown to be better.
- **Synthetic load.** The risk methods win clearly: 1.5% to 1.6% misses against 4.4% for UCTAS and 4.5% for greedy.
- Round Robin, least-loaded, FCFS, EDF, PSG-M and the safe heuristic were far behind on both workloads. They never use the cloud.

# A second dispatch rule

Rule B picks the earliest finish among targets whose risk is low enough.

Table 4. Deadline misses in %, Azure trace, no change, 30 seeds (lower is better).

| Method | Rule A: lowest risk | Rule B: earliest finish among safe targets |
| --- | --- | --- |
| Formula, plain | 30.3 | 27.1 |
| Formula, log-normal fit | 29.8 | 27.4 |
| Formula, plain, calibrated | 29.6 | 27.3 |
| Formula, log-normal fit, calibrated | 29.8 | 27.7 |
| Learned, plain values | 30.3 | 28.4 |
| Learned, log-normal values | 29.6 | 27.5 |
| Greedy finish time, no risk | 27.6 | same |
| UCTAS [18], our re-implementation | 27.5 | same |

Every method improved under rule B. Learning had no clear lead under it in any condition, and with plain values its mean was behind the plain formula in all nine. How risk is used mattered more here than how it is estimated.

# Does a better prediction give a better schedule?

Table 5. Brier score of the risk estimates on the Azure trace (lower is better).

| Condition | Formula, plain | Formula, plain, calibrated | Random Forest, plain values | LightGBM | Logistic regression |
| --- | --- | --- | --- | --- | --- |
| C0 no change | 0.043 | 0.035 | 0.031 | 0.029 | 0.033 |
| C1 task mix | 0.041 | 0.035 | 0.031 | 0.029 | 0.034 |
| C2 hidden slowdown | 0.041 | 0.033 | 0.029 | 0.028 | 0.030 |
| C3 announced speeds | 0.031 | 0.026 | 0.023 | 0.021 | 0.024 |
| C4 cloud delay | 0.046 | 0.037 | 0.050 | 0.035 | 0.078 |
| C5 small tasks | 0.031 | 0.027 | 0.051 | 0.030 | 0.081 |
| C6 tight deadlines | 0.079 | 0.066 | 0.070 | 0.062 | 0.093 |
| C7 longer durations | 0.035 | 0.029 | 0.026 | 0.026 | 0.026 |
| C8 more noise | 0.065 | 0.062 | 0.057 | 0.056 | 0.057 |

- The Random Forest predicts better than the plain formula in seven of nine conditions, by a similar amount in most of them, but its scheduling lead varies from 0.2 to 1.2 points.
- It predicts worse after a cloud delay change (C4) and when tasks become small (C5), which training did not cover.
- LightGBM predicted better than the forest in all nine conditions. It was compared on prediction only, not as a scheduler.

![Figure 4. Prediction advantage and scheduling lead](../results/final_fig6_accuracy_and_outcome_v1.png)

# Why learning helps, or does not

Table 6. Lead of the full forest over changed versions of it, in points [95% CI], 30 seeds. A negative value means that the changed version did better.

| Variant of the forest | C0 no change | C4 cloud delay | C7 longer durations |
| --- | --- | --- | --- |
| Without calibration (V2) | 0.59 [-0.10, 1.56] | 0.68 [0.15, 1.29] | -0.19 [-0.38, -0.02] |
| Without the two finish-time features (V3) | -1.31 [-2.13, -0.61] | 1.07 [-2.16, 3.92] | -0.46 [-0.96, -0.07] |
| Trained on both sets of duration values (V4) | 0.22 [-0.16, 0.67] | 0.14 [-0.53, 0.89] | 0.13 [-0.30, 0.80] |
| Trained on varied cloud delays (V5) | 0.02 [-0.72, 1.03] | -0.62 [-1.40, -0.04] | -0.20 [-1.05, 0.77] |

- Without the two features that contain the estimated finish time, the forest did better when nothing changed. This is the only significant difference (corrected p 0.013). Giving the forest this part of the formula's knowledge did not help it.
- Calibration, both sets of values, and training on varied cloud delays made no clear difference. Varied training did not clearly help after the cloud delay change.
- With no cloud at all, learned and formula risk did not differ in any of the three conditions.
- **Training data.** The full forest led one trained on 100 tasks by 1.87 [0.27, 3.51], on 300 by 0.09 [-0.51, 0.66], on 1,000 by 0.61 [-0.28, 1.68] and on 10,000 by 0.42 [-0.49, 1.50]. None is significant after correction.
- **Burstiness (exploratory).** Learning did worse in blocks with more bursty arrivals, against all four formulas (rank correlation -0.24 to -0.41, 78 blocks). This fits the losses under synthetic bursts. How much durations vary within a block showed no consistent link.
- **Load and cloud limit (exploratory).** Figure 5 shows both. They were varied one at a time, so their combination was not tested.

# Response time, energy and cost

Table 7. Other measures, no change, own thresholds, 78 blocks. Lower is better, except cloud share, which only has to stay at or below 20%. Not tested for significance.

| Method | Mean response, s | P95, s | P99, s | Energy, J per task | Cloud cost per task | Cloud share, % |
| --- | --- | --- | --- | --- | --- | --- |
| Formula, plain | 20.1 | 88 | 122 | 76.2 | 0.038 | 19.6 |
| Formula, log-normal fit | 20.2 | 82 | 108 | 75.7 | 0.037 | 19.6 |
| Formula, plain, calibrated | 18.3 | 76 | 102 | 75.0 | 0.041 | 15.7 |
| Formula, log-normal fit, calibrated | 20.7 | 86 | 114 | 76.1 | 0.036 | 17.5 |
| Learned, plain values | 18.8 | 78 | 108 | 75.3 | 0.039 | 16.4 |
| Learned, log-normal values | 19.0 | 79 | 110 | 75.6 | 0.040 | 17.5 |

Learned and formula risk differ by about 1% in energy. Mean response time and the tail (P95, P99) are lowest for the calibrated plain formula. Costs are in relative units.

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

The run-time check changed misses by -0.05 to 0.70 points compared with the learned risk alone (positive is better), and was slightly better in 8 of 9 conditions. No difference was significant after correction. The conclusion stays "no reliable benefit".

# What this means for the paper

- The main question has an answer: learning helps after some changes, by about one point or less, and mainly against formulas that are not calibrated.
- The strongest finding is about method. The threshold, the duration fit and calibration each decide whether learning appears to win.
- The paper cannot say that machine learning is better in general, or that our scheduler beats the best published method on the trace.

# Limits

- Everything is simulated. Durations and arrivals are real, but deadlines, task sizes and node speeds are our own choices.
- UCTAS and the two-stage method are our re-implementations. UCTAS does not define one of its terms, and the two-stage paper was not available in full.
- Neighbouring blocks may be related. Resampling whole groups of blocks instead gives the same conclusions for H1, H2 and seven of the eight changes; for C4 the interval then lies below zero, in favour of the formula.
- **The test days were harder than the tuning days.** Misses of the plain formula rose from 19.4% in tuning to 29.7%. The thresholds were chosen on the easier days.
- 19 of 78 blocks are overloaded for every method. Without them the four supported leads of H3 are larger, and the H1 interval still includes zero.
- "Perfect knowledge" knows the real durations but still places one task at a time, so it is a reference and not the best possible schedule. The learned risk beat it in two synthetic settings (cloud delay change, and very low noise).
- Call counts and mean durations of days 8-14 were seen while the blocks were chosen, before the freeze. No scheduling run used them.
- Thresholds were tuned at 70% load, a 20% cloud limit and 5 nodes, and reused elsewhere. Results at other loads, limits and node counts also show how well each threshold carries over.
- The figure, checking and report scripts were written after the freeze. The first two were tested on practice data before the results were known. Figure 4 and the burstiness analysis are exploratory. The burstiness analysis was written after the results were known.

# Files

`results/FREEZE.md` is the freeze record. `results/experiments_final_v1.csv` has one row per run; `final_hypotheses_v1.csv`, `final_leads_v1.csv`, `final_levels_v1.csv` and `final_estimates_v1.csv` hold the tables, and `final_blocks_v1.csv` the block analysis. No planned run is missing or repeated. The main tests were recomputed twice with separate code and agree.
