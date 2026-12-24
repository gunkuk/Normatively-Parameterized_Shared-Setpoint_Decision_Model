"""Generate the seven-rule R2 group-characteristics figure from table A3."""
from pathlib import Path

import pandas as pd

RULES = ["Mean", "Median", "A0", "A0.5", "A1", "A2", "Ainf"]
LABELS = ["Mean", "Median", "ε = 0", "ε = 0.5", "ε = 1", "ε = 2", "ε = ∞"]
COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#5C4B81"]
METRICS = ["Efficiency", "Equity", "Equality"]


def figure_data(a3):
    rows = []
    slices = (("N", "Q", "All", range(3, 11)), ("Q", "N", "All", range(1, 6)))
    for axis, fixed, value, levels in slices:
        for level in levels:
            subset = a3[(a3[axis] == str(level)) & (a3[fixed] == value)]
            for metric in METRICS:
                panel = subset[subset.Measure == metric].set_index("Rule")
                for name in [*RULES, "Range 7"]:
                    rows.append((axis, level, metric, name, panel.at[name, "Original"]))
    return pd.DataFrame(rows, columns=["axis", "level", "metric", "series", "value"])


def render(data, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 8,
                        "svg.fonttype": "none", "svg.hashsalt": "npsdm-r2-fig7"})
    fig, axes = plt.subplots(3, 2, figsize=(158 / 25.4, 127 / 25.4))
    fig.subplots_adjust(left=.115, right=.875, top=.85, bottom=.11, hspace=.48, wspace=.55)
    for column, (axis, title) in enumerate((("N", "Group size"), ("Q", "Heterogeneity quintile"))):
        for row, metric in enumerate(METRICS):
            ax = axes[row, column]
            panel = data[(data.axis == axis) & (data.metric == metric)]
            for name, label, color in zip(RULES, LABELS, COLORS):
                line = panel[panel.series == name]
                ax.plot(line.level, line.value, color=color, lw=1.1, marker="o", ms=2, label=label)
            gap = panel[panel.series == "Range 7"]
            right = ax.twinx()
            right.plot(gap.level, gap.value, "--", color="#333333", lw=1, label="7-rule range")
            right.set_ylim(bottom=0)
            ax.set_xticks(gap.level)
            ax.tick_params(axis="both", length=2, pad=2)
            right.tick_params(length=2, pad=2)
            ax.grid(axis="y", color="#dddddd", lw=.45)
            if column == 0:
                ax.set_ylabel(metric)
            if row == 0:
                ax.set_title(title)
            if row == 2:
                ax.set_xlabel("Occupants" if axis == "N" else "Within-size quintile")
    left = axes[0, 0].get_lines()
    fig.legend([*left, right.get_lines()[0]], [*LABELS, "7-rule range"], loc="upper center",
               ncol=4, frameon=False, columnspacing=1.2, handlelength=1.6)
    fig.savefig(path, metadata={"Date": None} if path.suffix == ".svg" else None, dpi=200)
    plt.close(fig)
    if path.suffix == ".svg":
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_bytes(("\n".join(line.rstrip() for line in lines) + "\n").encode("utf-8"))
