# Changelog and version table

Project: Predictive SLA-Violation Prevention in Fog Computing

## Current versions

| Document | Current | Date | Earlier versions kept |
|---|---|---|---|
| target-conference/Conference_Shortlist | v1 | 2026-12-23 | - |
| step1-litreview/Literature_Review_Table | v2 | 2026-12-23 | v1 |
| step1-litreview/Literature_Review_Slides | v2 | 2026-12-23 | v1 |
| step1-litreview/Research_Gaps_and_Novelty | v2 (novelty approved 2026-12-23) | 2026-12-23 | v1 |
| step1-litreview/Reading_Notes | v2 (adds to v1) | 2026-12-23 | v1 (P1-P11) |
| step2-test-methods/Test_Methodology_Survey | v2 | 2026-12-23 | v1 |
| step2-test-methods/Test_Plan | v2 (approved 2026-12-23) | 2026-12-23 | v1 |
| step2-test-methods/feasibility_check | v1 (planning only) | 2026-12-23 | - |
| step3-proposal/Project_Proposal | v3 | 2026-12-23 | v1, v2 |
| step3-proposal/Faculty_Brief | v3 | 2026-12-23 | v1, v2 |
| Review 1 slides (online) | v2 | 2026-12-23 | v1 |
| Review 1 questions and answers (online) | v2 | 2026-12-23 | v1 |
| step4-build/docs/Gate_Results | v1 | 2026-12-24 | - |

## 2026-12-24
- Created this repository with the work from steps 1 to 3.
- Step 4 started: simulator, formula and learned risk, self-checking scheduler, recalibrated and averaged alternatives, with 26 automatic checks.
- Go or no-go test run (7,360 runs, rule written first): the self-checking scheduler did not pass. The main claim is waiting for the project owner's decision.
- Exploratory follow-up (1,980 runs): with a better-fitted formula, the learned risk keeps only a small lead.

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
