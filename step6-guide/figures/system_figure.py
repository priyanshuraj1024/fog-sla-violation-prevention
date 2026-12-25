"""Draw the system figure of the team guide."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
fig, ax = plt.subplots(figsize=(7.2, 3.7))


def box(x, y, w, h, text, colour, face="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", ec=colour, fc=face, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color="#1f1f1f")


def arrow(a, b, colour="#666666"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, color=colour, lw=1.2, shrinkA=0, shrinkB=0))


box(0, 1.55, 1.7, 1.0, "IoT devices\n5,000 tasks per run,\neach with a deadline", "#666666")
box(2.5, 1.35, 2.2, 1.4, "Scheduler\n1. earliest deadline first\n2. estimate miss risk\n    on every target\n3. choose a target", "#257de0", "#eef5fd")
arrow((1.75, 2.05), (2.45, 2.05))
for i, mips in enumerate((2000, 3000, 4000, 5000, 6000)):
    y = 3.35 - 0.62 * i
    box(6.0, y, 2.5, 0.44, f"Fog node {i + 1}: {mips:,} MIPS", "#00b894")
    arrow((4.75, 2.05), (5.95, y + 0.22))
box(6.0, -0.2, 2.5, 0.68, "Cloud: 10,000 MIPS\nup to 20% of tasks", "#f47230", "#fef3ec")
arrow((4.75, 2.05), (5.95, 0.14), "#f47230")
ax.text(2.55, 0.55, "Path to the cloud: shared\n50 Mbps link, 60 ms delay", fontsize=8.5, color="#1f1f1f")
ax.set_xlim(-0.1, 8.7), ax.set_ylim(-0.35, 3.95), ax.axis("off")
fig.tight_layout(pad=0.2)
fig.savefig(Path(__file__).with_name("system_v1.png"), dpi=220)
