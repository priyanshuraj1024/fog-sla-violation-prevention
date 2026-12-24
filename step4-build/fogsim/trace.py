"""Azure Functions Invocation Trace 2021 (CC-BY), prepared by scripts/prepare_trace.py.

Days 1-7 are cut into consecutive blocks. Ten evenly spaced blocks are kept for tuning
seeds; the others train the predictor and give the known mean and variation of each
function. Days 8-14 are read only for test seeds."""
from pathlib import Path

import numpy as np

TUNING_SEEDS = range(500, 510)
TEST_SEEDS = range(1000, 1030)   # evenly spaced blocks, used by every experiment
EXTRA_SEEDS = range(1030, 1078)  # the other test blocks, added for the three hypotheses
FREEZE_FILE = Path(__file__).resolve().parents[1] / "results" / "FREEZE.md"
TRAIN_SEEDS = range(900, 960)
MIN_CALLS = 20


class Trace:
    def __init__(self, path, block_size=5000):
        z = np.load(path)
        week1 = z["day"] < 7
        self._train = tuple(z[k][week1] for k in ("fid", "start", "duration"))
        self._test = tuple(z[k][~week1] for k in ("fid", "start", "duration"))
        self.block_size = block_size
        n_blocks = len(self._train[0]) // block_size
        tune = np.linspace(0, n_blocks - 1, len(TUNING_SEEDS)).round().astype(int)
        fit = np.setdiff1d(np.arange(n_blocks), tune)
        self._week1_blocks = dict(zip(TUNING_SEEDS, tune))
        picks = np.linspace(0, len(fit) - 1, len(TRAIN_SEEDS)).round().astype(int)
        order = np.random.default_rng(0).permutation(len(TRAIN_SEEDS))
        self._week1_blocks |= dict(zip(TRAIN_SEEDS, fit[picks][order]))
        n_test = len(self._test[0]) // block_size
        self._test_blocks = dict(zip(
            TEST_SEEDS, np.linspace(0, n_test - 1, len(TEST_SEEDS)).round().astype(int)))
        rest = np.setdiff1d(np.arange(n_test), list(self._test_blocks.values()))
        self._test_blocks |= dict(zip(EXTRA_SEEDS, rest))
        self._fit_statistics(fit)

    def _fit_statistics(self, blocks):
        fid, _, duration = self._train
        use = np.isin(np.arange(len(fid)) // self.block_size, blocks)
        n = int(max(self._train[0].max(), self._test[0].max())) + 1
        groups = [duration[use & (fid == f)] for f in range(n)]
        known = np.array([len(g) >= MIN_CALLS for g in groups])
        self.mean = np.array([g.mean() if k else np.nan for g, k in zip(groups, known)])
        self.cv = np.array([g.std() / g.mean() if k else np.nan for g, k in zip(groups, known)])
        # same two statistics from a log-normal fit, less affected by rare very long calls
        logs = [np.log(np.maximum(g, 0.001)) for g in groups]
        s2 = np.array([max(g.var(), 1e-4) if k else np.nan for g, k in zip(logs, known)])
        self.log_mean = np.array([np.exp(g.mean() + v / 2) if k else np.nan
                                  for g, v, k in zip(logs, s2, known)])
        self.log_cv = np.sqrt(np.expm1(s2))
        # functions without enough history get the typical values
        for a in (self.mean, self.cv, self.log_mean, self.log_cv):
            a[~known] = np.median(a[known])

    def _slice(self, seed, n):
        if seed in self._week1_blocks:
            return self._train, self._week1_blocks[seed] * self.block_size
        if not FREEZE_FILE.exists():
            raise RuntimeError("days 8-14 stay closed until the code is frozen (results/FREEZE.md)")
        return self._test, self._test_blocks[seed] * self.block_size

    def block_numbers(self, seeds):
        """Position in time of each seed's block."""
        known = self._week1_blocks | self._test_blocks
        return np.array([known[s] for s in seeds])

    def block(self, seed, n):
        data, i = self._slice(seed, n)
        return tuple(a[i:i + n].copy() for a in data)

    def other_mix_block(self, seed, n):
        """A block about half the period away, where other functions dominate."""
        data, i = self._slice(seed, n)
        blocks = len(data[0]) // self.block_size
        j = (i // self.block_size + blocks // 2) % blocks * self.block_size
        return tuple(a[j:j + n].copy() for a in data)
