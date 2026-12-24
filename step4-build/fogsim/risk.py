"""The two estimates of the probability that a task misses its deadline on each target."""
import numpy as np
from numba import njit
from scipy.special import ndtr
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression


def formula_risk(mean, variance, room):
    """Log-normal completion time with the given mean and variance against the time left."""
    s2 = np.log1p(variance / mean ** 2)
    left = np.maximum(room, 1e-9)
    p = ndtr((np.log(mean) - s2 / 2 - np.log(left)) / np.sqrt(s2))
    return np.where(room > 0, p, 1.0)


@njit(cache=True)
def _forest_mean(rows, roots, left, right, feature, threshold, value):
    out = np.zeros(len(rows))
    for r in range(len(rows)):
        for node in roots:
            while left[node] != -1:
                node = left[node] if rows[r, feature[node]] <= threshold[node] else right[node]
            out[r] += value[node]
    return out / len(roots)


class LearnedRisk:
    """Random Forest with isotonic calibration. The fitted trees are copied into flat
    arrays because the standard predict call takes several milliseconds for six rows."""

    def __init__(self, forest, calibrator=None):
        trees = [t.tree_ for t in forest.estimators_]
        self.roots = np.cumsum([0] + [t.node_count for t in trees[:-1]])

        def join(name, shift=False):
            parts = [getattr(t, name) for t in trees]
            if shift:
                parts = [np.where(p >= 0, p + r, -1) for p, r in zip(parts, self.roots)]
            whole = np.concatenate(parts)
            return whole.astype(np.int32) if whole.dtype.kind == "i" else whole

        self.left, self.right = join("children_left", True), join("children_right", True)
        self.feature, self.threshold = join("feature"), join("threshold")
        self.value = np.concatenate([t.value[:, 0, 1] / t.value[:, 0].sum(axis=1) for t in trees])
        self.x = self.y = None
        if calibrator is not None:
            self.x, self.y = calibrator.X_thresholds_, calibrator.y_thresholds_

    def raw(self, features):
        return _forest_mean(features, self.roots, self.left, self.right, self.feature,
                            self.threshold, self.value)

    def __call__(self, features):
        p = self.raw(features)
        return p if self.x is None else np.interp(p, self.x, self.y)


def fit_learned_risk(x, y, x_cal, y_cal, trees=60, min_leaf=20, seed=0, jobs=-1):
    forest = RandomForestClassifier(trees, min_samples_leaf=min_leaf, n_jobs=jobs,
                                    random_state=seed).fit(x, y)
    calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0.001, y_max=0.999)
    calibrator.fit(forest.predict_proba(x_cal)[:, 1], y_cal)
    return LearnedRisk(forest, calibrator)
