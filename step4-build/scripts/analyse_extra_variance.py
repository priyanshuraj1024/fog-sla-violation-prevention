"""Results of E16 (docs/Extra_Variance_Rule_v1.md), next to those of the old forest.

Usage: python scripts/analyse_extra_variance.py   (writes results/extra_variance_leads_v1.csv)"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.experiment import ROOT  # noqa: E402
from fogsim.plan import load_thresholds  # noqa: E402
from fogsim.statistics import compare, holm, label  # noqa: E402
from fogsim.trace import TEST_SEEDS  # noqa: E402

R = ROOT / "results"
PAIRS = {"learnedvarplain": ("formulaplain", "formulacalplain", "learnedplain"),
         "learnedvar": ("formula", "formulacal", "learned")}


def main():
    new = pd.read_csv(R / "extra_variance_final_v1.csv", dtype={"cap": str})
    old = pd.read_csv(R / "experiments_final_v1.csv", dtype={"cap": str})
    old = old[(old.workload == "tracelog") & (old.cap == "0.2") & (old.load == 0.7) & (old.fog_nodes == 5)
              & (old.cloud_delay == 0.06) & (old.jitter == 0) & (old.training == "nominal")]
    own = load_thresholds()["own"]

    def misses(method, condition, rule, shared):
        d = new if method in PAIRS else old
        d = d[(d.method == method) & (d.condition == condition) & (d.rule == rule)]
        if shared:
            d = d[d.theta == 0.5]
        elif method in PAIRS:
            d = d[d.theta != 0.5]
        else:
            d = d[d.theta == own[f"tracelog|{rule}|{method}"]]
        if rule == "B":
            d = d[d.seed.isin(TEST_SEEDS) & (d.draw == 0)]
        d = d.drop_duplicates(["seed", "draw"])
        per = d.groupby("seed").draw.count()
        assert len(per) == (30 if rule == "B" else 78) and (per == (1 if rule == "B" else 5)).all(), (method, condition, rule)
        return 100 * d.groupby("seed")["miss_all" if condition == "C0" else "miss_after"].mean()

    rows = []
    for rule, shared in (("A", False), ("A", True), ("B", False)):
        for forest, others in PAIRS.items():
            for other in others:
                for c in ["C0"] if shared else [f"C{i}" for i in range(9)]:
                    a, b = misses(other, c, rule, shared), misses(forest, c, rule, shared)
                    rows.append(dict(rule=rule, threshold="0.5" if shared else "own", forest=forest, other=other,
                                     condition=c, miss_forest=b.mean(), miss_other=a.mean(), **compare(a - b)))
    d = pd.DataFrame(rows)
    d["p"] = d.p_wilcoxon
    for (rule, t), g in d.groupby(["rule", "threshold"]):
        if rule == "B":
            d.loc[g.index, "p"] = holm(g.p_wilcoxon)
        elif t == "own":
            for _, h in g[g.condition != "C0"].groupby("other"):
                d.loc[h.index, "p"] = holm(h.p_wilcoxon)
    d["label"] = [label(r, r["p"]) for r in d.to_dict("records")]
    d.round(5).to_csv(R / "extra_variance_leads_v1.csv", index=False)
    pd.set_option("display.width", 220)
    print(d[["rule", "threshold", "forest", "other", "condition", "miss_other", "miss_forest", "lead", "ci_low", "ci_high",
             "p", "seeds_ahead", "seeds_behind", "label"]].round(3).to_string())


if __name__ == "__main__":
    main()
