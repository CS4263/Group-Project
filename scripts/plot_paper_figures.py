"""Draw the appendix figures for docs/SUMMARY.md from the committed CSVs in docs/timing/llm/.

Run scripts/paper_tables.py first if the CSVs need rebuilding. The LLM against CSP figure
reads docs/timing/csp_v2.csv, built from the verify.py logs by scripts/csp_logs_to_csv.py.

    python3 scripts/plot_paper_figures.py
"""

import csv
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs/timing/llm"
OUT = ROOT / "docs/figures/paper"

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
BLUE, ORANGE, AQUA, RED = "#2a78d6", "#eb6834", "#1baf7a", "#e34948"
# Slots 1 to 3, validated all-pairs on the light surface; aqua is below 3:1, so every
# figure also encodes the set by marker shape and a legend.
SETS = [("clustered", BLUE, "o"), ("corner", ORANGE, "s"), ("uniform", AQUA, "^")]
WIDTH = 4.8  # inches, about the LNCS text width

plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 8, "axes.edgecolor": AXIS, "axes.labelcolor": TEXT_2,
    "xtick.color": TEXT_2, "ytick.color": TEXT_2, "axes.titlesize": 8.5, "axes.titleweight": "bold",
    "axes.titlecolor": TEXT, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "legend.frameon": False, "savefig.facecolor": SURFACE,
})


def read(name):
    with open(DATA / name) as fh:
        return list(csv.DictReader(fh))


def tidy(ax, grid_axis="y"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def box(ax, x, y, w, h, text, dashed=False, fill="#ffffff"):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                                linewidth=0.9, edgecolor=MUTED if dashed else TEXT_2, facecolor=fill,
                                linestyle="--" if dashed else "-"))
    ax.text(x, y, text, ha="center", va="center", fontsize=6, color=TEXT_2 if dashed else TEXT)


def arrow(ax, start, end, label=None, label_at=None):
    ax.annotate("", xy=end, xytext=start, arrowprops=dict(arrowstyle="-|>", color=TEXT_2, linewidth=0.8))
    if label:
        ax.text(*(label_at or ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)), label,
                fontsize=5.5, color=TEXT_2, ha="left", va="center")


def pipeline():
    """The final Solution B workflow and where the rejected safeguards sat."""
    fig, ax = plt.subplots(figsize=(WIDTH, 4.0))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10.6)
    ax.axis("off")
    x, w, h = 3.05, 5.8, 0.95
    sx, sw = 8.2, 3.4
    rows = [(9.9, "Instance as text: POIs, hours, durations,\ntravel matrix, rules (generator id removed)"),
            (8.5, "Generation: one call, prompt v6, JSON schema;\nthe LLM writes order, days and every time"),
            (6.9, "S1 gate: claims infeasible without\nproven = true and a proof_kind?"),
            (5.3, "S5 factored duration check: copy each\nduration, write end - start, mark match"),
            (3.7, "S6 temporal check: copy hours, compute\nend - duration, judge start and window"),
            (2.1, "Answer: plan, or an infeasibility claim")]
    for y, text in rows:
        box(ax, x, y, w, h, text)
    for (y1, _), (y2, _) in zip(rows, rows[1:]):
        label = "no flag" if y1 in (5.3, 3.7) else ("no" if y1 == 6.9 else None)
        arrow(ax, (x, y1 - h / 2), (x, y2 + h / 2), label, (x + 0.12, (y1 + y2) / 2))
    side = [(6.9, "S1 retry: one call with its\nown reason, asks for a plan"),
            (5.3, "S5 fix: one call with the\nLLM's own mismatch lines"),
            (3.7, "S6 fix: one full-plan\nrepair with its own flags")]
    for y, text in side:
        box(ax, sx, y, sw, h, text)
        arrow(ax, (x + w / 2, y), (sx - sw / 2, y), "yes" if y == 6.9 else "flag", (x + w / 2 + 0.03, y - 0.22))
        ax.annotate("", xy=(x + w / 2, y - 1.6 + h / 2 - 0.15), xytext=(sx, y - h / 2),
                    arrowprops=dict(arrowstyle="-|>", color=TEXT_2, linewidth=0.8,
                                    connectionstyle="angle,angleA=-90,angleB=180,rad=0"))
    box(ax, x, 0.6, w, 0.8, "Checker: scores saved answers offline only;\nnever called inside the workflow", dashed=True)
    ax.annotate("", xy=(x, 1.0), xytext=(x, 2.1 - h / 2), arrowprops=dict(arrowstyle="-|>", color=MUTED,
                                                                        linewidth=0.8, linestyle="--"))
    box(ax, sx, 1.3, sw, 1.4, "Rejected on v2 evidence:\nS2 whole-plan review\nS3 recheck and abstain\nS4 worked times", dashed=True)
    save(fig, "fig_pipeline")


def ledger():
    """Within-run effect of each safeguard, pooled over every v2 run that used it."""
    rows = read("safeguard_ledger.csv")
    names = [("S1", "S1 proof gate + retry"), ("S2", "S2 whole-plan review"), ("S3", "S3 recheck, abstain"),
             ("S5", "S5 factored duration"), ("S6", "S6 temporal check")]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.4))
    tidy(ax, "x")
    for i, (key, label) in enumerate(names):
        r = [x for x in rows if x["safeguard"] == key]
        n = lambda *results: sum(1 for x in r if x["result"] in results)  # noqa: E731
        good, removed = n("fixed", "retried into valid"), n("withheld")
        harm, lost = n("damaged"), n("withheld valid")
        y = len(names) - 1 - i
        ax.barh(y, good, color=BLUE, height=0.55)
        ax.barh(y, removed, left=good, color=SURFACE, edgecolor=BLUE, hatch="////", height=0.55, linewidth=0.8)
        ax.barh(y, -harm, color=RED, height=0.55)
        ax.barh(y, -lost, left=-harm, color=SURFACE, edgecolor=RED, hatch="\\\\\\\\", height=0.55, linewidth=0.8)
        missed = sum(1 for x in r if x["result"] == "missed" and x["in_scope_codes"])
        alarms = n("false alarm, harmless")
        ax.text(10.6, y, f"{len(r)} step{'s' * (len(r) != 1)}, {missed} missed in scope, "
                         f"{alarms} harmless false alarm{'s' * (alarms != 1)}",
                va="center", fontsize=6.5, color=TEXT_2)
    ax.axvline(0, color=AXIS, linewidth=0.8)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([label for _, label in reversed(names)])
    ax.set_xlim(-10.5, 10.5)
    ax.set_xticks(range(-10, 11, 2))
    ax.set_xticklabels([str(abs(t)) for t in range(-10, 11, 2)])
    ax.set_xlabel("plans harmed (left) or helped (right), same plan scored before and after")
    ax.legend(handles=[Patch(color=BLUE, label="invalid to valid"),
                       Patch(facecolor=SURFACE, edgecolor=BLUE, hatch="////", label="invalid to withheld"),
                       Patch(color=RED, label="valid to invalid"),
                       Patch(facecolor=SURFACE, edgecolor=RED, hatch="\\\\\\\\", label="valid to withheld")],
              loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2, fontsize=6.5)
    ax.set_title("Within-run effect of each safeguard, all v2 runs", loc="left")
    save(fig, "fig_safeguard_ledger")


def configs():
    """Valid answers against total model-call time for every clustered configuration."""
    rows = [r for r in read("runs_v2.csv") if r["set"] == "clustered"]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.8))
    tidy(ax, "both")
    for r in rows:
        final = r["run"] == "Final API"
        cli = r["run"].endswith("CLI")
        x, y = float(r["total_call_s"]) / 3600, int(r["valid"])
        ax.scatter(x, y, s=34, marker="s" if cli else "o", color=ORANGE if final else BLUE,
                   edgecolor=SURFACE, linewidth=1.5, zorder=3)
        extra = f", {r['abstained']} withheld" if int(r["abstained"]) else ""
        extra += f", {r['false_infeasible']} false claim" if int(r["false_infeasible"]) else ""
        dx, dy, ha = {"S4 stack CLI": (-6, 3, "right"), "S1 API": (0, -11, "center"),
                      "Final API": (6, 4, "left")}.get(r["run"], (5, 3, "left"))
        label = "Final stack API" if final else r["run"]
        ax.annotate(f"{label}{extra}", (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=6,
                    ha=ha, color=TEXT if final else TEXT_2)
    ax.set_xlabel("total model-call time on the 24 clustered cases (hours)")
    ax.set_ylabel("valid answers of 24")
    ax.set_ylim(17, 24.5)
    ax.legend(handles=[plt.Line2D([], [], marker="o", color=BLUE, linestyle="", label="API run"),
                       plt.Line2D([], [], marker="s", color=BLUE, linestyle="", label="CLI run"),
                       plt.Line2D([], [], marker="o", color=ORANGE, linestyle="", label="final stack")],
              loc="lower right", fontsize=6.5)
    ax.set_title("Correctness against cost, one run per configuration", loc="left")
    save(fig, "fig_configs")


def final_times():
    """Workflow time per case for the final stack, by graph type."""
    rows = read("final_stack_cases.csv")
    fig, ax = plt.subplots(figsize=(WIDTH, 2.2))
    tidy(ax, "x")
    for i, (name, color, marker) in enumerate(SETS):
        r = [x for x in rows if x["set"] == name]
        y = 2 - i
        for x in r:
            t = float(x["wall_s"])
            if x["plan_cut_off"] == "True":
                ax.scatter(t, y, marker="x", color=color, s=40, linewidth=1.4, zorder=3)
            elif x["outcome"] == "valid":
                ax.scatter(t, y, marker=marker, color=color, s=22, edgecolor=SURFACE, linewidth=1, zorder=3)
            else:
                ax.scatter(t, y, marker=marker, facecolor=SURFACE, edgecolor=color, s=26, linewidth=1.2, zorder=3)
        med = statistics.median(float(x["wall_s"]) for x in r)
        ax.plot([med, med], [y - 0.3, y + 0.3], color=TEXT, linewidth=1.2)
        ax.text(med, y + 0.36, f"median {med:.0f} s", ha="center", fontsize=6, color=TEXT_2)
    ax.axvline(800, color=MUTED, linestyle="--", linewidth=0.9)
    ax.text(805, 2.55, "800 s limit", fontsize=6, color=TEXT_2)
    ax.set_yticks([2, 1, 0])
    ax.set_yticklabels([s[0] for s in SETS])
    ax.set_ylim(-0.6, 2.75)
    ax.set_xlabel("workflow time per case (s), final stack")
    ax.legend(handles=[plt.Line2D([], [], marker="o", color=MUTED, linestyle="", label="valid"),
                       plt.Line2D([], [], marker="o", markerfacecolor=SURFACE, color=MUTED, linestyle="", label="invalid"),
                       plt.Line2D([], [], marker="x", color=MUTED, linestyle="", label="cut off at 128k tokens")],
              loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=3, fontsize=6.5)
    ax.set_title("Final stack: time per case on all 72 cases", loc="left")
    save(fig, "fig_final_times")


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


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    return num / (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5


def tokens_slack_size():
    """Planning output tokens against window slack W and against total POIs."""
    rows = [r for r in read("final_stack_cases.csv") if r["plan_cut_off"] == "False"]
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.9), sharey=True)
    for ax, key, label in ((axes[0], "W", "window slack W (min)"), (axes[1], "pois", "total POIs")):
        tidy(ax, "both")
        for name, color, marker in SETS:
            r = [x for x in rows if x["set"] == name]
            xs = [int(x[key]) for x in r]
            ys = [int(x["plan_output_tokens"]) / 1000 for x in r]
            rho = spearman(xs, ys)
            ax.scatter(xs, ys, marker=marker, color=color, s=16, edgecolor=SURFACE, linewidth=0.8,
                       label=f"{name} ({rho:+.2f})", zorder=3)
        ax.set_xlabel(label)
        ax.legend(fontsize=6, title="Spearman rho with tokens", title_fontsize=6, loc="upper center",
                  bbox_to_anchor=(0.5, -0.3), ncol=1)
    axes[1].set_xticks([45, 48, 50, 54, 55, 56])
    axes[0].set_ylabel("planning output tokens (k)")
    fig.suptitle("What drives generation length: slack or size?", x=0.02, ha="left", fontsize=8.5,
                 fontweight="bold", color=TEXT)
    fig.tight_layout()
    save(fig, "fig_tokens_slack_size")


def latency_tokens():
    """Planning call time is almost exactly proportional to its output tokens."""
    rows = read("final_stack_cases.csv")
    fig, ax = plt.subplots(figsize=(WIDTH, 2.4))
    tidy(ax, "both")
    ok = [r for r in rows if r["plan_cut_off"] == "False"]
    xs = [int(r["plan_output_tokens"]) / 1000 for r in ok]
    ys = [float(r["plan_s"]) for r in ok]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / sum((a - mx) ** 2 for a in xs)
    r = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / (sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys)) ** 0.5
    for name, color, marker in SETS:
        sel = [x for x in ok if x["set"] == name]
        ax.scatter([int(x["plan_output_tokens"]) / 1000 for x in sel], [float(x["plan_s"]) for x in sel],
                   marker=marker, color=color, s=16, edgecolor=SURFACE, linewidth=0.8, label=name, zorder=3)
    cut = [x for x in rows if x["plan_cut_off"] == "True"]
    ax.scatter([int(x["plan_output_tokens"]) / 1000 for x in cut], [float(x["plan_s"]) for x in cut],
               marker="x", color=ORANGE, s=36, linewidth=1.4, label="cut off (corner)", zorder=3)
    line = [0, 130]
    ax.plot(line, [my + slope * (v - mx) for v in line], color=MUTED, linewidth=1, linestyle="--", zorder=2)
    ax.text(70, my + slope * (70 - mx) - 90, f"{slope:.2f} s per 1k tokens, r = {r:.3f}", fontsize=6.5, color=TEXT_2)
    ax.set_xlabel("planning output tokens (k)")
    ax.set_ylabel("planning call time (s)")
    ax.legend(fontsize=6.5, loc="upper left")
    ax.set_title("LLM latency is generation length", loc="left")
    save(fig, "fig_latency_tokens")


def llm_vs_csp():
    """Per-case time of the final stack against the CSP solver (docs/timing/csp_v2.csv)."""
    path = ROOT / "docs/timing/csp_v2.csv"
    if not path.exists():
        print("docs/timing/csp_v2.csv not found: skipped fig_llm_vs_csp")
        return
    with open(path) as fh:
        csp = {r["case"]: r for r in csv.DictReader(fh)}
    rows = [r for r in read("final_stack_cases.csv") if r["case"] in csp]
    fig, ax = plt.subplots(figsize=(WIDTH, 3.6))
    tidy(ax, "both")
    ax.set_xscale("log")
    ax.set_yscale("log")
    for name, color, marker in SETS:
        for x in (r for r in rows if r["set"] == name):
            c, t = float(csp[x["case"]]["csp_s"]), float(x["wall_s"])
            if csp[x["case"]]["outcome"] == "timeout":
                ax.annotate("", xy=(c * 1.6, t), xytext=(c, t),
                            arrowprops=dict(arrowstyle="-|>", color=color, linewidth=0.9))
            if x["outcome"] == "valid":
                ax.scatter(c, t, marker=marker, s=20, color=color, edgecolor=SURFACE, linewidth=0.8, zorder=3)
            else:
                ax.scatter(c, t, marker=marker, s=24, facecolor=SURFACE, edgecolor=color, linewidth=1.1, zorder=3)
        ax.scatter([], [], marker=marker, color=color, label=name)
    lo, hi = 0.1, 2000
    ax.plot([lo, hi], [lo, hi], color=MUTED, linestyle="--", linewidth=1)
    ax.axhline(800, color=MUTED, linestyle=":", linewidth=0.9)
    ax.axvline(800, color=MUTED, linestyle=":", linewidth=0.9)
    ax.text(0.12, 860, "800 s limit", fontsize=6, color=TEXT_2)
    ax.text(420, 62, "LLM first", fontsize=6.5, color=TEXT_2, ha="center")
    ax.text(2.0, 1400, "CSP first", fontsize=6.5, color=TEXT_2, ha="center")
    ax.set_xlim(lo, hi)
    ax.set_ylim(50, hi)
    ax.set_xlabel("Solution A, CSP solver time (s, log scale)")
    ax.set_ylabel("Solution B, final stack time (s, log scale)")
    ax.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3,
              title="hollow: invalid LLM answer; arrow: CSP timed out at 800 s", title_fontsize=6)
    ax.set_title("Per case: who answered first", loc="left")
    save(fig, "fig_llm_vs_csp")

if __name__ == "__main__":
    pipeline()
    ledger()
    configs()
    final_times()
    tokens_slack_size()
    latency_tokens()
    llm_vs_csp()
    print(f"figures in {OUT.relative_to(ROOT)}")
