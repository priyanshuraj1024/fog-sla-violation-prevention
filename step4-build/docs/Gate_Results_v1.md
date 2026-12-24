---
title: "Go or no-go test of the self-checking scheduler: results"
date: "24 December 2026, version 1"
---

# Result

**The self-checking scheduler did not pass.** Under the rule written before the runs (`Gate_Rule_v1.md`), it cannot stay the main claim of the paper.

- **Primary panel (Azure trace, at most 20% of tasks to the cloud).** The check reached the 0.5-point target in none of the eight changes. Its effect ranged from 0.3 points better to 0.7 points worse than the learned risk alone.
- **Other panels.** It reached the target only once: longer durations (C7) on the trace with no cloud limit, by 3.4 points. That interval includes zero, and recalibration gained 15.3 points in the same condition.
- **Other versions.** Twelve versions of the check, including the main one, were run in the main test. None passed in any panel.
- **No harm when nothing changes.** Under C0 the main version changed misses by less than 0.05 points.

![Figure 1. Gain over the learned risk on the Azure trace](../results/gate_v1_figure.png)

# Numbers

Table 1. Azure trace, at most 20% of tasks to the cloud. Misses are % of tasks in the second half of the run (lower is better). Gains are percentage points fewer misses than the learned risk (higher is better), mean of 10 seeds.

| Condition | Misses, learned risk | Gain, self-checking [95% CI] | Gain, recalibrated (A7) | Gain, average (A8) | Gain, formula |
|---|---|---|---|---|---|
| C0 no change | 25.5 | -0.04 [-0.22, 0.14] | 2.41 | -0.19 | -3.28 |
| C1 task mix | 16.1 | 0.21 [-0.14, 0.62] | 4.07 | 0.13 | -2.45 |
| C2 hidden slowdown | 34.1 | -0.18 [-0.70, 0.45] | 2.84 | -0.31 | -2.64 |
| C3 announced speeds | 36.1 | -0.21 [-0.84, 0.24] | 2.24 | -0.32 | -3.67 |
| C4 cloud delay | 27.8 | 0.26 [-0.39, 0.97] | 2.52 | -0.72 | -2.51 |
| C5 small tasks | 8.0 | 0.00 [-0.05, 0.07] | 2.34 | 0.84 | -0.18 |
| C6 tight deadlines | 36.7 | 0.31 [-0.10, 0.85] | 1.45 | -1.74 | -4.49 |
| C7 longer durations | 77.3 | -0.35 [-0.87, -0.02] | 0.55 | -0.11 | -0.52 |
| C8 more noise | 29.2 | -0.69 [-1.78, 0.14] | 1.19 | -2.27 | -2.55 |

On synthetic load the check almost never switched. It changed the result only in C4 and C6, for the worse (C6: 0.3 to 0.5 points more misses).

# Why the check does not help

- The learned risk stayed the better estimate on most nodes under most changes, so there was little to switch to. On the trace with the 20% limit, the formula was in use for 0.5 to 8% of the time after a change.
- Full feedback, where the check sees the outcome on every node, did not help either in the main test. Missing feedback is therefore not the main cause.

# Follow-up with a stronger formula (exploratory)

The formula first used the plain average and SD of each function's duration, which a few very long calls distort. The test was repeated with values from a log-normal fit for every method, and the Random Forest was retrained.

- **The learned risk loses most of its lead over the formula.** Over nine conditions and two cloud limits (18 comparisons), the 95% interval showed the learned risk ahead in 16 with the first formula, but in only 4 with the stronger one.
- **The check still does not pass.** With the 20% limit it reached the target in no condition. With no cloud limit it did in three (C3, C6, C7), but recalibration did better on average over those three. That average is driven by C7; in C3 and C6 the check did better.
- **Shared evidence.** A corrected version, using outcomes from the last 30 s only, did not pass in any panel.

# What this means for the paper

The plan says that the main claim then becomes *when learned risk beats a formula*, with the check reported as a secondary, mostly negative result. The follow-up makes that question more useful, and also a warning: much of the apparent benefit of learning came from a poorly fitted formula. Both formulas should be reported.

Recalibration (A7) had the largest average gains, but its intervals are wide and often include zero. UCTAS [18] already recalibrates while running, so it would be weak as a new contribution.

# Limits

- Ten tuning seeds, one load (70%), one system design. These figures decide the direction and are not final results for the paper.
- Intervals are not corrected for the number of comparisons.
- On the trace, real bursts are kept. They cause overload, so miss rates are high for every method when the cloud is limited to 20%.
- The stronger formula was tried after the main results were known. The test days of the trace (8-14) were not used.
- Recalibration windows of 100 and 200 outcomes were also run and are in the result files.

# Files and run time

`results/gate_v1.csv` and `results/gate_followup_v1.csv` hold all 9,340 runs, one row each. The `_summary.txt` files hold every table and verdict. The simulator passed 26 checks, including agreement with queueing theory for a single queue and exact agreement of every finish time with a separate queue calculation under all nine conditions. The runs took about 45 minutes on four processor cores, so the planned 12,360 runs should take one to two hours.
