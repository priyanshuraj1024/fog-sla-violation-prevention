# Extra experiment E16: a forest that also receives the variance of the waiting work

Written on 25 December 2026, before any run of this experiment, and **after the main results were known**. It is exploratory. It does not change H1 to H3 or any earlier run.

**Reason.** The formula uses the summed variance of the work waiting on each target. The forest did not receive it. This was noticed while the paper was being written, so the two sides did not have fully equal information.

**Change.** One more input for the forest: the standard deviation, in seconds, of the work waiting on the target (zero for the cloud), exactly as the formula sees it. Everything else stays the same: training blocks, random placement, 60 trees, minimum leaf size chosen from 5, 20, 50 and 100 by Brier score, isotonic calibration. One forest uses the plain duration values and one the log-normal values.

**Threshold.** Tuned like all others: 11 values, 26 blocks of days 1-7, three draws, for rules A and B. The lowest mean miss rate wins; the smaller value wins a tie.

**Test runs.**
- Rule A, own threshold: C0 to C8, 78 blocks, five draws.
- Rule A, shared threshold of 0.5: C0, 78 blocks, five draws.
- Rule B, own threshold: C0 to C8, 30 blocks, one draw.

**Comparisons.** The new forest against the formula with the same duration values, uncalibrated and calibrated, and against the old forest. The saved runs of the formulas and the old forest are used, because every method replays the same tasks. Statistics and labels are those of the test plan: C0 alone, Holm correction over the eight changes, and Holm correction over all comparisons under rule B.

**Check first.** A sample of old runs is repeated and must equal the saved values.

**Reporting.** Reported next to the current results whatever the outcome, and marked as added after the main results were known.
