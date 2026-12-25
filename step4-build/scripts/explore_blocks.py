"""Exploratory view of test plan Section 9, written after the freeze: does learning's lead
depend on how bursty a block is, or on how much its durations vary?

Writes results/final_blocks_v1.csv and prints Spearman rank correlations."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.experiment import ROOT, load_trace  # noqa: E402
from fogsim.plan import load_thresholds  # noqa: E402
from fogsim.trace import EXTRA_SEEDS, TEST_SEEDS  # noqa: E402

PAIRS = {"plain": ("learnedplain", "formulaplain"), "plain, calibrated": ("learnedplain", "formulacalplain"),
         "log-normal": ("learned", "formula"), "log-normal, calibrated": ("learned", "formulacal")}


def main():
    trace, own = load_trace(), load_thresholds()["own"]
    rows = []
    for seed in (*TEST_SEEDS, *EXTRA_SEEDS):
        b, size = trace._test_blocks[seed], trace.block_size
        _, start, duration = (a[b * size:(b + 1) * size] for a in trace._test)
        gaps = np.diff(np.sort(start))
        rows.append(dict(seed=seed, burstiness=gaps.std() / gaps.mean(), duration_variation=duration.std() / duration.mean()))
    blocks = pd.DataFrame(rows).set_index("seed")
    d = pd.read_csv(ROOT / "results" / "experiments_final_v1.csv", dtype={"cap": str})
    d = d[(d.workload == "tracelog") & (d.condition == "C0") & (d.cap == "0.2") & (d.load == 0.7) & (d.fog_nodes == 5)
          & (d.cloud_delay == 0.06) & (d.jitter == 0) & (d.rule == "A") & (d.training == "nominal")]

    def misses(method):
        q = d[(d.method == method) & np.isclose(d.theta, own[f"tracelog|A|{method}"])]
        return 100 * q.groupby("seed").miss_all.mean()

    for name, (learned, formula) in PAIRS.items():
        blocks[f"lead over {name}"] = misses(formula) - misses(learned)
    assert len(blocks) == 78 and not blocks.isna().any().any()
    blocks.round(4).to_csv(ROOT / "results" / "final_blocks_v1.csv")
    for prop in ("burstiness", "duration_variation"):
        for name in PAIRS:
            r = spearmanr(blocks[prop], blocks[f"lead over {name}"])
            print(f"{prop:20s} {name:24s} rho {r.statistic:5.2f}  p {r.pvalue:.3f}")
    print(blocks.describe().round(2).to_string())


if __name__ == "__main__":
    main()
