# Step 4: simulator, risk predictors and schedulers

Python code for the fog-cloud simulation. Everything is simulated; no hardware is needed.

| Path | Contents |
|---|---|
| `fogsim/config.py` | All settings, with our own assumptions marked |
| `fogsim/workload.py`, `trace.py` | Synthetic tasks, Azure Functions 2021 tasks, and the changes C0-C8 |
| `fogsim/simulator.py` | Fog nodes, shared uplink and cloud (SimPy) |
| `fogsim/risk.py` | Formula risk and calibrated Random Forest risk |
| `fogsim/policies.py` | Dispatch rule, self-checking scheduler, alternatives and simple baselines |
| `fogsim/experiment.py` | Runs, metrics, saving after every run and resuming |
| `tests/` | Checks of the simulator and of the run-time check |
| `docs/Gate_Rule_v1.md` | Rule for the go or no-go test, written before it was run |
| `docs/Gate_Results_v1.md` | Results: the self-checking scheduler did not pass |

## Run it

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
# download and unpack AzureFunctionsInvocationTraceForTwoWeeksJan2021.rar from
# https://github.com/Azure/AzurePublicDataset (folder data, CC-BY), then:
python scripts/prepare_trace.py <path to the .txt file>
python scripts/train.py
python scripts/run_gate.py            # go or no-go test
python scripts/run_gate_followup.py   # repeat with a stronger formula
python scripts/analyse_gate.py && python scripts/analyse_gate.py followup
python scripts/plot_gate.py
```

If a run stops, start the same command again. Finished runs are kept and skipped.
