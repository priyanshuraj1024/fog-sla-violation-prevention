"""The two estimates of the probability that a task misses its deadline on each target."""
from copy import copy

import numpy as np
from numba import njit
from scipy.special import expit, ndtr
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LinearRegression
from sklearn.neural_network import MLPClassifier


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

    def __init__(self, forest, calibrator=None, columns=None):
        self.columns = columns  # features used, None for all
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
        if self.columns is not None:
            features = features[:, self.columns]
        return _forest_mean(features, self.roots, self.left, self.right, self.feature,
                            self.threshold, self.value)

    def __call__(self, features):
        p = self.raw(features)
        return p if self.x is None else np.interp(p, self.x, self.y)

    def without_calibration(self):
        """V2: the same trees with their raw vote share."""
        other = copy(self)
        other.x = other.y = None
        return other


def fit_calibrator(p, y):
    """Isotonic calibration as two arrays for np.interp."""
    c = IsotonicRegression(out_of_bounds="clip", y_min=0.001, y_max=0.999).fit(p, y)
    return c.X_thresholds_, c.y_thresholds_


def fit_learned_risk(x, y, x_cal, y_cal, trees=60, min_leaf=20, seed=0, jobs=-1,
                     columns=None):
    if columns is not None:
        x, x_cal = x[:, columns], x_cal[:, columns]
    forest = RandomForestClassifier(trees, min_samples_leaf=min_leaf, n_jobs=jobs,
                                    random_state=seed).fit(x, y)
    calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0.001, y_max=0.999)
    calibrator.fit(forest.predict_proba(x_cal)[:, 1], y_cal)
    return LearnedRisk(forest, calibrator, columns)


class TwoStageModel:
    """Per target: a small neural network for success and a linear regression for service
    time. Predictions use the weights directly, which is faster than scikit-learn."""

    def __init__(self, x, y, latency, target, n_targets, hidden=(16,), seed=0):
        self.mean, self.scale = x.mean(axis=0), x.std(axis=0) + 1e-9
        z = self._scaled(x)
        self.networks, self.lines = [], []
        for i in range(n_targets):
            own = target == i
            net = MLPClassifier(hidden, early_stopping=True, max_iter=200, random_state=seed)
            net.fit(z[own], 1 - y[own])
            self.networks.append((net.coefs_, net.intercepts_))
            line = LinearRegression().fit(z[own], latency[own])
            self.lines.append((line.coef_, line.intercept_))

    def _scaled(self, x):
        return np.clip((x - self.mean) / self.scale, -10, 10)

    def success(self, z, i):
        weights, bias = self.networks[i]
        for w, b in zip(weights[:-1], bias[:-1]):
            z = np.maximum(z @ w + b, 0)
        return expit(z @ weights[-1] + bias[-1])[..., 0]

    def __call__(self, features):
        z = self._scaled(features)
        return (np.array([self.success(row, i) for i, row in enumerate(z)]),
                np.array([row @ w + b for row, (w, b) in zip(z, self.lines)]))


class LatencyBound:
    """LightGBM latency model with per-target conformal bounds, settings of [18]. It
    predicts the logarithm of latency (ours), because durations are heavy-tailed."""

    def __init__(self, x, latency, x_cal, latency_cal, target_cal, n_targets, seed=0):
        from lightgbm import LGBMRegressor

        from .baselines import conformal_offset
        model = LGBMRegressor(n_estimators=300, max_depth=8, learning_rate=0.05, num_leaves=63,
                              random_state=seed, n_jobs=4, verbose=-1)
        self.booster = model.fit(x, np.log(latency)).booster_
        residual = np.log(latency_cal) - self.log_latency(x_cal)
        self.offset = np.array([conformal_offset(residual[target_cal == i]) for i in range(n_targets)])

    def log_latency(self, features):
        return self.booster.predict(features, num_threads=1)
