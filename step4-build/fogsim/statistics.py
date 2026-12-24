"""Paired statistics of the test plan, Section 8. A lead is (misses of the other method) -
(misses of the reference method) in percentage points on the same seed."""
import numpy as np
from scipy import stats

RESAMPLES = 10_000


def bootstrap_means(x, groups=None, seed=0):
    """Means of resampled seeds. `groups` resamples whole groups of neighbouring blocks."""
    rng = np.random.default_rng(seed)
    if groups is None:
        return x[rng.integers(len(x), size=(RESAMPLES, len(x)))].mean(axis=1)
    _, code = np.unique(groups, return_inverse=True)
    total, count = np.bincount(code, x), np.bincount(code)
    pick = rng.integers(len(count), size=(RESAMPLES, len(count)))
    return total[pick].sum(axis=1) / count[pick].sum(axis=1)


def holm(p):
    """Holm-adjusted p values."""
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    adjusted = np.maximum.accumulate((len(p) - np.arange(len(p))) * p[order])
    out = np.empty_like(p)
    out[order] = np.minimum(adjusted, 1.0)
    return out


def compare(lead, groups=None):
    """All figures reported for one paired comparison."""
    x = np.asarray(lead, dtype=float)
    means = bootstrap_means(x, groups)
    low, high = np.quantile(means, [0.025, 0.975])
    low90, high90 = np.quantile(means, [0.05, 0.95])
    moved = x[x != 0]
    if len(moved):
        p = stats.wilcoxon(x, zero_method="wilcox").pvalue
        ranks = stats.rankdata(np.abs(moved))
        rank_biserial = (ranks[moved > 0].sum() - ranks[moved < 0].sum()) / ranks.sum()
    else:
        p, rank_biserial = 1.0, 0.0
    sd = x.std(ddof=1) if len(x) > 1 else np.nan
    varied = len(x) > 1 and sd > 0
    return dict(n=len(x), lead=x.mean(), median=np.median(x), sd=sd, ci_low=low, ci_high=high,
                ci90_low=low90, ci90_high=high90, p_wilcoxon=p,
                p_t=stats.ttest_1samp(x, 0).pvalue if varied else 1.0,
                cohen_d=x.mean() / sd if varied else 0.0, rank_biserial=rank_biserial,
                seeds_ahead=int((x > 0).sum()), seeds_behind=int((x < 0).sum()))


def label(row, p):
    """Labels of Table 3; `p` is the (corrected) p value of the same comparison."""
    if row["ci_low"] > 0 and row["lead"] >= 0.5:
        return "reference better" if p < 0.05 else "unclear"
    if row["ci_high"] < 0 and row["lead"] <= -0.5:
        return "other better" if p < 0.05 else "unclear"
    if -1 <= row["ci90_low"] and row["ci90_high"] <= 1:
        return "no relevant difference"
    return "unclear"
