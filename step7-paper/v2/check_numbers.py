"""Checks the numbers written in the text of main.tex against the frozen result files.

Usage: python check_numbers.py   (exit code 1 if a number is wrong or its sentence is missing)"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "step4-build" / "results"
TEXT = " ".join((HERE / "main.tex").read_text().split())


def read(name):
    return pd.read_csv(RESULTS / f"final_{name}_v1.csv", dtype={"cap": str}, keep_default_na=False, na_values=[""])


H, L, V, E, B = (read(n) for n in ("hypotheses", "leads", "levels", "estimates", "blocks"))
failures = 0


def say(sentence, ok=True):
    """The sentence must stand in the paper and its condition must hold."""
    global failures
    good = sentence in TEXT and bool(ok)
    failures += not good
    print("ok  " if good else "FAIL", sentence)


def f(v, d=2):
    return f"{v:.{d}f}" if round(v, d) >= 0 else f"$-${abs(v):.{d}f}"


def ci(r):
    return f"[{f(r.ci_low)}, {f(r.ci_high)}]"


def hyp(family, part):
    return H[(H.family == family) & (H.part == part)].iloc[0]


def lead(e, other, condition="C0", variant=None, **k):
    q = L[(L.experiment == e) & (L.other == other) & (L.condition == condition)]
    if variant:
        q = q[q.variant == variant]
    for key, v in k.items():
        q = q[q[key] == v]
    assert len(q) == 1, (e, other, condition, variant, k, len(q))
    return q.iloc[0]


def level(e, method, variant="own thresholds", **k):
    q = V[(V.experiment == e) & (V.method == method) & (V.variant == variant)]
    for key, v in k.items():
        q = q[q[key] == v]
    assert len(q) == 1, (e, method, len(q))
    return q.iloc[0]


runs = pd.read_csv(RESULTS / "experiments_final_v1.csv", usecols=["workload", "condition", "cap", "seed", "method", "load",
                   "fog_nodes", "cloud_delay", "jitter", "miss_all"], dtype={"cap": str})
say("38,868 simulated runs", len(runs) == 38868)
h1, h2 = hyp("H1", "C0"), hyp("H2", "C0")
half = lead("E12a", "formulaplain", variant="shared 0.5")
say(f"learning missed {f(half.lead)} percentage points fewer")
say(f"removed {f(h2.lead)} of the {f(half.lead)} points")
say(f"({f(h1.lead)} points, 95\\% interval {f(h1.ci_low)} to {f(h1.ci_high)})")
say(f"learning led the plain formula by {f(half.lead)} points {ci(half)}")
say(f"missed {f(h1.lead)} points fewer deadlines", not h1.supported)
say(f"$p={h1.p:.3f}$")
say(f"ahead in {h1.seeds_ahead} of {h1.n} blocks")
ln = hyp("shown beside: other formula", "C0")
say(f"the lead was {f(ln.lead)} points {ci(ln)}")
c = lead("E12a", "formulacalplain", variant="shared 0.5")
say(f"lead of learning {f(c.lead)} points {ci(c)}")
ln5 = lead("E12a", "formula", variant="shared 0.5")
say(f"small at 0.5 ({f(ln5.lead)} points) and did not change with tuning ({f(ln.lead)})")
SIX = ["formulaplain", "formula", "formulacalplain", "formulacal", "learnedplain", "learned"]
t = V[(V.experiment == "E12a") & V.method.isin(SIX)].pivot_table(index="method", columns="variant", values=["miss", "cloud_share"])
s5, own = 100 * t["cloud_share"]["shared 0.5"], 100 * t["cloud_share"]["own thresholds"]
say(f"only {s5.min():.0f}\\% to {s5.max():.0f}\\% to the cloud")
say(f"cloud share to {own.min():.0f}\\% to {own.max():.0f}\\%")
gain = t["miss"]["shared 0.5"] - t["miss"]["own thresholds"]
say(f"the plain formula gains most ({gain.max():.1f} points)", gain.idxmax() == "formulaplain" and gain.min() > 0)
say("With no change it had the lowest mean miss rate of the six risk estimates", t["miss"]["own thresholds"].idxmin() == "formulacalplain")

h3 = H[H.family == "H3"].set_index("part")
won = h3[h3.supported.astype(str) == "True"]
say("H3 is supported for a new task mix, a hidden slowdown, longer durations and more noise", list(won.index) == ["C1", "C2", "C7", "C8"])
say(f"leads of {f(won.lead.min())} to {f(won.lead.max())} points")
say(f"in four of eight cases, by {won.lead.min():.1f} to {won.lead.max():.1f} points")
say(f"the mean favours the formula ({f(h3.lead['C4'])} points)")
better = lambda fam: list(H[(H.family == fam) & (H.label == "reference better")].part)  # noqa: E731
say("The log-normal formula gives the same four clear leads", better("shown beside: other formula") == ["C1", "C2", "C7", "C8"])
say("Learning has no clear lead over the calibrated plain formula in any of the nine conditions", better("secondary: calibrated stronger formula") == [])
q = H[H.family == "shown beside: other formula, calibrated"].set_index("part").lead
say(f"task mix ({f(q['C1'])}), hidden slowdown ({f(q['C2'])}) and more noise ({f(q['C8'])})", better("shown beside: other formula, calibrated") == ["C1", "C2", "C8"])

b = E[E.workload == "tracelog"].groupby(["condition", "method"]).brier.mean().unstack()
good = b.index[b.learnedplain < b.formulaplain]
all3 = pd.concat([h3.lead, pd.Series({"C0": h1.lead})])[good]
say("more accurate than the plain formula in seven of nine conditions", len(good) == 7)
say(f"in these seven varied from {f(all3.min())} to {f(all3.max())} points")
say("less accurate after the cloud delay rose and when tasks became small", set(b.index) - set(good) == {"C4", "C5"})
say("slightly better than the forest in all nine conditions", ((b.lightgbm < b.learnedplain) & (b.lightgbm < b.learned)).all())

A = pd.Series({m: level("E15", m, "rule A", condition="C0").miss for m in SIX})
R = pd.Series({m: level("E15", m, "rule B", condition="C0").miss for m in SIX})
say(f"by {(A - R).min():.1f} to {(A - R).max():.1f} points, while", (A > R).all())
say(f"differ from each other by at most {max(A.max() - A.min(), R.max() - R.min()):.1f} points")
rb = L[(L.experiment == "E15") & (L.variant == "rule B")]
say("Learning had no clear lead under rule B in any condition", not (rb[rb.other.str.startswith("formula")].label == "reference better").any())
say("behind the plain formula in all nine", (rb[rb.other == "formulaplain"].lead < 0).all() and len(rb[rb.other == "formulaplain"]) == 9)
g, u = lead("E12b", "greedy", load=0.7), lead("E12b", "uctas", load=0.7)
m = {k: level("E12b", k, load=0.7).miss for k in ("greedy", "uctas", "learned")}
say(f"greedy earliest finish ({m['greedy']:.1f}\\%) and UCTAS ({m['uctas']:.1f}\\%) missed about 2 points fewer deadlines than learned risk under rule A ({m['learned']:.1f}\\%)")
say("($p>0.4$)", min(g.p_wilcoxon, u.p_wilcoxon) > 0.4 and max(g.ci_high, u.ci_high) < 0)
sy = {k: level("E2", k, load=0.7).miss for k in ("formula", "formulacal", "learned", "uctas", "greedy")}
r = [sy["formula"], sy["formulacal"], sy["learned"]]
say(f"the risk methods miss {min(r):.1f}\\% to {max(r):.1f}\\%, UCTAS {sy['uctas']:.1f}\\% and greedy {sy['greedy']:.1f}\\%")

formulas = SIX[:4]
say("No load level gave a clear difference on the trace", not L[(L.experiment == "E3") & L.other.isin(formulas)].label.str.contains("better").any())
x = lead("E13", "formulaplain", cap="0.05")
say(f"clearly better than the plain formula ({f(x.lead)} points)", x.label == "reference better" and lead("E13", "formula", cap="0.05").label == "no relevant difference")
x = lead("E13", "formulaplain", cap="none")
say(f"with no change ({f(-x.lead)} points)", x.label == "other better")
q = L[(L.experiment == "E7c") & (L.other == "formulaplain") & (L.label == "other better")]
say(f"in five of the eight changes, by {f(-q.lead.max())} to {f(-q.lead.min())} points", len(q) == 5)
x = lead("E2", "formula", load=0.9)
say(f"at 90\\% load ({f(-x.lead)} points)", x.label == "other better")
b1, b2 = lead("E5", "formula", "B1"), lead("E5", "formula", "B2")
say(f"moderate and heavy bursts ({f(-b1.lead)} and {f(-b2.lead)} points)", b1.label == b2.label == "other better")
q = L[(L.experiment == "E7d") & (L.other == "formula")]
say("in three of the eight changes", (q.label == "other better").sum() == 3)
q = q[q.label == "reference better"]
say(f"the rise in cloud delay ({f(q.lead.iloc[0])} points)", list(q.condition) == ["C4"])
q = L[L.experiment.isin(["E6", "E10", "E11"]) & L.other.isin(formulas)]
say("Node failures, cloud delays of 20 to 200~ms, delay jitter and systems of 10, 20 and 40 nodes gave no clear difference", not q.label.str.contains("better").any())
rho = [B["burstiness"].corr(B[c], method="spearman") for c in B.columns if c.startswith("lead")]
say(f"(rank correlation {f(max(rho))} to {f(min(rho))})", len(rho) == 4)

x = lead("E8", "learnednofinish")
say(f"\\emph{{improved}} the forest by {f(-x.lead)} points when nothing changed (corrected $p={x.p_holm:.3f}$)")
q = L[(L.experiment == "E8") & L.other.isin(["learnedraw", "learnedboth", "learned varied"])]
say("made no clear difference", len(q) == 9 and (q.p_holm > 0.05).all())
q = L[(L.experiment == "E14") & L.other.str.startswith("learned_n")]
say("were not significantly worse than the full one", len(q) == 4 and (q.p_holm > 0.05).all())
q = L[L.experiment.isin(["E7b", "E12b"]) & (L.other == "check") & ~((L.experiment == "E12b") & (L.load == 0.9))]
say(f"by between {f(q.lead.max())} points more and {f(-q.lead.min())} points fewer", len(q) == 9 and (q.p_holm > 0.05).all())
q = {k: level("E12a", k) for k in SIX}
say(f"({q['formulacalplain'].mean_response:.1f}~s, against {q['learnedplain'].mean_response:.1f}~s for the forest and {q['formulaplain'].mean_response:.1f}~s for the plain formula)",
    min(q, key=lambda k: q[k].mean_response) == "formulacalplain")
ratio = q["formulaplain"].energy_j_per_task / q["learnedplain"].energy_j_per_task
say("energy per task differed by about 1\\%", 1.005 < ratio < 1.015)
say("about 0.15~ms with the forest and 0.05~ms with the formula", round(level("E12b", "learnedplain", load=0.7).decision_ms_median, 2) == 0.15
    and round(q["formulaplain"].decision_ms_median, 2) == 0.05)

tune = pd.read_csv(RESULTS / "tune_thresholds_v1.csv", dtype={"cap": str})
tune = tune[(tune.workload == "tracelog") & (tune.rule == "A")].groupby(["method", "theta"]).miss_all.mean().unstack() * 100
say(f"({tune.loc['formulaplain'].min():.2f}\\% against {tune.loc['formula'].min():.2f}\\%)")
say(f"missed {tune.loc['formulaplain'].min():.1f}\\% in tuning and {q['formulaplain'].miss:.1f}\\% in testing")
p = runs[(runs.workload == "tracelog") & (runs.condition == "C0") & (runs.cap == "0.2") & (runs.method == "perfect") & (runs.load == 0.7)
         & (runs.fog_nodes == 5) & (runs.cloud_delay == 0.06) & (runs.jitter == 0)]
p = p.drop_duplicates("seed")
say("In 19 of the 78 blocks even perfect knowledge missed more than half", len(p) == 78 and (p.miss_all > 0.5).sum() == 19)
say("the four supported leads in H3 are larger and H1 remains unsupported",
    (won.lead_not_overloaded > won.lead).all() and h1.ci_low_not_overloaded < 0)
# the exploratory forest with the variance of the waiting work
X = pd.read_csv(RESULTS / "extra_variance_leads_v1.csv")
say("repeated the tests (8340 runs)", sum(1 for _ in open(RESULTS / "extra_variance_final_v1.csv")) == 8341)
a, half = X[(X.rule == "A") & (X.threshold == "own")], X[X.threshold == "0.5"].set_index("other")
x = a[(a.other == "formulaplain") & (a.condition == "C0")].iloc[0]
say(f"rose to {f(x.lead)} points {ci(x)} ($p={x.p:.3f}$)")
say(f"led the plain formula by {f(x.lead)} points with no change")
q = a[(a.other == "formulaplain") & (a.condition != "C0") & (a.p < 0.05) & (a.ci_low > 0)]
say("met in five of eight cases instead of four", list(q.condition) == ["C1", "C2", "C3", "C6", "C7"])
clear = lambda other: list(a[(a.other == other) & (a.label == "reference better")].condition)  # noqa: E731
say("the new forest had no clear lead over the calibrated plain formula in any condition", clear("formulacalplain") == [])
say("it had five clear leads, two more than before", len(clear("formulacal")) == 5)
y = a[(a.other == "learned") & (a.condition == "C3")].iloc[0]
say(f"only for announced speeds ({f(y.lead)} points)", clear("learned") == ["C3"] and clear("learnedplain") == [])
say(f"again far larger ({f(half.lead['formulaplain'])} points)")
q = X[(X.rule == "B") & X.other.str.startswith("formula")]
z = q[q.label == "reference better"]
say(f"one of 36 comparisons with a formula showed a clear lead (tight deadlines, plain formula, {f(z.lead.iloc[0])} points)",
    len(q) == 36 and list(z.condition) == ["C6"] and list(z.other) == ["formulaplain"])
print(f"\n{failures} problem(s)")
sys.exit(failures > 0)
