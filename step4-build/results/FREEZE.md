# Freeze record

Frozen on 24 December 2026, 23:04 UTC, before any scheduling run on days 8-14 of the trace.

- **Code, settings and analysis script:** commit `0e2058772f758224cec52a1b15d625b67931a91e`.
- **Plan:** `Test_Plan_v4.docx` with `Test_Plan_v4_Addendum_1.docx`.
- **Trained models:** checksums in `model_checksums.txt`.
- **Final set:** 574 different settings, 38,868 runs. Version 4 gave 615 and 40,050 because it counted shared settings more than once.
- **Stronger uncalibrated formula on the trace:** plain, with 19.43% misses in tuning against 19.45% for the log-normal fit. This is nearly a tie. The paper may say that learning beats "the formulas" only if the log-normal pair meets the same conditions as H1 and H3.
- **Support rule:** significant test (Holm-corrected in H3), positive mean and 95% interval above zero.
- **Libraries:** Python 3.13.18, lightgbm 4.7.0, numba 0.68.1, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, scipy 1.18.1, simpy 4.1.2.

## Thresholds

Names ending in "plain" use the plain average and SD of past durations. The others use the log-normal fit.

| Workload | Rule | Method | Threshold |
|---|---|---|---|
| synthetic | A | formula | 0.05 |
| synthetic | A | formulacal | 0.05 |
| synthetic | A | learned | 0.02 |
| synthetic | B | formula | 0.7 |
| synthetic | B | formulacal | 0.05 |
| synthetic | B | learned | 0.1 |
| trace | A | average | 0 |
| trace | A | check | 0.01 |
| trace | A | formula | 0 |
| trace | A | formulacal | 0 |
| trace | A | formulacalplain | 0.02 |
| trace | A | formulaplain | 0.01 |
| trace | A | learned | 0.01 |
| trace | A | learned varied | 0.01 |
| trace | A | learned_n100 | 0.002 |
| trace | A | learned_n1000 | 0.02 |
| trace | A | learned_n10000 | 0.01 |
| trace | A | learned_n300 | 0 |
| trace | A | learnedboth | 0.01 |
| trace | A | learnednofinish | 0.01 |
| trace | A | learnedplain | 0.01 |
| trace | A | learnedraw | 0.01 |
| trace | A | recal | 0.005 |
| trace | B | formula | 0.1 |
| trace | B | formulacal | 0.3 |
| trace | B | formulacalplain | 0.3 |
| trace | B | formulaplain | 0.5 |
| trace | B | learned | 0.2 |
| trace | B | learnedplain | 0.02 |

## Disclosures

- The known mean and variation of each function come from all blocks of days 1-7 except the ten tuning blocks (seeds 500-509). They include the 16 extra tuning blocks (seeds 944-959). No model was trained or checked on those 26 blocks. Section 5 of the addendum says "all of days 1-7", which is slightly wrong.
- Seeds 950-953 were also used in short trial runs.
- Call counts and mean durations per function of days 8-14 were printed while the blocks were being chosen.
- Under C8, the added noise is drawn again for each of the five draws.
- Perfect knowledge runs once per block on all 78 blocks, only as a reference and to mark overloaded blocks.
- If two thresholds give the same mean miss rate, the smaller one is used.
- The small forests of E14 have their own thresholds.

## Rule after the freeze

No setting changes because of a result. If a fault is found, it is corrected, every affected method is run again, and the fault and both sets of figures are reported.
