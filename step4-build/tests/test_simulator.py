import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim import policies as P  # noqa: E402
from fogsim.config import CONDITIONS, CheckConfig, SystemConfig  # noqa: E402
from fogsim.risk import formula_risk  # noqa: E402
from fogsim.simulator import Simulation, StepFunction  # noqa: E402
from fogsim.workload import Workload, make_workload  # noqa: E402


class Recorder(P.Policy):
    """Random placement that also notes the finish time predicted from true values."""

    def start(self, sim):
        self.rng, self.expected = np.random.default_rng(1), {}

    def choose(self, sim, k):
        i = self.rng.integers(sim.cloud + 1)
        self.expected[k] = sim.true_finish(k)[i]
        return i


class OneNode(P.Policy):
    def choose(self, sim, k):
        return 0


def toy_model(features):
    return np.full(len(features), 0.9)


@pytest.mark.parametrize("condition", CONDITIONS)
def test_every_task_finishes_exactly_when_the_queue_model_says(condition):
    w = make_workload("synthetic", condition, 1, 0.7, n=1500)
    sim = Simulation(w, Recorder(), use_cap=False).run()
    assert not np.isnan(sim.finish).any()
    expected = np.array([sim.policy.expected[k] for k in range(len(w))])
    np.testing.assert_allclose(sim.finish, expected, atol=1e-6)


def test_single_queue_matches_pollaczek_khinchine():
    rng, n, load, cv = np.random.default_rng(3), 200_000, 0.6, 0.5
    s2 = np.log1p(cv ** 2)
    work = rng.lognormal(-s2 / 2, np.sqrt(s2), n) * 0.1
    arrival = np.cumsum(rng.exponential(0.1 / load, n))
    w = Workload(arrival, np.full(n, 0.1), np.full(n, cv), work, np.full(n, 1.0),
                 np.ones(n), arrival[n // 2], arrival[-1], [[(0.0, 1.0)]], [[(0.0, 1.0)]], [(0.0, 0.0)])
    cfg = SystemConfig(fog_mips=(4000.0,), fog_delay_s=(0.0,), dispatch_interval_s=1e-5)
    sim = Simulation(w, OneNode(), cfg).run()
    waiting = np.mean(sim.finish - arrival - work)
    theory = load * 0.1 * (1 + cv ** 2) / (2 * (1 - load))
    assert waiting == pytest.approx(theory, rel=0.04)


def test_speed_change_during_a_task():
    f = StepFunction([(0.0, 1.0), (10.0, 0.5), (20.0, 1.0)])
    assert f.time_to_do(9.0, 2.0) == pytest.approx(12.0)
    assert f.time_to_do(9.0, 7.0) == pytest.approx(21.0)


def test_same_seed_gives_the_same_stream_and_result():
    a, b = (make_workload("synthetic", "C1", 7, 0.7, n=800) for _ in range(2))
    for name in ("arrival", "estimate", "work", "deadline", "size"):
        np.testing.assert_array_equal(getattr(a, name), getattr(b, name))
    fa, fb = (Simulation(w, P.FormulaRisk()).run().finish for w in (a, b))
    np.testing.assert_array_equal(fa, fb)


@pytest.mark.parametrize("condition", CONDITIONS[1:])
def test_conditions_leave_the_first_half_unchanged(condition):
    base = make_workload("synthetic", "C0", 5, 0.7, n=1000)
    changed = make_workload("synthetic", condition, 5, 0.7, n=1000)
    for name in ("work", "deadline", "arrival"):
        if condition != "C1":  # C1 draws a different number of random values
            np.testing.assert_array_equal(getattr(base, name)[:500], getattr(changed, name)[:500])


def test_cloud_share_cap_is_respected():
    class Cloudy(P.Policy):
        def choose(self, sim, k):
            return sim.cloud if sim.cloud_allowed() else 0

    w = make_workload("synthetic", "C0", 2, 0.5, n=3000)
    sim = Simulation(w, Cloudy(), SystemConfig(cloud_share_cap=0.1)).run()
    assert (sim.target == sim.cloud).mean() <= 0.1 + 10 / 3000


def test_formula_risk_against_simulation():
    rng = np.random.default_rng(0)
    mean, var, room = 0.5, 0.04, 0.7
    s2 = np.log1p(var / mean ** 2)
    x = rng.lognormal(np.log(mean) - s2 / 2, np.sqrt(s2), 400_000)
    p = formula_risk(np.array([mean]), np.array([var]), np.array([room]))[0]
    assert p == pytest.approx((x > room).mean(), abs=0.003)
    assert formula_risk(np.array([mean]), np.array([var]), np.array([-1.0]))[0] == 1.0


def test_check_switches_away_from_a_bad_model_and_back():
    policy = P.SelfChecking(toy_model, CheckConfig(window=50, margin=0.02))
    w = make_workload("synthetic", "C0", 1, 0.5, n=10)
    policy.start(Simulation(w, policy))
    for _ in range(19):
        policy.outcome(0, 0.9, 0.1, 0.0)
    assert not policy.use_formula[0]  # too few outcomes
    policy.outcome(0, 0.9, 0.1, 0.0)
    assert policy.use_formula[0] and not policy.use_formula[1:].any()
    for _ in range(50):
        policy.outcome(0, 0.1, 0.9, 0.0)
    assert not policy.use_formula[0]


def test_recalibration_corrects_a_biased_model():
    policy = P.Recalibrating(toy_model, window=200)
    w = make_workload("synthetic", "C0", 1, 0.5, n=10)
    policy.start(Simulation(w, policy))
    rng = np.random.default_rng(0)
    for _ in range(200):
        policy.outcome(0, 0.9, 0.5, float(rng.random() < 0.2))
    corrected = policy.risk(None, np.full(6, 0.9), None)
    assert corrected[0] == pytest.approx(0.2, abs=0.1)
    assert corrected[1] == pytest.approx(0.9, abs=0.01)


def test_flat_forest_equals_scikit_learn():
    from sklearn.ensemble import RandomForestClassifier
    from fogsim.risk import LearnedRisk
    rng = np.random.default_rng(0)
    x = rng.normal(size=(3000, 12)).astype(np.float32)
    y = (x[:, 0] + x[:, 1] * x[:, 2] > 0).astype(int)
    forest = RandomForestClassifier(20, min_samples_leaf=5, random_state=0).fit(x, y)
    np.testing.assert_allclose(LearnedRisk(forest).raw(x), forest.predict_proba(x)[:, 1], atol=1e-12)


def test_shared_evidence_reaches_a_node_without_recent_outcomes():
    policy = P.SelfChecking(toy_model, CheckConfig(shared_evidence=True, shared_recent=True))
    w = make_workload("synthetic", "C0", 1, 0.5, n=10)
    policy.start(Simulation(w, policy))
    for _ in range(20):
        policy.outcome(0, 0.9, 0.1, 0.0)
    assert policy.use_formula[:-1].all() and not policy.use_formula[-1]  # the cloud stands alone
