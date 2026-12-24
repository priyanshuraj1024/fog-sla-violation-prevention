"""Figures of the main experiments. Usage: python scripts/plot_experiments.py rehearsal|final"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
BLUE, ORANGE, GREEN, VIOLET, GREY = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#9a9a9a"
CHANGES = {"C0": "C0 no change", "C1": "C1 task mix", "C2": "C2 hidden slowdown",
           "C3": "C3 announced speeds", "C4": "C4 cloud delay", "C5": "C5 small tasks",
           "C6": "C6 tight deadlines", "C7": "C7 longer durations", "C8": "C8 more noise"}
NAMES = {"learned": "Learned, log-normal values", "learnedplain": "Learned, plain values",
         "formula": "Formula, log-normal fit", "formulaplain": "Formula, plain",
         "formulacal": "Formula, log-normal fit, calibrated", "formulacalplain": "Formula, plain, calibrated",
         "check": "Run-time check", "recal": "Learned, recalibrated", "average": "Average of both risks",
         "greedy": "Greedy finish time", "uctas": "UCTAS [18]*", "twostage": "Two-stage [20]*",
         "psgm": "PSG-M [P5]", "safe": "Safe heuristic, as in [13]", "leastloaded": "Least-loaded",
         "roundrobin": "Round Robin", "edf": "EDF", "fcfs": "FCFS", "cloudonly": "Cloud only, no limit",
         "perfect": "Perfect knowledge"}
LEAD = "Lead of the learned risk, percentage points\n(higher favours learning)"


def save(fig, mode, name, note, bottom=0.05, top=0.93):
    if mode == "rehearsal":
        note = "REHEARSAL, two practice seeds: not a result. " + note
    fig.text(0.01, 0.01, note, fontsize=6.5, color="#555", va="bottom")
    fig.tight_layout(rect=(0, bottom, 1, top))
    fig.savefig(RESULTS / f"{mode}_{name}_v1.png", dpi=220)
    plt.close(fig)


def tidy(ax, grid="x"):
    ax.grid(axis=grid, color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=0)


def leads_by_change(mode, h):
    """Two panels, one per set of duration values: raw and calibrated formula."""
    panels = {"Plain values (hypotheses H1, H3)": (["H1", "H3"], ["secondary: calibrated stronger formula"]),
              "Log-normal fit (shown beside)": (["shown beside: other formula"],
                                                ["shown beside: other formula, calibrated"])}
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.2), sharey=True, sharex=True)
    for ax, (title, groups) in zip(axes, panels.items()):
        for j, (families, colour, marker, text) in enumerate(zip(
                groups, (BLUE, ORANGE), "os", ("Against the formula", "Against the calibrated formula"))):
            q = h[h.family.isin(families)].set_index("part").loc[list(CHANGES)]
            y = np.arange(len(q)) + (j - 0.5) * 0.3
            ax.hlines(y, q.ci_low, q.ci_high, color=colour, lw=1.5)
            ax.plot(q.lead, y, marker, color=colour, ms=5, mec="white", mew=0.6, label=text)
        ax.axvline(0, color="#777", lw=0.8)
        ax.set_title(title, fontsize=8.5, loc="left")
        ax.set_xlabel(LEAD)
        tidy(ax)
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks(range(len(CHANGES)), CHANGES.values())
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False)
    save(fig, mode, "fig1_leads_by_change", f"Azure trace, {int(h.n.max())} blocks, own thresholds, at most 20% to "
         "the cloud. Bars: 95% bootstrap interval of the mean.")


def lead_by_threshold(mode, leads):
    q = leads[leads.experiment.isin(["E9", "E12a"]) & leads.variant.str.startswith("shared")].copy()
    q["theta"] = q.variant.str.split().str[1].astype(float)
    own = leads[(leads.experiment == "E12a") & (leads.variant == "own thresholds")].set_index("other")
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    thetas = sorted(q.theta.unique())
    for j, (m, colour, marker) in enumerate((("formulaplain", BLUE, "o"), ("formula", ORANGE, "s"),
                                             ("formulacalplain", GREEN, "^"), ("formulacal", VIOLET, "D"))):
        g = q[q.other == m].sort_values("theta")
        x = np.arange(len(thetas)) + (j - 1.5) * 0.12
        ax.vlines(x, g.ci_low, g.ci_high, color=colour, lw=1.3)
        ax.plot(x, g.lead, marker, color=colour, ms=5, mec="white", mew=0.6, label=NAMES[m])
        o = own.loc[m]
        ax.vlines(len(thetas) + 0.4 + (j - 1.5) * 0.12, o.ci_low, o.ci_high, color=colour, lw=1.3)
        ax.plot(len(thetas) + 0.4 + (j - 1.5) * 0.12, o.lead, marker, color=colour, ms=5, mec="white", mew=0.6)
    ax.axhline(0, color="#777", lw=0.8)
    ax.axvline(len(thetas) - 0.3, color="#ccc", lw=0.8)
    ax.set_xticks([*range(len(thetas)), len(thetas) + 0.4], [f"{t:g}" for t in thetas] + ["own,\ntuned"])
    ax.set_xlabel("Risk threshold shared by both sides")
    ax.set_ylabel(LEAD)
    tidy(ax, "y")
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, title="Learned risk against")
    save(fig, mode, "fig2_lead_by_threshold", "Azure trace, no change. Bars: 95% interval.\n"
         f"Seeds: {int(q[q.experiment == 'E9'].n.max())} for 0.02 to 0.3, {int(own.n.max())} for 0.5 and own thresholds.", top=0.83)


def main_comparison(mode, levels):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.8))
    for ax, experiment, title in zip(axes, ("E12b", "E2"), ("Azure trace", "Synthetic load")):
        q = levels[(levels.experiment == experiment) & (levels.load == 0.7)].sort_values("miss")
        colours = [BLUE if m.startswith("learned") else ORANGE if m.startswith("formula") else GREY for m in q.method]
        ax.barh([NAMES[m] for m in q.method], q.miss, color=colours, height=0.62)
        for y, v in enumerate(q.miss):
            ax.text(v, y, f" {v:.1f}", va="center", fontsize=7)
        ax.invert_yaxis()
        ax.set_title(title, fontsize=8.5, loc="left")
        ax.set_xlabel("Deadline misses, %\n(lower is better)")
        ax.margins(x=0.12)
        tidy(ax)
    fig.text(0.5, 0.965, "Blue: learned risk.  Orange: formula risk.  Grey: other methods.", ha="center", fontsize=8)
    n = int(levels[levels.experiment == "E12b"].seeds.min())
    save(fig, mode, "fig3_main_comparison", f"70% load, no change, {n} seeds, at most 20% to the cloud except for "
         "cloud only. * Our re-implementation.")


def second_rule(mode, leads):
    q = leads[(leads.experiment == "E15") & (leads.other == "formulaplain")]
    fig, ax = plt.subplots(figsize=(5.6, 3.9))
    for j, (rule, colour, marker, text) in enumerate((("rule A", BLUE, "o", "Rule A: lowest risk first"),
                                                      ("rule B", ORANGE, "s", "Rule B: earliest finish among safe targets"))):
        g = q[q.variant == rule].set_index("condition").loc[list(CHANGES)]
        y = np.arange(len(g)) + (j - 0.5) * 0.3
        ax.hlines(y, g.ci_low, g.ci_high, color=colour, lw=1.5)
        ax.plot(g.lead, y, marker, color=colour, ms=5, mec="white", mew=0.6, label=text)
    ax.axvline(0, color="#777", lw=0.8)
    ax.set_yticks(range(len(CHANGES)), CHANGES.values())
    ax.invert_yaxis()
    ax.set_xlabel(LEAD)
    tidy(ax)
    ax.spines["left"].set_visible(False)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False)
    save(fig, mode, "fig4_second_rule", f"Azure trace, {int(q.n.max())} seeds, plain values, own thresholds. "
         "Bars: 95% interval.")


def load_and_cloud(mode, leads):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=True)
    for ax, experiment, column, title in ((axes[0], "E3", "load", "Average load, % of fog capacity"),
                                          (axes[1], "E13", "cap", "Largest share sent to the cloud")):
        q = leads[(leads.experiment == experiment) & leads.other.isin(["formulaplain", "formula"])]
        values = sorted(q[column].unique(), key=lambda v: float("inf") if v == "none" else float(v))
        for j, (m, colour, marker) in enumerate((("formulaplain", BLUE, "o"), ("formula", ORANGE, "s"))):
            g = q[q.other == m].set_index(column).loc[values]
            x = np.arange(len(values)) + (j - 0.5) * 0.18
            ax.vlines(x, g.ci_low, g.ci_high, color=colour, lw=1.4)
            ax.plot(x, g.lead, marker, color=colour, ms=5, mec="white", mew=0.6, label=NAMES[m])
        ax.axhline(0, color="#777", lw=0.8)
        ax.set_xticks(range(len(values)), ["no limit" if v == "none" else f"{100 * float(v):.0f}%" for v in values])
        ax.set_xlabel(title)
        tidy(ax, "y")
    axes[0].set_ylabel(LEAD)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False,
               title="Learned risk against")
    save(fig, mode, "fig5_load_and_cloud", f"Azure trace, no change, {int(leads[leads.experiment == 'E3'].n.max())} seeds, "
         "own thresholds tuned at 70% load and 20%. Bars: 95% interval.", top=0.88)


def accuracy_and_outcome(mode, estimates, leads):
    """Exploratory: does a better estimate lead to better placement?"""
    b = estimates[estimates.workload == "tracelog"].groupby(["condition", "method"]).brier.mean().unstack()
    fig, ax = plt.subplots(figsize=(4.8, 3.6))
    q = leads[leads.experiment == "E7a"]
    calm = leads[(leads.experiment == "E12a") & (leads.variant == "own thresholds")]
    q = pd.concat([calm, q])
    for m, forest, colour, marker in (("formulaplain", "learnedplain", BLUE, "o"), ("formula", "learned", ORANGE, "s")):
        g = q[q.other == m].set_index("condition").lead
        gain = b[m] - b[forest]
        ax.plot(gain[g.index], g, marker, color=colour, ms=6, mec="white", mew=0.6, label=NAMES[m])
        for c in g.index:
            ax.annotate(c, (gain[c], g[c]), xytext=(4, 3), textcoords="offset points", fontsize=6.5, color="#555")
    ax.axhline(0, color="#777", lw=0.8)
    ax.axvline(0, color="#777", lw=0.8)
    ax.set_xlabel("Brier score of the formula minus that of the learned risk\n(higher: learned estimate is more accurate)")
    ax.set_ylabel(LEAD)
    tidy(ax, "both")
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False)
    save(fig, mode, "fig6_accuracy_and_outcome", "Azure trace. One point per condition. Exploratory.")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "rehearsal"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "text.color": "#1f1f1f",
                         "axes.labelcolor": "#1f1f1f", "xtick.color": "#333", "ytick.color": "#1f1f1f",
                         "legend.title_fontsize": 8})
    levels, leads, tests, estimates = (
        pd.read_csv(RESULTS / f"{mode}_{t}_v1.csv", dtype={"cap": str}, keep_default_na=False, na_values=[""])
        for t in ("levels", "leads", "hypotheses", "estimates"))
    leads_by_change(mode, tests)
    lead_by_threshold(mode, leads)
    main_comparison(mode, levels)
    second_rule(mode, leads)
    load_and_cloud(mode, leads)
    accuracy_and_outcome(mode, estimates, leads)


if __name__ == "__main__":
    main()
