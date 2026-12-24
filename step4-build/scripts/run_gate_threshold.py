"""Repeat of the go or no-go test with the tuned risk threshold (docs/Gate_Addendum_v1.md).

Usage: python scripts/run_gate_threshold.py"""
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one thread per worker process
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.config import CONDITIONS  # noqa: E402
from fogsim.experiment import ROOT, RunSpec, run_batch  # noqa: E402
from fogsim.trace import TUNING_SEEDS  # noqa: E402

METHODS = ("learned", "check", "recal", "average", "formula")

if __name__ == "__main__":
    run_batch([RunSpec(kind, condition, cap, "nominal", seed, method, theta=0.02)
               for kind in ("tracelog", "trace") for cap in ("0.2", "none")
               for condition in CONDITIONS for seed in TUNING_SEEDS for method in METHODS],
              ROOT / "results" / "gate_theta002_v1.csv")
