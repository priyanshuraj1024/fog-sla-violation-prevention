"""Experiment list of the test plan (version 4, Table 8). `experiments()` returns, for each
experiment, a list of (variant, runs). Runs shared by several experiments are done once."""
import json

from .config import CONDITIONS
from .experiment import ROOT, RunSpec
from .trace import EXTRA_SEEDS, TEST_SEEDS

THRESHOLD_FILE = ROOT / "results" / "thresholds_v1.json"

FORMULAS = ("formulaplain", "formula", "formulacalplain", "formulacal")
FORESTS = ("learnedplain", "learned")
SIX = FORMULAS + FORESTS
THREE = ("formula", "formulacal", "learned")  # synthetic load: both sets of values are the same
REFERENCE = ("leastloaded", "greedy", "perfect")
SIMPLE = ("fcfs", "edf", "roundrobin", "leastloaded", "greedy", "cloudonly", "psgm", "safe")
PUBLISHED = ("twostage", "uctas")
SECONDARY = ("check", "recal", "average")
VARIANTS = ("learnedraw", "learnednofinish", "learnedboth")
CHANGES = CONDITIONS[1:]
DRAWS = range(5)
REHEARSAL_SEEDS = (500, 505)  # days 1-7


def threshold_name(kind, rule, method, training="nominal"):
    """Small forests of E14 use the threshold of the full forest."""
    if method.startswith("learned_n"):
        method = "learned"
    return "|".join((kind, rule, method if training == "nominal" else f"{method} {training}"))


def load_thresholds():
    return json.loads(THRESHOLD_FILE.read_text())


def experiments(thresholds, seeds=TEST_SEEDS, extra=EXTRA_SEEDS, draws=DRAWS):
    own = thresholds["own"]
    stronger = thresholds["stronger_formula"]
    trace, synthetic = "tracelog", "synthetic"
    every = tuple(seeds) + tuple(extra)

    def runs(kind, conditions, methods, seeds=seeds, draws=(0,), theta=None, rule="A",
             cap="0.2", training="nominal", **settings):
        out = []
        for method in methods:
            key = threshold_name(kind, rule, method, training)
            value = {"theta": own[key] if theta is None else theta} if key in own else {}
            out += [RunSpec(workload=kind, condition=c, cap=cap, training=training, seed=s,
                            method=method, rule=rule, draw=d, **value, **settings)
                    for c in conditions for s in seeds for d in draws]
        return out

    def sweep(name, values, *args, **kw):
        return [("own thresholds", [r for v in values for r in runs(*args, **{name: v}, **kw)])]

    def one(*specs, variant="own thresholds"):
        return [(variant, [r for s in specs for r in s])]

    c0, nine, six = ["C0"], SIX + REFERENCE, THREE + REFERENCE
    varied = [r for c in ("C0", "C4", "C7") for r in runs(trace, [c], ("learned",), training="varied")]
    return {
        "E12a": [("own thresholds", runs(trace, c0, SIX, every, draws)),
                 ("shared 0.5", runs(trace, c0, SIX, every, draws, theta=0.5)),
                 ("reference", runs(trace, c0, ("perfect",), every))],
        "E7a": one(runs(trace, CHANGES, SIX, every, draws)),
        "E2": sweep("load", (0.7, 0.9), synthetic, c0, THREE + SIMPLE + PUBLISHED + ("perfect",)),
        "E3": sweep("load", (0.5, 0.7, 0.85, 0.95, 1.1), trace, c0, nine + PUBLISHED),
        "E4": one(runs(synthetic, ["N0.1", "C0", "N1.0"], six)),
        "E5": one(runs(synthetic, ["C0", "B1", "B2"], six)),
        "E6": one(runs(trace, ["C0", "C2", "F1", "F2"], nine)),
        "E7b": one(runs(trace, CHANGES, ("learned",) + SECONDARY + ("greedy",) + PUBLISHED + ("perfect",))),
        "E7c": one(runs(trace, CHANGES, SIX, cap="none")),
        "E7d": one(runs(synthetic, CHANGES, THREE + ("perfect",))),
        "E8": (one(runs(trace, ("C0", "C4", "C7"), SIX + VARIANTS), varied)
               + one(runs(trace, ("C0", "C4", "C7"), (stronger, "learned" + "plain" * stronger.endswith("plain")),
                          cap="0"), variant="no cloud")),
        "E9": [(f"shared {t}", runs(trace, c0, SIX, theta=t)) for t in (0.02, 0.05, 0.1, 0.2, 0.3)],
        "E9b": one(runs(trace, CHANGES, ("formula", "learned"), theta=0.5), variant="shared 0.5"),
        "E10": (sweep("cloud_delay", (0.02, 0.05, 0.1, 0.2), trace, c0, nine)
                + [("own thresholds, jitter", [r for j in (0.0, 0.25, 0.5)
                                               for r in runs(trace, c0, nine, jitter=j)])]),
        "E11": sweep("fog_nodes", (5, 10, 20, 40), trace, c0, nine),
        "E12b": sweep("load", (0.7, 0.9), trace, c0, SIX + SIMPLE + PUBLISHED + ("perfect",) + SECONDARY),
        "E13": sweep("cap", ("0.05", "0.1", "0.2", "none"), trace, c0, nine),
        "E14": one(runs(trace, c0, ("learned_n100", "learned_n300", "learned_n1000",
                                    "learned_n10000", "learned", "formula", "formulacal"))),
        "E15": [("rule A", runs(trace, CONDITIONS, SIX)), ("rule B", runs(trace, CONDITIONS, SIX, rule="B")),
                ("reference", runs(trace, CONDITIONS, ("greedy", "uctas")))],
    }


def all_runs(plan):
    return [r for variants in plan.values() for _, specs in variants for r in specs]
