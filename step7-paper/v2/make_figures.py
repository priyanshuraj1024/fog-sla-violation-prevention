"""Figures and data tables of the paper, drawn from the frozen result files of step 4.

Usage: python make_figures.py   (writes figures/*.pdf and tables/*.tex)"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "step4-build" / "results"
BLUE, ORANGE, GREEN, VIOLET = "#1f6fd0", "#e06010", "#00875a", "#6a4ce2"
STYLE = {"formulaplain": (BLUE, "o", "Plain"), "formulacalplain": (ORANGE, "s", "Plain, calibrated"),
         "formula": (GREEN, "^", "Log-normal fit"), "formulacal": (VIOLET, "D", "Log-normal fit, calibrated")}
CHANGES = {"C0": "C0 no change", "C1": "C1 task mix", "C2": "C2 hidden slowdown",
           "C3": "C3 announced speeds", "C4": "C4 cloud delay", "C5": "C5 small tasks",
           "C6": "C6 tight deadlines", "C7": "C7 longer durations", "C8": "C8 more noise"}
LEAD = "Lead of learned risk (points)"
plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 8,
                     "pdf.fonttype": 42, "axes.linewidth": 0.6, "axes.edgecolor": "#555",
                     "legend.handletextpad": 0.3, "legend.columnspacing": 1.0})


def read(name):
    return pd.read_csv(RESULTS / f"final_{name}_v1.csv", dtype={"cap": str},
                       keep_default_na=False, na_values=[""])


def tidy(ax, grid):
    ax.grid(axis=grid, color="#e4e4e4", lw=0.5)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=0)


def point(ax, x, lead, low, high, method, vertical=True, label=None):
    colour, marker, _ = STYLE[method]
    (ax.vlines if vertical else ax.hlines)(x, low, high, color=colour, lw=1.2)
    xy = (x, lead) if vertical else (lead, x)
    ax.plot(*xy, marker, color=colour, ms=4.6, mec="white", mew=0.5, label=label)


def by_change(h):
    panels = {"(a) Plain duration values (H1 and H3 use the plain formula)": [
                  (["H1", "H3"], "formulaplain"),
                  (["secondary: calibrated stronger formula"], "formulacalplain")],
              "(b) Log-normal duration values": [
                  (["shown beside: other formula"], "formula"),
                  (["shown beside: other formula, calibrated"], "formulacal")]}
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.7), sharex=True, sharey=True)
    for ax, (title, series) in zip(axes, panels.items()):
        for j, (family, method) in enumerate(series):
            q = h[h.family.isin(family)].set_index("part").loc[list(CHANGES)]
            y = np.arange(len(q)) + (j - 0.5) * 0.32
            point(ax, y, q.lead, q.ci_low, q.ci_high, method, False, "Against: " + STYLE[method][2].lower())
        ax.axvline(0, color="#555", lw=0.8)
        ax.set_title(title, fontsize=8, loc="left")
        ax.set_xlabel(LEAD + "; higher favours learning")
        ax.set_xlim(-2.5, 2.4)
        tidy(ax, "x")
    axes[0].set_yticks(range(len(CHANGES)), CHANGES.values())
    axes[0].invert_yaxis()
    handles = [h for ax in axes for h in ax.get_legend_handles_labels()[0]]
    fig.legend(handles, [h.get_label() for h in handles], loc="upper center", ncol=4, frameon=False, fontsize=7.5)
    fig.tight_layout(pad=0.3, w_pad=1.2, rect=(0, 0, 1, 0.92))
    fig.savefig(HERE / "figures/leads_by_change.pdf")


def by_threshold(leads):
    q = leads[leads.experiment.isin(["E9", "E12a"]) & leads.variant.str.startswith("shared")].copy()
    q["theta"] = q.variant.str.split().str[1].astype(float)
    own = leads[(leads.experiment == "E12a") & (leads.variant == "own thresholds")].set_index("other")
    thetas = sorted(q.theta.unique())
    fig, ax = plt.subplots(figsize=(3.45, 2.35))
    for j, m in enumerate(STYLE):
        g = q[q.other == m].sort_values("theta")
        shift = (j - 1.5) * 0.15
        point(ax, np.arange(len(thetas)) + shift, g.lead, g.ci_low, g.ci_high, m, label=STYLE[m][2])
        o = own.loc[m]
        point(ax, len(thetas) + 0.3 + shift, o.lead, o.ci_low, o.ci_high, m)
    ax.axhline(0, color="#555", lw=0.8)
    ax.axvline(len(thetas) - 0.35, color="#bbb", lw=0.7)
    ax.set_xticks([*range(len(thetas)), len(thetas) + 0.3], [f"{t:g}" for t in thetas] + ["own"])
    ax.set_xlabel(r"Risk threshold $\theta$ used by both sides")
    ax.set_ylabel(LEAD + "\nhigher favours learning")
    tidy(ax, "y")
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, fontsize=7.2)
    fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.87))
    fig.savefig(HERE / "figures/lead_by_threshold.pdf")


def load_and_cap(leads):
    fig, axes = plt.subplots(1, 2, figsize=(3.45, 2.0), sharey=True, width_ratios=(5, 4))
    for ax, e, column, title in ((axes[0], "E3", "load", "(a) Load (% of fog capacity)"),
                                 (axes[1], "E13", "cap", "(b) Cloud limit (% of tasks)")):
        q = leads[(leads.experiment == e)]
        values = sorted(q[column].unique(), key=lambda v: np.inf if v == "none" else float(v))
        for j, m in enumerate(("formulaplain", "formula")):
            g = q[q.other == m].set_index(column).loc[values]
            point(ax, np.arange(len(values)) + (j - 0.5) * 0.24, g.lead, g.ci_low, g.ci_high, m,
                  label=STYLE[m][2])
        ax.axhline(0, color="#555", lw=0.8)
        ax.set_xticks(range(len(values)), ["none" if v == "none" else f"{100 * float(v):.0f}" for v in values])
        ax.set_xlabel(title)
        tidy(ax, "y")
    axes[0].set_ylabel(LEAD + "\nhigher favours learning")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, fontsize=7.2)
    fig.tight_layout(pad=0.3, w_pad=1.0, rect=(0, 0, 1, 0.92))
    fig.savefig(HERE / "figures/load_and_cap.pdf")


def signed(v):
    return f"{v:.2f}" if round(v, 2) >= 0 else f"$-${abs(v):.2f}"


def table_tests(h):
    q = h[h.family.isin(["H1", "H2", "H3"])]
    rows = []
    for r in q.itertuples():
        name = {"H1": "C0 no change", "H2": "C0, lead lost by tuning"}.get(r.family, CHANGES[r.part])
        p = "$<$0.001" if r.p < 0.001 else f"{r.p:.3f}"
        rows.append(f"{r.family} & {name} & {signed(r.lead)} [{signed(r.ci_low)}, {signed(r.ci_high)}] & {p} & "
                    f"{signed(r.cohen_d)} & {r.seeds_ahead}/{r.seeds_behind} & {'Yes' if str(r.supported) == 'True' else 'No'} \\\\")
        if r.family != "H3":
            rows.append("\\midrule")
    (HERE / "tables/tests.tex").write_text("\n".join(rows) + "\n")


def table_threshold(levels):
    q = levels[levels.experiment == "E12a"].set_index(["variant", "method"])
    names = {"formulaplain": "Formula, plain", "formulacalplain": "Formula, plain, calibrated",
             "formula": "Formula, log-normal", "formulacal": "Formula, log-normal, calibrated",
             "learnedplain": "Learned, plain values", "learned": "Learned, log-normal values"}
    rows = []
    for m, name in names.items():
        a, b = q.loc[("shared 0.5", m)], q.loc[("own thresholds", m)]
        rows.append(f"{name} & {a.miss:.1f} & {100 * a.cloud_share:.1f} & {b.miss:.1f} & {100 * b.cloud_share:.1f} \\\\")
    (HERE / "tables/threshold.tex").write_text("\n".join(rows) + "\n")


def table_brier(estimates):
    q = estimates[estimates.workload == "tracelog"].groupby(["condition", "method"]).brier.mean().unstack()
    rows = [f"{name} & {q.loc[c, 'formulaplain']:.3f} & {q.loc[c, 'formulacalplain']:.3f} & "
            f"{q.loc[c, 'learnedplain']:.3f} \\\\" for c, name in CHANGES.items()]
    (HERE / "tables/brier.tex").write_text("\n".join(rows) + "\n")


def table_extra():
    d = pd.read_csv(RESULTS / "extra_variance_leads_v1.csv")
    d = d[(d.rule == "A") & (d.threshold == "own")].set_index(["other", "condition"])
    rows = []
    for c, name in CHANGES.items():
        cells = []
        for m in ("formulaplain", "formulacalplain", "formula", "formulacal"):
            r = d.loc[(m, c)]
            text = signed(r.lead)
            if r.p < 0.05 and r.ci_low > 0:
                text = (f"\\textbf{{{text}}}" if r.lead >= 0.5 else text) + "\\rlap{$^\\ast$}"
            cells.append(text)
        rows.append(f"{name} & {' & '.join(cells)} \\\\")
    (HERE / "tables/extra.tex").write_text("\n".join(rows) + "\n")


def table_schedulers(levels):
    def miss(e, variant, m):
        q = levels[(levels.experiment == e) & (levels.variant == variant) & (levels.method == m)
                   & (levels.load == 0.7) & (levels.condition == "C0")]
        return f"{q.miss.iloc[0]:.1f}" if len(q) else "--"
    rows = []
    names = {"formulaplain": "Formula, plain", "formulacalplain": "Formula, plain, calibrated",
             "formula": "Formula, log-normal", "formulacal": "Formula, log-normal, calibrated",
             "learnedplain": "Learned, plain values", "learned": "Learned, log-normal values"}
    for m, name in names.items():
        rows.append(f"{name} & {miss('E12b', 'own thresholds', m)} & {miss('E15', 'rule B', m)} & "
                    f"{miss('E2', 'own thresholds', m)} \\\\")
    rows.append("\\midrule")
    names = {"greedy": "Greedy earliest finish", "uctas": "UCTAS \\cite{vinitha2026}$^\\ast$",
             "twostage": "Two-stage \\cite{sonmez2021}$^\\ast$", "cloudonly": "Cloud only, no limit",
             "edf": "EDF, fog only", "safe": "Safe heuristic, after \\cite{elmobark2026}, fog only", "leastloaded": "Least-loaded, fog only",
             "fcfs": "FCFS, fog only", "psgm": "PSG-M \\cite{azizi2022}, fog only", "roundrobin": "Round Robin, fog only",
             "perfect": "Perfect knowledge (reference)"}
    for m, name in names.items():
        rows.append(f"{name} & \\multicolumn{{2}}{{c}}{{{miss('E12b', 'own thresholds', m)}}} & "
                    f"{miss('E2', 'own thresholds', m)} \\\\")
    (HERE / "tables/schedulers.tex").write_text("\n".join(rows) + "\n")


def main():
    for d in ("figures", "tables"):
        (HERE / d).mkdir(exist_ok=True)
    levels, leads, tests = (read(t) for t in ("levels", "leads", "hypotheses"))
    by_change(tests)
    by_threshold(leads)
    load_and_cap(leads)
    table_tests(tests)
    table_threshold(levels)
    table_schedulers(levels)
    table_brier(read("estimates"))
    table_extra()


if __name__ == "__main__":
    main()
