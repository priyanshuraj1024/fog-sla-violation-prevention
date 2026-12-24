import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.experiment import TRACE_FILE, load_trace  # noqa: E402
from fogsim.plan import (REHEARSAL_SEEDS, SIX, SMALL_FORESTS, THREE, VARIANTS,  # noqa: E402
                         all_runs, experiments)
from fogsim.policies import finish_rule  # noqa: E402
from fogsim.statistics import compare, holm, label  # noqa: E402
from fogsim.trace import EXTRA_SEEDS, TEST_SEEDS  # noqa: E402
from fogsim.workload import make_workload  # noqa: E402


def test_holm_matches_a_worked_example():
    np.testing.assert_allclose(holm([0.01, 0.04, 0.03, 0.005]), [0.03, 0.06, 0.06, 0.02])


def test_interval_covers_the_true_mean_about_95_percent_of_the_time():
    rng = np.random.default_rng(1)
    inside = 0
    for _ in range(200):
        r = compare(rng.normal(0.4, 1, 60))
        inside += r["ci_low"] <= 0.4 <= r["ci_high"]
    assert 0.89 <= inside / 200 <= 0.99


@pytest.mark.parametrize("mean,sd,expected", [
    (2.0, 0.5, "reference better"), (-2.0, 0.5, "other better"),
    (0.0, 0.5, "no relevant difference"), (0.3, 8.0, "unclear")])
def test_labels(mean, sd, expected):
    x = np.random.default_rng(2).normal(0, sd, 78)
    r = compare(x - x.mean() + mean)
    assert label(r, r["p_wilcoxon"]) == expected


def test_identical_methods_give_a_zero_lead():
    r = compare(np.zeros(30))
    assert r["lead"] == 0 and r["p_wilcoxon"] == 1
    assert label(r, 1.0) == "no relevant difference"


def fake_thresholds():
    methods = [*SIX, "check", "recal", "average", *VARIANTS, *SMALL_FORESTS, "learned varied"]
    own = {f"tracelog|{r}|{m}": 0.01 for r in "AB" for m in methods}
    own |= {f"synthetic|{r}|{m}": 0.05 for r in "AB" for m in THREE}
    return dict(own=own, stronger_formula="formulaplain")


def test_plan_matches_the_written_test_plan():
    plan = experiments(fake_thresholds())
    assert len(TEST_SEEDS) + len(EXTRA_SEEDS) == 78
    own, shared, _ = (set(runs) for _, runs in plan["E12a"])
    assert len(own) == len(shared) == 6 * 78 * 5 and not own & shared
    assert len(set(plan["E7a"][0][1])) == 48 * 78 * 5
    assert {s.theta for s in shared} == {0.5} and {s.theta for s in own} == {0.01}
    assert len({s.method for s in plan["E12b"][0][1]}) == 18 + 2
    synthetic = [s for s in all_runs(plan) if s.workload == "synthetic" and s.method in THREE]
    assert {s.theta for s in synthetic} == {0.05}


def test_no_run_touches_days_8_to_14_before_the_freeze():
    rehearsal = all_runs(experiments(fake_thresholds(), REHEARSAL_SEEDS, (), (0, 1)))
    assert {s.seed for s in rehearsal} == set(REHEARSAL_SEEDS)
    assert not set(REHEARSAL_SEEDS) & {*TEST_SEEDS, *EXTRA_SEEDS}


def test_finish_rule():
    risk, finish = np.array([0.5, 0.05, 0.01]), np.array([1.0, 2.0, 3.0])
    assert finish_rule(risk, finish, 0.1, [0, 1, 2]) == 1   # fastest of the two safe targets
    assert finish_rule(risk, finish, 0.0, [0, 1, 2]) == 2   # none below zero: lowest risk
    assert finish_rule(risk, finish, 1.0, [0, 1, 2]) == 0   # all safe: greedy


def test_draws_change_deadlines_but_not_the_tasks():
    a, b = (make_workload("synthetic", "C0", 3, 0.7, n=500, draw=d) for d in (0, 0))
    np.testing.assert_array_equal(a.deadline, b.deadline)
    if TRACE_FILE.exists():
        a, b = (make_workload("tracelog", "C0", 500, 0.7, trace=load_trace(), draw=d) for d in (0, 1))
        np.testing.assert_array_equal(a.work, b.work)
        np.testing.assert_array_equal(a.arrival, b.arrival)
        assert not np.array_equal(a.deadline, b.deadline)
