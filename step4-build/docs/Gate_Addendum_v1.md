# Addendum to the go or no-go test: the risk threshold

Written on 24 December 2026, after `Gate_Results_v1.md`.

**What was wrong.** The dispatch rule sends a task to the cloud only when no fog node has a risk below a threshold. The test used the planned starting value, 0.5. Once all baselines were built, a simple greedy rule beat every risk method, because 0.5 leaves the cloud unused for too long. On the tuning seeds with no change, 0.02 gave the lowest average misses (`results/tune_theta_v1_summary.txt`).

**Does the verdict on self-checking change?** The main version was run again with a threshold of 0.02 on the Azure trace (`results/gate_theta002_v1.csv`, 10 tuning seeds).

| Trace panel | Target of 0.5 points reached in | Meets the written rule |
|---|---|---|
| 20% cloud limit, plain duration values (the original primary panel) | C2 (1.56), C6 (1.61) | Yes |
| 20% cloud limit, better-fitted values | C3 (0.57), C7 (0.62) | No, recalibration does better |
| No cloud limit, plain values | C7 (6.07) | No |
| No cloud limit, better-fitted values | C7 (3.13) | No |

So at 0.02 the check does meet the rule in the original primary panel. This is weak evidence. The 95% intervals of both gains include zero (C2: -0.38 to 4.68; C6: -0.21 to 4.88), a few seeds produce most of the gain (the check was better on only 4 and 2 of 10 seeds, and worse on 2 and 1), and the result disappears with better-fitted values. The threshold was also changed after the first result was known.

**Consequence.** "The check failed" should read "the check showed no reliable benefit". It stays a secondary method and is tested again on unused data with fixed settings.
