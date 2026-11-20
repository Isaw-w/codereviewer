"""Draw the paper's charts in one style.

Style (the same for every chart):
- Computer Modern 9 pt (TrueType, as the paper's Latin Modern), drawn at the printed width (included without scaling).
- One row per model; each bar is a difference from the expert rubric, with its value at the bar's end.
- Colours keep one meaning across charts: blue = model rubric or the Opus 5.5 rewrite, orange = the Sol rewrite.
- Vertical hairline grid, legend in one row above the plot (only with two series), summary row in bold below a rule.
Numbers are copied from the paper's tables (tab:permodel_gap and tab:new_goodrubric).
Run: python3 figures/make_figures.py
"""
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

MODEL, SOL = "#2a78d6", "#eb6834"
GRID, INK, MUTED = "#ececea", "#1d1d1b", "#6b6a65"
plt.rcParams.update({
    "font.family": "cmr10", "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True, "font.size": 9, "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": INK, "xtick.major.size": 0, "ytick.major.size": 0,
    "xtick.major.pad": 3, "ytick.major.pad": 6, "axes.labelpad": 5, "pdf.fonttype": 42,
})
WIDTH, ROW, TOP, BOTTOM = 5.2, 0.205, 0.42, 0.48   # inches


def bars(rows, summary, series, xlabel, xlim, out):
    """rows: [(name, d1, d2, ...)] top to bottom; summary: the same for the bold last row; series: [(label, colour)]."""
    allrows = rows + [summary]
    n, k = len(allrows), len(series)
    ys = [n - i for i in range(len(rows))] + [0]        # one empty slot between the models and the summary row
    top = TOP if k > 1 else 0.12
    plot_h = ROW * (n + 1) * (1.25 if k > 1 else 1)
    height = top + BOTTOM + plot_h
    fig = plt.figure(figsize=(WIDTH, height))
    ax = fig.add_axes([1.25 / WIDTH, BOTTOM / height, (WIDTH - 1.25 - 0.15) / WIDTH, plot_h / height])
    h = 0.62 / k
    for y, (name, *vals) in zip(ys, allrows):
        for j, (v, (_, c)) in enumerate(zip(vals, series)):
            yy = y + (k - 1) * h / 2 - j * h
            ax.barh(yy, v, height=h * 0.9, color=c, zorder=2)
            ax.text(v + 0.15, yy, f"{v:+.1f}", va="center", ha="left", fontsize=8 if k > 1 else 9,
                    color=INK, fontfamily="cmb10" if y == 0 else "cmr10")
    ax.axhline(1, color=GRID, lw=0.8, xmin=-0.3, clip_on=False)
    ax.axvline(0, color=MUTED, lw=0.8, zorder=1)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in allrows])
    ax.get_yticklabels()[-1].set_fontfamily("cmb10")
    ax.set_ylim(-0.6, n + 0.6)
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    for side in ax.spines.values():
        side.set_visible(False)
    if k > 1:
        handles = [plt.Rectangle((0, 0), 1, 1, color=c, label=l) for l, c in series]
        fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.25 / WIDTH - 0.012, 1 - 0.06 / height), ncol=k,
                   frameon=False, borderaxespad=0, handletextpad=0.4, columnspacing=1.6, handlelength=1.0)
    fig.savefig(HERE / out)
    fig.savefig(HERE / out.replace(".pdf", ".png"), dpi=220)
    plt.close(fig)


# tab:permodel_gap: share of criteria met on confirmed matched pairs (human, model), plotted as the gap (model minus expert), largest first.
GAP = [("Claude Sonnet 4", 75.7, 88.6), ("Claude Opus 4.6", 73.3, 84.9), ("Qwen 3.5 397B", 78.9, 88.9),
       ("GPT-5.4", 81.8, 90.8), ("DeepSeek R1", 83.2, 91.3), ("Gemini 2.5 Pro", 86.6, 94.5),
       ("MiMo V2 Pro", 85.2, 93.0), ("Kimi K2.5", 84.1, 91.8), ("DeepSeek V3.2 Exp", 80.6, 87.2),
       ("Gemini 3.1 Pro", 84.2, 88.5), ("Gemini 3 Flash", 84.6, 85.3)]
GAPS = sorted([(m, round(b - a, 1)) for m, a, b in GAP], key=lambda r: -r[1])
bars(GAPS, ("All models", round(89.4 - 81.4, 1)), [("Gap", MODEL)],
     "Model criterion met minus expert criterion met (percentage points)", (0, 14.5), "matched_pair_gap.pdf")

# tab:new_goodrubric: score under the human rubric, the Opus 5.5 rewrite and the Sol rewrite, plotted as the gain of each rewrite, largest Sol gain first.
GOOD = [("Kimi K2.5", 71.4, 74.9, 77.9), ("Gemini 2.5 Pro", 70.9, 75.5, 78.2), ("Claude Opus 4.6", 70.2, 74.4, 77.5),
        ("Qwen 3.5 9B", 69.6, 72.9, 75.4), ("DeepSeek R1", 69.6, 74.5, 76.8), ("GPT-5.4", 68.5, 72.2, 74.6),
        ("Qwen 3.5 397B", 68.3, 72.9, 75.0), ("MiMo V2 Pro", 68.3, 72.5, 75.2), ("Gemini 3.1 Pro", 68.2, 71.9, 75.2),
        ("Gemma 3 4B", 67.1, 70.9, 73.5), ("Gemini 3 Flash", 67.0, 69.4, 72.5), ("DeepSeek V3.2 Exp", 66.2, 69.7, 72.4),
        ("Claude Sonnet 4", 59.1, 63.2, 66.7)]
GAINS = sorted([(m, round(b - a, 1), round(c - a, 1)) for m, a, b, c in GOOD], key=lambda r: -r[2])
bars(GAINS, ("Mean", round(71.9 - 68.1, 1), round(74.7 - 68.1, 1)), [("Opus 5.5 rewrite", MODEL), ("Sol rewrite", SOL)],
     "Score gain over the expert rubric (points)", (0, 8.6), "rewrite_scores.pdf")
