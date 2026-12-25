# Predictive SLA-Violation Prevention in Fog Computing

A simulation study of when a trained model predicts missed deadlines in fog scheduling better than a formula given the same information, and when it does not.

**Status (24 December 2026):** the literature review, proposal, test plan, simulator, all comparison methods and a dashboard are done. The final experiments have not been run, so there are no final results.

## Problem

Fog nodes sit close to IoT devices and answer quickly, but they are small and unevenly loaded. A task that finishes after its deadline is a Service Level Agreement (SLA) violation. Recent schedulers use learned predictions to avoid such misses, but a prediction can become unreliable when the workload or a node changes.

## Proposed approach

```mermaid
flowchart LR
    A[IoT devices] --> B[Two risk estimates<br/>Random Forest and formula]
    B --> C[Risk-aware scheduler]
    C --> D[5 fog nodes]
    C --> E[Cloud]
    D --> F[Finished tasks]
    E --> F
    F --> G[Run-time check<br/>per node]
    G -->|which estimate to trust| C
    M[System monitor] --> B
    D -.-> M
    E -.-> M
```

1. A calibrated Random Forest and a simple formula each estimate the probability that a task misses its deadline on each node.
2. The scheduler takes tasks in earliest-deadline-first order and places each one using the estimate under test. The rule stays the same, so any difference comes from the estimate.
3. The formula is fitted in two ways: with the plain average and spread of past durations, and with a log-normal fit.
4. A secondary experiment adds a run-time check that scores both estimates on each node and switches to the more reliable one. It gave no reliable benefit.

Predicting a violation before placement is not new, and neither is comparing learning with a heuristic. The contribution is limited to a controlled comparison of a learned and a formula-based miss probability inside one fog scheduling rule.

## Main results

Final tests: 38,868 simulated runs, with 78 unused blocks of the Azure Functions trace for the hypotheses. A lead is the drop in missed deadlines, in percentage points, when the learned estimate replaces the plain formula.

- With no change during the run, the lead of learning is not supported (0.27 points, 95% interval -0.12 to 0.64).
- With a shared risk threshold of 0.5, the lead was 1.63 points. Tuning each method's own threshold removed 1.36 of them. Over the log-normal formula the lead was small from the start and did not change (0.34 and 0.35 points).
- After a change, learning led in four of eight cases, by 0.5 to 1.2 points. The smallest of these leads (0.48) is below the 0.5 points set in advance as relevant.
- Against the plain formula with calibration, learning had no clear lead. Calibration, and not the forest, explains the lead over that formula.
- Greedy scheduling did at least as well as the risk-based rule on the trace, so this project does not claim the best scheduler.

Everything is simulated. Details are in the [results report](step4-build/docs/Experiment_Results_v2.docx) and Section 7.1 of the proposal. New team members should start with the [team guide](step6-guide/Team_Guide_v1.docx).

## Evaluation

| Item | Plan |
|---|---|
| Baselines | Round Robin, least-loaded, cloud-only, EDF, earliest finish time, formula risk without ML (two fits), published methods re-implemented, and an oracle as upper reference |
| Workloads | Synthetic load and the Azure Functions 2021 trace |
| Conditions | Load, noise, bursts, network delay and jitter, node slowdown and failure, workload shift, number of nodes, energy and cost |
| Statistics | 78 trace blocks for the hypotheses and 30 paired seeds elsewhere, 95% confidence intervals, Wilcoxon tests with Holm correction, effect sizes |

The design and the fixed hypotheses are in [Test_Plan_v4.docx](step2-test-methods/Test_Plan_v4.docx) and its [Addendum 1](step2-test-methods/Test_Plan_v4_Addendum_1.docx). The research questions are in [Project_Proposal_v9.docx](step3-proposal/Project_Proposal_v9.docx).

## Repository layout

| Folder | Contents |
|---|---|
| [`step1-litreview/`](step1-litreview) | Review of 22 studies: table, slides, reading notes, research gaps |
| [`step2-test-methods/`](step2-test-methods) | Survey of evaluation practice, test plan, feasibility check |
| [`step3-proposal/`](step3-proposal) | Project proposal and faculty brief |
| [`review1/`](review1) | Source of the Review 1 slides |
| [`target-conference/`](target-conference) | Conference shortlist |
| [`step4-build/`](step4-build) | Simulator, risk predictors, schedulers, tests and early results |
| [`REFERENCES.md`](REFERENCES.md) | Studies cited in the project |
| [`CHANGELOG.md`](CHANGELOG.md) | Version table and history |

Earlier versions of each document are kept beside the current one. The version table in the changelog shows which to use.

## Roadmap

- [x] Step 1: literature review
- [x] Step 2: evaluation survey and test plan
- [x] Step 3: proposal and faculty brief
- [x] Step 4: simulator, risk predictor, scheduler, baselines and dashboard (Python, SimPy, scikit-learn, Matplotlib, Streamlit)
- [x] Step 5: experiments and statistical analysis
- [x] Step 6: project guide

## Branches

| Branch | Purpose |
|---|---|
| `main` | Finished, checked work only |
| `develop` | Where completed phases are combined and tested |
| `phase-4-build` | Steps 4 to 6, merged into `develop` and `main` |

See [CONTRIBUTING.md](CONTRIBUTING.md) for how work moves between them.

## Papers and licence

The reviewed papers belong to their publishers and are not included here. No licence has been chosen for this repository yet, so all rights are reserved.
