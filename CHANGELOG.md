# Changelog and version table

Project: Predictive SLA-Violation Prevention in Fog Computing

## Current versions

| Document | Current | Date | Earlier versions kept |
|---|---|---|---|
| target-conference/Conference_Shortlist | v1 (FiCloud 2027 chosen 2026-12-24) | 2026-12-23 | - |
| step1-litreview/Literature_Review_Table | v2 | 2026-12-23 | v1 |
| step1-litreview/Literature_Review_Slides | v2 | 2026-12-23 | v1 |
| step1-litreview/Research_Gaps_and_Novelty | v2 (novelty approved 2026-12-23) | 2026-12-23 | v1 |
| step1-litreview/Reading_Notes | v2 (adds to v1) | 2026-12-23 | v1 (P1-P11) |
| step2-test-methods/Test_Methodology_Survey | v2 | 2026-12-23 | v1 |
| step2-test-methods/Test_Plan | v4 with Addendum 1 | 2026-12-24 | v1, v2, v3 |
| step2-test-methods/feasibility_check | v1 (planning only) | 2026-12-23 | - |
| step3-proposal/Project_Proposal | v9 | 2026-12-25 | v1, v2, v3, v4, v5, v6, v7, v8 |
| step3-proposal/Faculty_Brief | v9 | 2026-12-25 | v1, v2, v3, v4, v5, v6, v7, v8 |
| Review 1 slides (online) | v8 | 2026-12-25 | v1, v2, v3, v4, v5, v6, v7 |
| Review 1 questions and answers (online) | v8 | 2026-12-25 | v1, v2, v3, v4, v5, v6, v7 |
| step4-build/docs/Gate_Results | v1, with Gate_Addendum v1 | 2026-12-24 | - |
| step4-build/docs/Experiment_Results | v2 | 2026-12-25 | v1 |
| step6-guide/Team_Guide | v1 | 2026-12-25 | - |
| step4-build/docs/Extra_Variance_Results | v1 (exploratory) | 2026-12-25 | - |
| step7-paper/Paper | v2 | 2026-12-25 | v1 |

## 2026-12-25
- Extra experiment E16, exploratory: a forest that also receives the variance of the waiting work (8,340 test runs). Its lead with no change is 0.48 points, and it still has no clear lead over the calibrated plain formula. The main results are unchanged.
- Paper v2 (8 pages) adds E16, says how the 35 trace functions were chosen, and treats H1 as open.
- Step 7: first full draft of the conference paper (step7-paper/v1), 7 pages in the IEEE two-column template including references. The numbers in the text are compared with the result files by a script. Authors, guide and college are still open.
- Final experiments complete: 38,868 runs on frozen code and settings, none missing or repeated.
- Results: with no change, the lead of learning over the plain formula is not supported (0.27 points, interval includes zero). Tuning each method's threshold removes 1.36 of the 1.63 points seen at a shared 0.5. After a change, a lead is supported in four of eight cases (0.5 to 1.2 points). Against the calibrated plain formula there is no clear lead.
- Added step4-build/docs/Experiment_Results_v1 with figures, tables and limits.
- Experiment_Results v2 corrects v1: tuning removes the lead over the plain formula only, not over the log-normal one. It adds the plan's labels, the study of forest variants, response time, energy and cost, and a block analysis. No run changed.
- Step 6: team guide v1 in plain English. Setup steps tested in a clean copy.
- Proposal v8, faculty brief v8, Review 1 slides v7 and question sheet v7 carry the final results in place of the tuning figures. Slides 14 and 15 show the results.
- Proposal v9, faculty brief v9, Review 1 slides v8 and question sheet v8 match results report v2. They correct v8 and v7: tuning removes most of the lead over the plain formula only, not over the log-normal formula. Energy, response time and training-data results are added to the proposal.

## 2026-12-24
- Proposal v4 and faculty brief v4 now match test plan v2: hypotheses, limits on cloud use, baseline details, the go or no-go test and reference [25].
- Review 1 slides v3 and question sheet v3 carry the same changes. The wording on the run-time check stays cautious because the early test has no result yet.
- Created this repository with the work from steps 1 to 3.
- Target conference chosen by the project owner: FiCloud 2027 (deadline 10 March 2027), with IEEE CONECCT 2027 as fallback.
- Main question chosen by the project owner: when machine learning beats a formula. The run-time check becomes a secondary, mostly negative result.
- Proposal v5, faculty brief v5, Review 1 slides v4 and question sheet v4 carry the new question, new hypotheses, early figures marked as not final, and dates fitted to FiCloud 2027. Test plan v2 still has the old hypotheses and needs version 3.
- Further search for work that compares learning with a formula: [26] to [29] added. The closest is [26], which compares bids and not miss probabilities.
- Test plan v3: hypotheses for the new main question fixed before trace days 8-14 are opened; 78 seeds for the hypotheses and 30 elsewhere; labels for ties; variants that explain the lead of learning; E14 added.
- Proposal v6, faculty brief v6, Review 1 slides v5 and question sheet v5 match test plan v3: 78 runs for the hypotheses and 30 elsewhere, the new E8, E9 and E14, and labels for ties.
- Test plan v4: tuning showed that the risk threshold of 0.5 was poor and that the lead of learning depends on it. Each method now gets its own tuned threshold, the hypotheses are restated, the calibrated formula is a main method, and a second dispatch rule is added. Written before any scheduling run on trace days 8-14.
- Proposal v7, faculty brief v7, Review 1 slides v6 and question sheet v6 match test plan v4. They correct one statement in v5 and v6: the claim that a better-fitted formula removes most of the lead of learning holds only at a risk threshold of 0.5. They also say that greedy scheduling and [18] beat our rule on the trace in tuning.
- Step 4 started: simulator, formula and learned risk, self-checking scheduler, recalibrated and averaged alternatives, with 26 automatic checks.
- Go or no-go test run (7,360 runs, rule written first): the self-checking scheduler did not pass at a risk threshold of 0.5.
- Exploratory follow-up (1,980 runs) with a log-normal fit of the durations.
- Risk threshold tuned after a greedy rule beat every risk method at 0.5. The go or no-go test repeated at 0.02 (1,800 runs): the self-checking scheduler shows no reliable benefit.
- Step 4 build extended: all baselines, failures, bursts, jitter, node scaling, dashboard, experiment list and analysis for test plan v4, with 72 automatic checks. Trace days 8-14 are locked until the freeze.
- Test plan v4, Addendum 1: a hypothesis now counts as supported only if the test is significant and the 95% interval lies above zero. The two uncalibrated formulas are nearly tied, so any claim must name the formula. Tuning results and details for the freeze recorded. Written before any scheduling run on trace days 8-14.
- Thresholds tuned for test plan v4 (21,450 runs) and all experiments rehearsed on two practice seeds (1,268 runs).
- Analysis: a hypothesis is supported only if its 95% interval also lies above zero (Test_Plan_v4_Addendum_1). Code and settings frozen, see step4-build/results/FREEZE.md.

## 2026-12-23
- Added a conference shortlist.
- Review extended from 11 to 22 studies; added a scheduler column, closest works, publisher filter and reading status.
- Novelty narrowed: earlier claim is already covered by [18] and [20]. New proposal is a per-node run-time check of the learned risk with a formula fallback.
- Novelty "self-checking scheduler" approved by the project owner.
- Proposal v3, faculty brief v3, Review 1 slides v2 and question sheet v2 now state the approved novelty. They also add the new baselines and experiments (trace, network delay, energy, cost, number of nodes) and remove the patent text.
- Proposal references renumbered to match the literature review: R1-R6 are now [12]-[17]; [18]-[24] added. Author order of [15] corrected.
- Name correction: arXiv:2511.16194 calls its method SemiTrust-and-Switch. Research_Gaps_and_Novelty_v2 says Trust-and-Switch.
- Methodology survey v2: extended to 22 studies, with a list of corrections to version 1.
- Test plan v2: tests for the run-time check and formula fallback, limited feedback, published baselines, Azure trace, cost limit, and a go or no-go test. Experiment numbers follow proposal v3, plus E13.
- Test plan v2 approved by the project owner, with the go or no-go test first.
- Added a small feasibility check. The run-time check helped in one of four conditions. Not for use in the paper.
- Corrected the publication year of P3 to 2021 in the table.

## 2026-12-22
- Proposal and faculty brief v2: corrected claims about earlier work and widened the cloud delay range.

## 2026-12-14
- First versions of steps 1, 2 and 3.

Nothing has been deleted. Files that are no longer needed go to a "deleted" folder.
