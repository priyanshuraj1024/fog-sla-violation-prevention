# Go or no-go test: rule and settings, fixed before the runs

Written on 24 December 2026, before any run on the tuning seeds. It fills in details that Section 7 of `Test_Plan_v2.docx` leaves open.

**Question.** Does the run-time check (switching a node from the learned risk to the formula) lower deadline misses enough to be the main claim of the paper?

**Measure.** Deadline-miss rate, in % of the tasks in the second half of the run, after the change (lower is better). The result for the whole run is reported beside it.

**Comparison.** Each method against the learned risk with no check, on the same seed and task stream. Ten tuning seeds (500-509), 5,000 tasks per run, 70% load.

**Panels.** Two workloads (synthetic, Azure trace) and two cloud limits (at most 20% of tasks to the cloud, or no limit). The Azure trace with the 20% limit is the primary panel, because the main hypotheses are stated on the trace and the plan requires a cloud limit.

**Rule, applied in each panel**

1. *Helps*: the self-checking scheduler lowers misses by at least 0.5 points on average in two or more of C1-C8.
2. *Harmless*: it adds no more than 0.5 points under C0.
3. *Not replaceable*: averaged over the conditions in which it helps, it has fewer misses than both the recalibrated risk (A7) and the plain average (A8).

The self-checking scheduler stays the main claim only if all three hold in the primary panel. Success in another panel only is reported as partial.

**Main version of the check.** Window 50, margin 0.02, no probing (the starting values in the plan). Other versions (shared evidence, 2% safe probing, full feedback, windows 50/100/200, margins 0.01/0.02/0.05) are also run and all reported. If one of them passes where the main version fails, that is stated, together with the fact that it was picked after seeing the results.

**Choices the plan left open**

| Item | Choice |
|---|---|
| Trace blocks | The plan calls for tuning seeds separate from training. Ten blocks of 5,000 calls from days 1-7 are held out for tuning; other blocks of days 1-7 train the predictor. Days 8-14 are not touched |
| C1 on the trace | The second half comes from a block about half a week away, where other functions dominate. The plan says "the later week", which would use up test data |
| C2 | The fastest node drops to 40% speed at mid-run and recovers at 80% of the run |
| C3 | Announced node speeds change to 2400, 5000, 4000, 3000, 2000 MIPS |
| C8 on the trace | Real durations are multiplied by random noise with mean 1 and variation 2 |
| Trace arrivals | Real arrival pattern, stretched so that average load is 70%. Bursts are kept |
| Recalibration (A7) | Per-node logistic correction of the learned risk, refitted every 10 outcomes on the last 50 (also 100 and 200) |
| Training for C4 repeat | Cloud delay drawn from 20-400 ms per run, instead of 60 ms only |
