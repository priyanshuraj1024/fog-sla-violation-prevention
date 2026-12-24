# Predictive SLA-Violation Prevention in Fog Computing

A simulation study of a fog scheduler that predicts which tasks will miss their deadlines, checks those predictions while it runs, and falls back to a simple formula where the predictions become unreliable.

**Status (24 December 2026):** the simulator, both risk estimates and the self-checking scheduler are built. In the go or no-go test the self-checking scheduler did not lower deadline misses enough to be the main claim ([results](step4-build/docs/Gate_Results_v1.md)). The main claim is being decided.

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
2. The scheduler takes tasks in earliest-deadline-first order and places each one using the estimate currently trusted on each node.
3. As tasks finish, both estimates are scored against the real outcomes, separately for each node. A node uses the formula while the learned estimate is less reliable.

Predicting a violation before placement is not new. The contribution is limited to the per-node check and fallback. In a small feasibility check, the run-time check helped in one of four conditions, so the build starts with a go or no-go test.

## Planned evaluation

| Item | Plan |
|---|---|
| Baselines | Round Robin, least-loaded, cloud-only, EDF, earliest finish time, formula risk without ML, published methods re-implemented, and an oracle as upper reference |
| Workloads | Synthetic load and the Azure Functions 2021 trace |
| Conditions | Load, noise, bursts, network delay and jitter, node slowdown and failure, workload shift, number of nodes, energy and cost |
| Statistics | 30 paired seeds, 95% confidence intervals, Wilcoxon tests with Holm correction, effect sizes |

The full design is in [Test_Plan_v2.docx](step2-test-methods/Test_Plan_v2.docx).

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
- [ ] Step 4: simulator, risk predictor, scheduler, baselines and dashboard (Python, SimPy, scikit-learn, Matplotlib, Streamlit)
- [ ] Step 5: experiments and statistical analysis
- [ ] Step 6: project guide

## Branches

| Branch | Purpose |
|---|---|
| `main` | Finished, checked work only |
| `develop` | Where completed phases are combined and tested |
| `phase-4-build` | Current work: simulator, predictor and scheduler |

See [CONTRIBUTING.md](CONTRIBUTING.md) for how work moves between them.

## Papers and licence

The reviewed papers belong to their publishers and are not included here. No licence has been chosen for this repository yet, so all rights are reserved.
