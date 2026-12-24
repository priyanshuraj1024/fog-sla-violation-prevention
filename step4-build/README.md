# Step 4: simulator, risk estimates, schedulers and dashboard

Python code for the fog-cloud simulation. Everything is simulated; no hardware is needed.

| Path | Contents |
|---|---|
| `fogsim/config.py` | All settings, with our own assumptions marked |
| `fogsim/workload.py`, `trace.py` | Synthetic tasks, Azure Functions 2021 tasks, changes C0-C8, failures, bursts, noise |
| `fogsim/simulator.py` | Fog nodes, shared uplink and cloud (SimPy) |
| `fogsim/risk.py` | Formula risk, calibrated Random Forest risk, models of the published methods |
| `fogsim/policies.py` | The two dispatch rules, risk-based schedulers, run-time check, recalibration |
| `fogsim/baselines.py` | FCFS, EDF, Round Robin, greedy, PSG-M, safe heuristic, two-stage, UCTAS |
| `fogsim/plan.py` | Experiment list of test plan version 4 |
| `fogsim/experiment.py`, `statistics.py` | Runs with saving and resuming; tests, intervals and labels |
| `dashboard.py` | Streamlit dashboard |
| `tests/` | Automatic checks |
| `docs/` | Rule, results and addendum of the early go or no-go test |
| `results/` | Saved runs and tables |

## Set up

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

The real workload is optional for the dashboard. Download `AzureFunctionsInvocationTraceForTwoWeeksJan2021.rar` from https://github.com/Azure/AzurePublicDataset (folder `data`, CC-BY), unpack it, then:

```
python scripts/prepare_trace.py <path to the .txt file>
python scripts/train.py
streamlit run dashboard.py
```

## Experiments

```
python scripts/tune_thresholds.py                    # days 1-7
python scripts/run_experiments.py rehearsal          # two practice seeds, days 1-7
python scripts/evaluate_estimates.py rehearsal
python scripts/analyse_experiments.py rehearsal
```

Replace `rehearsal` with `final` for the real experiments on days 8-14. The code refuses to read those days until `results/FREEZE.md` exists. If a run stops, start the same command again; finished runs are kept and skipped.

The early go or no-go test is repeated with `run_gate.py`, `run_gate_followup.py`, `run_gate_threshold.py`, `analyse_gate.py` and `plot_gate.py`.

## Good to know

- Two published methods are re-implementations. The paper behind the two-stage method [20] was not available in full, and UCTAS [18] leaves two details open. Our choices are marked "(ours)" in `fogsim/baselines.py`.
- Perfect knowledge places tasks one at a time with true durations. It is a strong reference, not a proven optimum.
