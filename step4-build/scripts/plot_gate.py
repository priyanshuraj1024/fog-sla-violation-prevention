"""Figure of the go or no-go test: gain over the learned risk, per condition.

Usage: python scripts/plot_gate.py"""
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
METHODS = [("check", "Self-checking (proposed)", "#257de0", "o"),
           ("recal", "Recalibrated while running (A7)", "#f47230", "s"),
           ("average", "Average of both risks (A8)", "#00b894", "^")]
NAMES = {"C0": "C0 no change", "C1": "C1 task mix", "C2": "C2 hidden slowdown",
         "C3": "C3 announced speeds", "C4": "C4 cloud delay", "C5": "C5 small tasks",
         "C6": "C6 tight deadlines", "C7": "C7 longer durations", "C8": "C8 more noise"}


def main():
    g = pd.read_csv(RESULTS / "gate_v1_gains.csv", keep_default_na=False)
    g = g[(g.measure == "miss_after") & (g.workload == "trace") & (g.training == "nominal")]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "text.color": "#1f1f1f",
                         "axes.labelcolor": "#1f1f1f", "xtick.color": "#555", "ytick.color": "#1f1f1f"})
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.3), sharey=True)
    for ax, cap, title in zip(axes, ("0.2", "none"),
                              ("At most 20% of tasks to the cloud (primary)", "No cloud limit")):
        for j, (method, label, colour, marker) in enumerate(METHODS):
            q = g[(g.cap == cap) & (g.method == method)].set_index("condition").loc[list(NAMES)]
            y = [i + (j - 1) * 0.24 for i in range(len(NAMES))]
            ax.hlines(y, q.ci_low, q.ci_high, color=colour, lw=1.4)
            ax.plot(q.gain, y, marker, color=colour, ms=5, mec="white", mew=0.6, label=label)
        ax.axvline(0, color="#777", lw=0.8)
        ax.axvline(0.5, color="#777", lw=0.8, ls=(0, (4, 3)))
        ax.set_title(title, fontsize=8.5, loc="left")
        ax.set_xlabel("Percentage points fewer misses than\nthe learned risk (higher is better)")
        ax.grid(axis="x", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(length=0)
    axes[0].set_yticks(range(len(NAMES)), NAMES.values())
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=3, frameon=False)
    fig.text(0.01, 0.01, "Azure trace, 10 tuning seeds, second half of each run. Bars: 95% bootstrap interval of the "
             "mean.\nDashed line: 0.5-point target. The two horizontal scales differ.", fontsize=6.5, color="#555")
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    fig.savefig(RESULTS / "gate_v1_figure.png", dpi=220)


if __name__ == "__main__":
    main()
