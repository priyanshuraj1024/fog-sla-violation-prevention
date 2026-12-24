"""Tables of the main experiments: miss rates, paired leads, tests and labels.

Usage: python scripts/analyse_experiments.py rehearsal|final
Writes results/<mode>_levels_v1.csv, <mode>_leads_v1.csv and <mode>_hypotheses_v1.csv."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.experiment import ROOT, RunSpec, load_trace  # noqa: E402
from fogsim.plan import CHANGES, REHEARSAL_SEEDS, experiments, load_thresholds  # noqa: E402
from fogsim.statistics import compare, holm, label  # noqa: E402

SETTING = ["workload", "condition", "cap", "load", "fog_nodes", "cloud_delay", "jitter"]
MEASURES = ["miss_all", "miss_after", "mean_response", "p95_response", "p99_response", "tardiness",
            "lost_share", "cloud_share", "fog_utilisation", "energy_j_per_task", "cost_per_task",
            "decision_ms_median", "decision_ms_p95"]


def forest_for(method):
    """A formula is compared with the forest that receives the same duration values."""
    return "learnedplain" if method.endswith("plain") else "learned"


def primary(condition):
    """Second half after a change in mid-run, otherwise the whole run after warm-up."""
    return "miss_after" if condition in CHANGES or condition.startswith("F") else "miss_all"


def read(mode):
    d = pd.read_csv(ROOT / "results" / f"experiments_{mode}_v1.csv", dtype={"cap": str},
                    keep_default_na=False, na_values=[""])
    d["key"] = [RunSpec.key_of_row({k: str(v) for k, v in r.items()})
                for r in d[[*RunSpec.__dataclass_fields__]].to_dict("records")]
    return d.set_index("key")


def name(row):
    parts = [row.method]
    if row.training != "nominal":
        parts.append(row.training)
    return " ".join(parts)


def tables(d, plan):
    """Mean results per setting, and paired leads of the learned risk over other methods."""
    levels, leads = [], []
    for experiment, variants in plan.items():
        found = []
        for variant, specs in variants:
            q = d.loc[[s.key for s in dict.fromkeys(specs)]].copy()
            q["name"] = [name(r) for r in q.itertuples()]
            for setting, g in q.groupby(SETTING, sort=False):
                info = dict(experiment=experiment, variant=variant) | dict(zip(SETTING, setting))
                measure = primary(info["condition"])
                # draws of the same block are averaged first; the block is the unit of analysis
                block = g.groupby(["name", "seed"], sort=False)[MEASURES].mean()
                misses = 100 * block[measure].unstack("name")
                for method, h in block.groupby(level="name", sort=False):
                    levels.append(info | dict(method=method, seeds=len(h), miss=100 * h[measure].mean())
                                  | h.mean().to_dict())
                for method in misses:
                    reference = forest_for(method)
                    if reference in misses and method not in ("learned", "learnedplain"):
                        found.append(info | dict(other=method, reference=reference)
                                     | compare(misses[method] - misses[reference]))
        if found:
            f = pd.DataFrame(found)
            f["p_holm"] = holm(f.p_wilcoxon)
            f["label"] = [label(r, r["p_holm"]) for r in f.to_dict("records")]
            leads.append(f)
    return pd.DataFrame(levels), pd.concat(leads, ignore_index=True)


def neighbours(seeds, size=6):
    """Group number of each seed's trace block, for the dependence check."""
    blocks = load_trace().block_numbers(seeds)
    return np.argsort(np.argsort(blocks)) // size


def hypotheses(d, plan, stronger):
    """H1-H3 on the stronger formula, the key secondary comparison with its calibrated
    version, and the same figures for the other pair and for a shared threshold of 0.5."""
    own, shared, reference = (specs for _, specs in plan["E12a"])
    changes = plan["E7a"][0][1]
    other = "formula" if stronger == "formulaplain" else "formulaplain"

    def misses(specs, condition, measure):
        q = d.loc[[s.key for s in specs if s.condition == condition]]
        return 100 * q.groupby(["seed", "method"])[measure].mean().unstack()

    calm, calm_shared = (misses(s, "C0", "miss_all") for s in (own, shared))
    changed = {c: misses(changes, c, "miss_after") for c in CHANGES}
    perfect = misses(reference, "C0", "miss_all")["perfect"]
    groups = neighbours(calm.index)
    fair = (perfect.loc[calm.index] <= 50).to_numpy()  # blocks that are not hopelessly overloaded
    rows = []

    def lead(table, formula):
        return table[formula] - table[forest_for(formula)]

    def add(family, part, x):
        x = x.to_numpy()
        grouped, easier = compare(x, groups), compare(x[fair])
        rows.append(dict(family=family, part=part) | compare(x) | dict(
            grouped_ci_low=grouped["ci_low"], grouped_ci_high=grouped["ci_high"],
            blocks_not_overloaded=easier["n"], lead_not_overloaded=easier["lead"],
            ci_low_not_overloaded=easier["ci_low"], ci_high_not_overloaded=easier["ci_high"]))

    def calibrated(formula):
        return formula.replace("formula", "formulacal")

    add("H1", "C0", lead(calm, stronger))
    add("H2", "C0", lead(calm_shared, "formulaplain") - lead(calm, "formulaplain"))
    for c in CHANGES:
        add("H3", c, lead(changed[c], stronger))
    for c, table in {"C0": calm, **changed}.items():
        add("secondary: calibrated stronger formula", c, lead(table, calibrated(stronger)))
    for c, table in {"C0": calm, **changed}.items():
        add("shown beside: other formula", c, lead(table, other))
        add("shown beside: other formula, calibrated", c, lead(table, calibrated(other)))
    add("version 3: H1 at 0.5", "C0", lead(calm_shared, "formulaplain"))
    add("version 3: H2 at 0.5", "C0", lead(calm_shared, "formulaplain") - lead(calm_shared, "formula"))
    out = pd.DataFrame(rows)
    out["p"] = out.groupby("family").p_wilcoxon.transform(holm)  # families of one stay as they are
    out["label"] = [label(r, r["p"]) for r in out.to_dict("records")]
    out["supported"] = np.where(out.family.isin(["H1", "H2", "H3"]), (out.p < 0.05) & (out.lead > 0) & (out.ci_low > 0), None)
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "rehearsal"
    thresholds = load_thresholds()
    plan = (experiments(thresholds) if mode == "final"
            else experiments(thresholds, seeds=REHEARSAL_SEEDS, extra=(), draws=(0, 1)))
    d = read(mode)
    levels, leads = tables(d, plan)
    tests = hypotheses(d, plan, thresholds["stronger_formula"])
    for table, frame in (("levels", levels), ("leads", leads), ("hypotheses", tests)):
        frame.round(5).to_csv(ROOT / "results" / f"{mode}_{table}_v1.csv", index=False)
    pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 600)
    if mode == "rehearsal":
        print("REHEARSAL on two tuning seeds: checks the code, says nothing about the result\n")
    print(tests[["family", "part", "n", "lead", "ci_low", "ci_high", "sd", "p", "label", "supported"]]
          .round(3).to_string(index=False))
    print("\n", leads.groupby(["experiment", "label"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
