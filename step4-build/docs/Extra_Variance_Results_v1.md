# Results of extra experiment E16 (exploratory)

25 December 2026. The rule in `Extra_Variance_Rule_v1.md` was written before these runs, but after the main results were known. The main results and hypotheses H1 to H3 are unchanged.

**Question.** Does the comparison change if the forest also receives the variance of the waiting work, which the formula uses?

**Answer.** Partly. Learning gains a little, but it still has no clear lead over the calibrated plain formula.

| | Old forest (main tests) | New forest (exploratory) |
|---|---|---|
| No change, against the plain formula | 0.27 [-0.12, 0.64], not supported | 0.48 [0.17, 0.80], p = 0.004; would meet the rule, but below 0.5 points |
| After a change, against the plain formula | C1, C2, C7, C8 | C1, C2, C3, C6, C7 would meet the rule |
| Clear leads over the calibrated plain formula | none of 9 | none of 9 |
| Clear leads over the calibrated log-normal formula | C1, C2, C8 | C1, C2, C3, C7, C8 |
| Lead over the plain formula at a shared 0.5 | 1.63 | 1.76 |
| Rule B, clear leads over a formula | none | 1 of 36 (C6, plain formula, 1.05) |

The direct difference between the new and the old forest is clear only for announced speeds with log-normal values (1.23 points). All figures are in `results/extra_variance_leads_v1.csv`.

**Checks.** 120 old runs were repeated and gave the same miss rates. Training without the new input gave back the frozen forests. Runs: 3,432 for tuning and 8,340 for the test, none missing.

**What it means.** The result for H1 depends on one input, so it should be read as open and not as evidence of no lead.
