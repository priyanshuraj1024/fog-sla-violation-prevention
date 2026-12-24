"""Scheduling policies. Every risk-based policy uses the same dispatch rule and differs
only in the probability it feeds to that rule."""
from collections import deque

import numpy as np

from .config import CheckConfig
from .risk import formula_risk


class Policy:
    uses_cap = True
    central_queue = False  # True if tasks wait at the scheduler until a node is free

    def order(self, sim, tasks):
        """Order in which waiting tasks are placed: earliest deadline first."""
        return sorted(tasks, key=sim.absolute_deadline.__getitem__)

    def start(self, sim):
        pass

    def choose(self, sim, k):
        raise NotImplementedError


class LeastLoaded(Policy):
    def choose(self, sim, k):
        _, mean, _, _ = sim.observe(k)
        backlog = mean[:sim.cloud] - [sim.w.estimate[k] / n.told_speed.at(sim.env.now) for n in sim.nodes]
        return min(sim.usable_fog(), key=backlog.__getitem__)


class CloudOnly(Policy):
    uses_cap = False

    def choose(self, sim, k):
        return sim.cloud


class PerfectKnowledge(Policy):
    """Knows true durations and speeds, but still places tasks one at a time, so it is a
    strong reference and not a proven optimum."""

    def choose(self, sim, k):
        finish, limit, c = sim.true_finish(k), sim.absolute_deadline[k], sim.cloud
        fog = int(np.argmin(finish[:c]))
        if finish[fog] <= limit or not sim.cloud_allowed():
            return fog
        return c if finish[c] <= limit else int(np.argmin(finish))


class RandomDispatch(Policy):
    """Collects training data: fog nodes in proportion to speed, one task in six to the cloud."""

    def __init__(self, seed):
        self.rng = np.random.default_rng([seed, 29])
        self.features = []

    def choose(self, sim, k):
        seen = sim.observe(k)
        if sim.w.plain_estimate is not None:
            seen = (np.hstack([seen[0], sim.observe_plain(k, seen[0])]), *seen[1:])
        self.features.append((k, sim.env.now, seen))
        speeds = np.array(sim.cfg.fog_speeds)
        p = np.append(speeds / speeds.sum() * 5 / 6, 1 / 6)
        return self.rng.choice(len(p), p=p)


def dispatch_rule(risk, mean, theta, cloud_allowed, fog_nodes=None):
    """Lowest-risk fog node if any is below theta; otherwise the cloud if it is safer."""
    c = len(risk) - 1
    fog = min(range(c) if fog_nodes is None else fog_nodes, key=lambda i: (risk[i], mean[i]))
    if risk[fog] < theta or not cloud_allowed:
        return fog
    return c if risk[c] < risk[fog] else fog


def finish_rule(risk, finish, theta, targets):
    """Rule B: earliest estimated finish among targets with a risk below theta; if there is
    none, the lowest risk."""
    safe = [i for i in targets if risk[i] < theta]
    if safe:
        return min(safe, key=finish.__getitem__)
    return min(targets, key=lambda i: (risk[i], finish[i]))


class RiskPolicy(Policy):
    """Base: dispatch rule on self.risk(). Tracks outcomes when a subclass needs them."""
    needs_feedback = False

    def __init__(self, model=None):
        self.model = model

    def risk(self, features, learned, formula):
        raise NotImplementedError

    def choose(self, sim, k):
        features, mean, variance, room = sim.observe(k)
        formula = formula_risk(mean, variance, room)
        learned = self.model(features) if self.model else None
        risk = self.risk(features, learned, formula)
        if sim.cfg.rule == "B":  # mean - room orders targets by estimated finish
            target = finish_rule(risk, mean - room, sim.cfg.theta, sim.usable())
        else:
            target = dispatch_rule(risk, mean, sim.cfg.theta, sim.cloud_allowed(),
                                   sim.usable_fog())
        target = self.probe(sim, target, learned, formula)
        if self.needs_feedback:
            self.expect(sim, k, target, learned, formula)
        return target

    def probe(self, sim, target, learned, formula):
        return target

    def expect(self, sim, k, target, learned, formula):
        """The outcome is known at completion or at the deadline, whichever is first."""
        finish, limit = sim.true_finish(k)[target], sim.absolute_deadline[k]
        missed = float(finish > limit)
        sim.notify(min(finish, limit),
                   lambda: self.outcome(target, learned[target], formula[target], missed))

    def outcome(self, target, learned, formula, missed):
        pass


class FormulaRisk(RiskPolicy):
    def risk(self, features, learned, formula):
        return formula


class LearnedOnly(RiskPolicy):
    def risk(self, features, learned, formula):
        return learned


class CalibratedFormula(RiskPolicy):
    """V1: the formula followed by the calibration step of the forest."""

    def __init__(self, calibrator):
        super().__init__()
        self.calibrator = calibrator

    def risk(self, features, learned, formula):
        return np.interp(formula, *self.calibrator)


class LearnedBoth(LearnedOnly):
    """V4: one forest that sees the features under both sets of duration statistics."""

    def choose(self, sim, k):
        forest = self.model
        self.model = lambda x: forest(np.hstack([x, sim.observe_plain(k, x)]))
        target = super().choose(sim, k)
        self.model = forest
        return target


class AverageRisk(RiskPolicy):
    """A8: plain average of both estimates."""

    def risk(self, features, learned, formula):
        return (learned + formula) / 2


class SelfChecking(RiskPolicy):
    """Proposed: each target uses the learned risk or the formula, whichever has been
    more reliable on that target recently (Brier score)."""
    needs_feedback = True

    def __init__(self, model, check=CheckConfig(), seed=0):
        super().__init__(model)
        self.check = check
        self.rng = np.random.default_rng([seed, 31])

    def start(self, sim):
        self.env = sim.env
        n = sim.cloud + 1
        self.history = [deque(maxlen=self.check.window) for _ in range(n)]
        self.use_formula = np.zeros(n, dtype=bool)
        self.switch_log = []

    def risk(self, features, learned, formula):
        return np.where(self.use_formula, formula, learned)

    def probe(self, sim, target, learned, formula):
        if self.check.probe_share and self.rng.random() < self.check.probe_share:
            safe = [i for i in sim.usable()
                    if i != target and len(self.recent(i)) < self.check.min_outcomes
                    and max(learned[i], formula[i]) < sim.cfg.theta]
            if safe:
                return safe[self.rng.integers(len(safe))]
        return target

    def recent(self, i):
        since = self.env.now - self.check.recent_s
        return [h for h in self.history[i] if h[0] >= since]

    def expect(self, sim, k, target, learned, formula):
        if not self.check.full_feedback:
            return super().expect(sim, k, target, learned, formula)
        finish, limit = sim.true_finish(k), sim.absolute_deadline[k]
        for i, f in enumerate(finish):
            sim.notify(min(f, limit), lambda i=i, missed=float(f > limit):
                       self.outcome(i, learned[i], formula[i], missed))

    def outcome(self, target, learned, formula, missed):
        self.history[target].append((self.env.now, (learned - missed) ** 2, (formula - missed) ** 2))
        self._update(target)
        if self.check.shared_evidence and target < len(self.history) - 1:
            for i in range(len(self.history) - 1):
                if i != target:
                    self._update(i)

    def _update(self, i):
        evidence = self.recent(i) if self.check.shared_recent else self.history[i]
        if len(evidence) < self.check.min_outcomes:
            if not self.check.shared_evidence or i == len(self.history) - 1:
                return
            fog = range(len(self.history) - 1)
            evidence = [h for j in fog for h in (self.recent(j) if self.check.shared_recent
                                                 else self.history[j])]
            if len(evidence) < self.check.min_outcomes:
                return
        worse = sum(h[1] - h[2] for h in evidence) / len(evidence)
        before = self.use_formula[i]
        if not before and worse > self.check.margin:
            self.use_formula[i] = True
        elif before and worse <= 0:
            self.use_formula[i] = False
        if self.use_formula[i] != before:
            self.switch_log.append((self.env.now, i, bool(self.use_formula[i])))


class Recalibrating(RiskPolicy):
    """A7: always the learned risk, corrected per target by a logistic recalibration
    refitted on that target's recent outcomes. No switching."""
    needs_feedback = True
    refit_every = 10
    prior = 5.0  # ridge weight pulling the correction towards "no change"

    def __init__(self, model, window=50, min_outcomes=20):
        super().__init__(model)
        self.window, self.min_outcomes = window, min_outcomes

    def start(self, sim):
        n = sim.cloud + 1
        self.history = [deque(maxlen=self.window) for _ in range(n)]
        self.count = np.zeros(n, dtype=int)
        self.shift, self.slope = np.zeros(n), np.ones(n)

    @staticmethod
    def _logit(p):
        p = np.clip(p, 0.001, 0.999)
        return np.log(p / (1 - p))

    def risk(self, features, learned, formula):
        return 1 / (1 + np.exp(-(self.shift + self.slope * self._logit(learned))))

    def outcome(self, i, learned, formula, missed):
        self.history[i].append((self._logit(learned), missed))
        self.count[i] += 1
        if len(self.history[i]) >= self.min_outcomes and self.count[i] % self.refit_every == 0:
            self.shift[i], self.slope[i] = self._fit(np.array(self.history[i]))

    def _fit(self, data):
        """Ridge logistic regression by Newton steps, halved until the loss falls."""
        x = np.column_stack([np.ones(len(data)), data[:, 0]])
        y, start, penalty = data[:, 1], np.array([0.0, 1.0]), np.array([1.0, self.prior])

        def loss(b):
            z = x @ b
            return np.sum(np.logaddexp(0, z) - y * z) + 0.5 * np.sum(penalty * (b - start) ** 2)

        b, current = start, loss(start)
        for _ in range(20):
            p = 1 / (1 + np.exp(-(x @ b)))
            gradient = x.T @ (p - y) + penalty * (b - start)
            hessian = (x * (p * (1 - p))[:, None]).T @ x + np.diag(penalty)
            step = np.linalg.solve(hessian, gradient)
            while loss(b - step) > current and np.abs(step).max() > 1e-6:
                step = step / 2
            b = b - step
            new = loss(b)
            if current - new < 1e-6:
                break
            current = new
        return b[0], max(b[1], 0.05)
