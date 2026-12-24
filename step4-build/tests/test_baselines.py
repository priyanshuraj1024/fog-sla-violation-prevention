import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim import baselines as B  # noqa: E402
from fogsim import policies as P  # noqa: E402
from fogsim.config import SystemConfig  # noqa: E402
from fogsim.experiment import RunSpec  # noqa: E402
from fogsim.simulator import Simulation  # noqa: E402
from fogsim.workload import make_workload  # noqa: E402
from tests.test_simulator import Recorder  # noqa: E402

SIMPLE = {"round robin": B.RoundRobin, "greedy": B.GreedyFinish, "safe": B.SafeHeuristic,
          "psgm": lambda: B.PSGM(1), "fcfs": lambda: B.CentralQueue(False),
          "edf": lambda: B.CentralQueue(True), "formula": P.FormulaRisk}


def run(policy, condition="C0", load=0.7, n=1500, cfg=SystemConfig(), **kw):
    w = make_workload("synthetic", condition, 3, load, cfg, n=n, **kw)
    return Simulation(w, policy, cfg).run()


@pytest.mark.parametrize("name", SIMPLE)
def test_every_task_is_placed_once_and_finishes(name):
    sim = run(SIMPLE[name]())
    assert (sim.target >= 0).all() and not np.isnan(sim.finish).any()


@pytest.mark.parametrize("condition", ["F1", "F2"])
@pytest.mark.parametrize("name", SIMPLE)
def test_failure_loses_only_tasks_on_the_failed_nodes(name, condition):
    sim = run(SIMPLE[name](), condition)
    lost = np.isnan(sim.finish)
    failed = {i for i, _, _ in sim.w.outages}
    assert len(failed) == int(condition[1])
    assert lost.any() and set(sim.target[lost]) <= failed
    assert lost.mean() < 0.1  # the scheduler stops using the node once it knows


@pytest.mark.parametrize("condition", ["F1", "F2"])
def test_predicted_losses_match_the_simulation(condition):
    w = make_workload("synthetic", condition, 4, 0.7, n=1500, jitter=0.5)
    sim = Simulation(w, Recorder(), use_cap=False).run()
    expected = np.array([sim.policy.expected[k] for k in range(len(w))])
    np.testing.assert_array_equal(np.isinf(expected), np.isnan(sim.finish))
    ok = np.isfinite(expected)
    np.testing.assert_allclose(sim.finish[ok], expected[ok], atol=1e-6)


def test_central_queue_never_queues_at_a_node():
    sim = run(B.CentralQueue(True), load=0.9)
    order = np.argsort(sim.finish)
    for i in range(sim.cloud):
        done = order[sim.target[order] == i]
        run_time = sim.w.work[done] / sim.nodes[i].true_speed.at(0)
        sent = sim.sent[done]
        assert (sent[1:] >= (sim.finish[done] - sim.nodes[i].delay)[:-1] - 1e-9).all()
        np.testing.assert_allclose(sim.finish[done], sent + run_time + sim.nodes[i].delay, atol=1e-6)


def test_central_edf_misses_fewer_deadlines_than_fcfs_under_load():
    fcfs, edf = (run(B.CentralQueue(d), load=0.9, n=4000) for d in (False, True))
    miss = [(s.finish > s.absolute_deadline).mean() for s in (fcfs, edf)]
    assert miss[1] < miss[0]


def test_round_robin_visits_nodes_in_turn():
    sim = run(B.RoundRobin())
    by_time = sim.target[np.lexsort((sim.absolute_deadline, sim.sent))]
    np.testing.assert_array_equal(by_time[:10], [0, 1, 2, 3, 4] * 2)


def test_psgm_prefers_low_energy_nodes_that_meet_the_deadline():
    sim = run(B.PSGM(1), load=0.1)
    # joules per unit of work = power / speed, lowest on the slowest node here
    cost = np.array(sim.cfg.fog_active_power) / np.array(sim.cfg.fog_speeds)
    share = np.bincount(sim.target, minlength=6)[:5]
    assert share[np.argmin(cost)] > share[np.argmax(cost)]


def test_bursts_keep_the_mean_rate_and_raise_the_variance():
    calm, moderate, heavy = (make_workload("synthetic", c, 5, 0.7, n=20_000).arrival
                             for c in ("C0", "B1", "B2"))

    def spread(a):
        counts = np.bincount((a / 5).astype(int))
        return counts.var() / counts.mean()

    assert moderate[-1] == pytest.approx(calm[-1], rel=0.1)
    assert heavy[-1] == pytest.approx(calm[-1], rel=0.1)
    assert spread(calm) < spread(moderate) < spread(heavy)


@pytest.mark.parametrize("cv", [0.1, 1.0])
def test_noise_level_changes_only_the_true_work(cv):
    base = make_workload("synthetic", "C0", 6, 0.7, n=20_000)
    noisy = make_workload("synthetic", f"N{cv}", 6, 0.7, n=20_000)
    np.testing.assert_array_equal(base.estimate, noisy.estimate)
    np.testing.assert_array_equal(base.arrival, noisy.arrival)
    ratio = noisy.work / noisy.estimate
    assert ratio.mean() == pytest.approx(1, abs=0.03)
    assert ratio.std() == pytest.approx(cv, rel=0.1)


@pytest.mark.parametrize("nodes", [10, 40])
def test_more_nodes_keep_the_load_per_node(nodes):
    cfg = SystemConfig().with_fog_nodes(nodes)
    sim = run(B.GreedyFinish(), n=5000, cfg=cfg)
    base = make_workload("synthetic", "C0", 3, 0.7, n=5000)
    assert len(sim.nodes) == nodes
    assert base.arrival[-1] / sim.w.arrival[-1] == pytest.approx(nodes / 5)


def test_saved_rows_of_the_gate_match_new_specs():
    spec = RunSpec("trace", "C0", "0.2", "nominal", 500, "learned", 0.7, theta=0.5)
    row = dict(workload="trace", condition="C0", cap="0.2", training="nominal", seed="500",
               method="learned", load="0.7")
    assert RunSpec.key_of_row(row) == spec.key


def test_conformal_offset_covers_new_data():
    rng = np.random.default_rng(0)
    offset = B.conformal_offset(rng.normal(size=2000))
    assert (rng.normal(size=50_000) <= offset).mean() == pytest.approx(0.95, abs=0.012)
