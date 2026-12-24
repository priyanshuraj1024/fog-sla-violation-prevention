"""Run the experiments of the test plan. Safe to stop and restart.

Usage: python scripts/run_experiments.py rehearsal [workers]   two tuning seeds, days 1-7
       python scripts/run_experiments.py final [workers]       test seeds, days 8-14; needs
                                                               results/FREEZE.md"""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one thread per worker process
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.experiment import ROOT, run_batch  # noqa: E402
from fogsim.plan import REHEARSAL_SEEDS, all_runs, experiments, load_thresholds  # noqa: E402
from fogsim.trace import FREEZE_FILE  # noqa: E402


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("rehearsal", "final"):
        raise SystemExit(__doc__)
    if mode == "final" and not FREEZE_FILE.exists():
        raise SystemExit("results/FREEZE.md is missing: freeze code, models and settings first")
    thresholds = load_thresholds()
    specs = all_runs(experiments(thresholds) if mode == "final"  # hypotheses come first
                     else experiments(thresholds, REHEARSAL_SEEDS, (), draws=(0, 1)))
    begin = time.time()
    run_batch(specs, ROOT / "results" / f"experiments_{mode}_v1.csv",
              int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    print(f"{len(set(specs))} different runs; this session took {(time.time() - begin) / 60:.1f} minutes")


if __name__ == "__main__":
    main()
