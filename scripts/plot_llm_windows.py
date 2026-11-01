"""Plot LLM and classical solver times against total POIs and against window slack W.

Reads docs/timing/llm/clustered.csv only, so it runs without the raw results folder.

    python3 scripts/plot_llm_windows.py
"""

import csv
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs/timing/llm/clustered.csv"
OUT = ROOT / "docs/timing/llm"

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
GRID = "#e4e3df"
# Categorical slots 1 to 3 of the default palette, validated for the light surface.
SERIES = [("LLM, kept stack", "s7_wall_s", "#2a78d6", "o"),
          ("CSP solver, median of 3", "csp_median_s", "#eb6834", "s"),
          ("CP-SAT, 8 workers", "cpsat_s", "#1baf7a", "^")]


def ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    result = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            result[order[k]] = (i + j) / 2
        i = j + 1
    return result


def spearman(xs, ys):
    rx, ry = ranks(xs), ranks(ys)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den


def style(ax, xlabel):
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT_SECONDARY, labelsize=9)
    ax.set_xlabel(xlabel, color=TEXT_SECONDARY, fontsize=10)


def note(ax, text):
    ax.set_title(text, loc="left", fontsize=9, color=TEXT_SECONDARY, pad=8)


def dodged(rows, xs, step):
    """Spread the 4 classes of one size sideways so their marks do not overlap."""
    return [x + ("abcd".index(r["class"]) - 1.5) * step for r, x in zip(rows, xs)]


def time_figure(rows):
    pois = [int(r["pois"]) for r in rows]
    width = [int(r["width"]) for r in rows]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, facecolor=SURFACE)
    panels = [(axes[0], pois, "Total POIs (days x POIs per day)", 0.12),
              (axes[1], width, "Window slack W (minutes beyond the visit length)", 0.8)]
    for ax, xs, xlabel, step in panels:
        style(ax, xlabel)
        parts = []
        for k, (label, column, color, marker) in enumerate(SERIES):
            ys = [float(r[column]) for r in rows]
            placed = [x + (k - 1) * step * 5 for x in dodged(rows, xs, step)]
            valid = [r["s7_outcome"] == "valid" for r in rows] if column == "s7_wall_s" else [True] * len(rows)
            ax.scatter([x for x, v in zip(placed, valid) if v], [y for y, v in zip(ys, valid) if v],
                       s=42, marker=marker, color=color, edgecolors=SURFACE, linewidths=1.2, label=label, zorder=3)
            if not all(valid):
                ax.scatter([x for x, v in zip(placed, valid) if not v], [y for y, v in zip(ys, valid) if not v],
                           s=42, marker=marker, facecolors="none", edgecolors=color, linewidths=1.4, zorder=3,
                           label="LLM, invalid or no answer")
            parts.append(f"{label.split(',')[0]} {spearman(xs, ys):+.2f}")
        note(ax, "Spearman correlation with time: " + ", ".join(parts))
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Seconds to answer (log scale)", color=TEXT_SECONDARY, fontsize=10)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=9,
               labelcolor=TEXT, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Clustered cases: time against size and against window slack", color=TEXT, fontsize=12, x=0.07,
                 ha="left")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(OUT / "fig_time_vs_size_and_window.png", dpi=160, facecolor=SURFACE)
    plt.close(fig)


def token_figure(rows):
    pois = [int(r["pois"]) for r in rows]
    width = [int(r["width"]) for r in rows]
    runs = [[int(r[c]) / 1000 for c in ("base_output_tokens", "s4_first_call_output_tokens",
                                         "s7_first_call_output_tokens")] for r in rows]
    means = [statistics.mean(v) for v in runs]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True, facecolor=SURFACE)
    for ax, xs, xlabel, step in [(axes[0], pois, "Total POIs (days x POIs per day)", 0.25),
                                 (axes[1], width, "Window slack W (minutes beyond the visit length)", 1.2)]:
        style(ax, xlabel)
        spread = dodged(rows, xs, step)
        for x, v, m in zip(spread, runs, means):
            ax.plot([x, x], [min(v), max(v)], color="#86b6ef", linewidth=2, solid_capstyle="round", zorder=2)
        ax.scatter(spread, means, s=42, color="#2a78d6", edgecolors=SURFACE, linewidths=1.2, zorder=3)
        note(ax, f"Spearman correlation of the mean: {spearman(xs, means):+.2f}")
    axes[0].set_ylabel("First call output tokens, thousands", color=TEXT_SECONDARY, fontsize=10)
    fig.suptitle("LLM first call output tokens: dot = mean of 3 runs (Base, S4 stack, kept stack), bar = range",
                 color=TEXT, fontsize=12, x=0.07, ha="left")
    fig.tight_layout()
    fig.savefig(OUT / "fig_tokens_vs_size_and_window.png", dpi=160, facecolor=SURFACE)
    plt.close(fig)


def main():
    rows = list(csv.DictReader(open(DATA)))
    time_figure(rows)
    token_figure(rows)


if __name__ == "__main__":
    main()
