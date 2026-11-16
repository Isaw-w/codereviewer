"""Draw the paper's charts in one style.

Style (the same for every chart):
- Computer Modern 9 pt (TrueType, as the paper's Latin Modern), drawn at the printed width (included without scaling).
- One row per model; one dot per rubric; a light line joins the dots of a row.
- Colours keep one meaning across charts: grey = human rubric, blue = model rubric or the Opus 5.5 rewrite,
  orange = the Sol rewrite.
- Vertical hairline grid, no axis lines, legend in one row above the plot, summary row in bold below a rule.
Numbers are copied from the paper's tables (tab:permodel_gap and tab:new_goodrubric).
Run: python3 figures/make_figures.py  (writes the PDFs and PNGs next to this script)
"""
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

HUMAN, MODEL, SOL = "#9a9893", "#2a78d6", "#eb6834"
LINK, GRID, INK, MUTED = "#dcdbd7", "#ececea", "#1d1d1b", "#6b6a65"
plt.rcParams.update({
    "font.family": "cmr10", "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True, "font.size": 9, "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": INK, "xtick.major.size": 0, "ytick.major.size": 0,
    "xtick.major.pad": 3, "ytick.major.pad": 6, "axes.labelpad": 5, "pdf.fonttype": 42,
})
WIDTH, ROW, TOP, BOTTOM = 5.2, 0.205, 0.42, 0.48   # inches
DOT = dict(s=30, linewidths=0.8, edgecolors="white", zorder=3)


def dots(rows, summary, series, xlabel, xlim, xticks, out, gap_label=None):
    """rows: [(name, v1, v2, ...)] top to bottom; summary: the same for the bold last row; series: [(label, colour)]."""
    allrows = rows + [summary]
    n = len(allrows)
    ys = [n - i for i in range(len(rows))] + [0]        # one empty slot between the models and the summary row
    height = TOP + BOTTOM + ROW * (n + 1)
    fig = plt.figure(figsize=(WIDTH, height))
    ax = fig.add_axes([1.25 / WIDTH, BOTTOM / height, (WIDTH - 1.25 - (0.55 if gap_label else 0.15)) / WIDTH, ROW * (n + 1) / height])
    for y, (name, *vals) in zip(ys, allrows):
        ax.plot([min(vals), max(vals)], [y, y], color=LINK, lw=1.3, zorder=1, solid_capstyle="round")
        for v, (_, c) in zip(vals, series):
            ax.scatter(v, y, color=c, **DOT)
        if gap_label:
            ax.text(1.02, y, f"{vals[1] - vals[0]:+.1f}", transform=ax.get_yaxis_transform(), va="center", ha="left",
                    color=INK, fontfamily="cmb10" if y == 0 else "cmr10")
    ax.axhline(0.5 + 0.5, color=GRID, lw=0.8, xmin=-0.3, clip_on=False)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in allrows])
    ax.get_yticklabels()[-1].set_fontfamily("cmb10")
    ax.set_ylim(-0.6, n + 0.6)
    ax.set_xlim(*xlim)
    ax.set_xticks(list(xticks))
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    for side in ax.spines.values():
        side.set_visible(False)
    if gap_label:
        ax.text(1.02, n + 0.6, gap_label, transform=ax.get_yaxis_transform(), va="bottom", ha="left", color=MUTED)
    handles = [ax.scatter([], [], color=c, label=l, **DOT) for l, c in series]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.25 / WIDTH - 0.012, 1 - 0.06 / height), ncol=len(series),
               frameon=False, borderaxespad=0, handletextpad=0.2, columnspacing=1.6, handlelength=1.0)
    fig.savefig(HERE / out)
    fig.savefig(HERE / out.replace(".pdf", ".png"), dpi=220)
    plt.close(fig)


# tab:permodel_gap: share of criteria met on confirmed matched pairs (human, model), sorted by the gap.
GAP = [("Claude Sonnet 4", 75.7, 88.6), ("Claude Opus 4.6", 73.3, 84.9), ("Qwen 3.5 397B", 78.9, 88.9),
       ("GPT-5.4", 81.8, 90.8), ("DeepSeek R1", 83.2, 91.3), ("Gemini 2.5 Pro", 86.6, 94.5),
       ("MiMo V2 Pro", 85.2, 93.0), ("Kimi K2.5", 84.1, 91.8), ("DeepSeek V3.2 Exp", 80.6, 87.2),
       ("Gemini 3.1 Pro", 84.2, 88.5), ("Gemini 3 Flash", 84.6, 85.3)]
dots(GAP, ("All models", 81.4, 89.4), [("Human criterion", HUMAN), ("Model criterion", MODEL)],
     "Matched criteria met (%)", (70, 96), range(70, 96, 5), "matched_pair_gap.pdf", gap_label="Gap")

# tab:new_goodrubric: score under the human rubric, the Opus 5.5 rewrite and the Sol rewrite, sorted by the human rubric.
GOOD = [("Kimi K2.5", 71.4, 74.9, 77.9), ("Gemini 2.5 Pro", 70.9, 75.5, 78.2), ("Claude Opus 4.6", 70.2, 74.4, 77.5),
        ("Qwen 3.5 9B", 69.6, 72.9, 75.4), ("DeepSeek R1", 69.6, 74.5, 76.8), ("GPT-5.4", 68.5, 72.2, 74.6),
        ("Qwen 3.5 397B", 68.3, 72.9, 75.0), ("MiMo V2 Pro", 68.3, 72.5, 75.2), ("Gemini 3.1 Pro", 68.2, 71.9, 75.2),
        ("Gemma 3 4B", 67.1, 70.9, 73.5), ("Gemini 3 Flash", 67.0, 69.4, 72.5), ("DeepSeek V3.2 Exp", 66.2, 69.7, 72.4),
        ("Claude Sonnet 4", 59.1, 63.2, 66.7)]
dots(GOOD, ("Mean", 68.1, 71.9, 74.7), [("Human rubric", HUMAN), ("Opus 5.5 rewrite", MODEL), ("Sol rewrite", SOL)],
     "MoReBench score", (55, 81), range(55, 81, 5), "rewrite_scores.pdf")
