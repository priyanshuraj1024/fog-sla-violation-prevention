"""Follow-up runs (docs/Gate_Followup_v1.md). Safe to stop and restart.

Usage: python scripts/run_gate_followup.py [workers]"""
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one thread per worker process
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.config import CONDITIONS  # noqa: E402
from fogsim.experiment import ROOT, RunSpec, run_batch  # noqa: E402
from fogsim.trace import TUNING_SEEDS  # noqa: E402

LOAD = 0.7
THETA = 0.5  # the value in use when this test was run
STRONGER = ("learned", "check", "recal", "recal_w200", "average", "formula", "check_probe",
            "check_full", "check_shared_recent")


def specs():
    return [RunSpec(kind, condition, cap, "nominal", seed, method, LOAD, theta=THETA)
            for kind, methods in (("tracelog", STRONGER), ("trace", STRONGER[-1:]),
                                  ("synthetic", STRONGER[-1:]))
            for cap in ("0.2", "none") for condition in CONDITIONS
            for seed in TUNING_SEEDS for method in methods]


if __name__ == "__main__":
    run_batch(specs(), ROOT / "results" / "gate_followup_v1.csv",
              int(sys.argv[1]) if len(sys.argv) > 1 else 4)
