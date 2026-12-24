# Follow-up to the go or no-go test

Written on 24 December 2026, after the results of `Gate_Rule_v1.md` were known and before the full follow-up runs. It is exploratory and cannot turn the test into a pass by itself.

1. **Stronger formula (panel `tracelog`).** On the trace, the formula used the plain average and SD of each function's duration. A few very long calls distort both. A quick look with values from a log-normal fit made the formula much better, so the main test may have been unfair to the formula and to the check that falls back on it. Here every method gets the log-normal values, and the Random Forest is retrained on them. Task streams and deadlines do not change. The same rule is applied.
2. **Shared evidence.** In the main test this version counted outcomes of any age, so after the start it behaved like the main version. `check_shared_recent` counts only outcomes from the last 30 s and is run in all panels.
