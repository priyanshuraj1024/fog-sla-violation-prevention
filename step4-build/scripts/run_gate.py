"""Go or no-go test (docs/Gate_Rule_v1.md). Safe to stop and restart: finished runs are kept.

Usage: python scripts/run_gate.py [workers]"""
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
MAIN = ("learned", "check", "recal", "average", "formula", "check_shared", "check_probe",
        "check_full", "perfect")
REFERENCE = ("leastloaded", "cloudonly")  # not affected by the cloud limit
GRID = [f"check_w{w}_m{m}" for w in (50, 100, 200) for m in (0.01, 0.02, 0.05)
        if (w, m) != (50, 0.02)] + ["recal_w100", "recal_w200"]


def specs():
    out = []
    for kind in ("trace", "synthetic"):
        for cap in ("0.2", "none"):
            for condition in CONDITIONS:
                for seed in TUNING_SEEDS:
                    methods = MAIN + tuple(GRID) + (REFERENCE if cap == "0.2" else ())
                    out += [RunSpec(kind, condition, cap, "nominal", seed, m, LOAD, theta=THETA) for m in methods]
                    if condition == "C4":
                        out += [RunSpec(kind, condition, cap, "varied", seed, m, LOAD, theta=THETA)
                                for m in ("learned", "check", "recal", "average")]
    return out


if __name__ == "__main__":
    run_batch(specs(), ROOT / "results" / "gate_v1.csv", int(sys.argv[1]) if len(sys.argv) > 1 else 4)
