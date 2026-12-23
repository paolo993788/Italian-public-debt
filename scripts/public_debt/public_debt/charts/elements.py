"""Chart elements shared by several figures; `t` is a theme of `style.THEMES`."""

from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from .style import DASH, NOTEBOOK, fill_key, note, number_axis, row_axis, signed

COMPONENTS = {
    "primary deficit": "Primary deficit",
    "interest": "Interest",
    "real growth": "Real growth",
    "inflation": "Inflation",
    "stock-flow adjustment": "Stock-flow adjustment",
}


def component_colors(t: dict = NOTEBOOK) -> dict:
    """One colour for each component of the change in debt, the same in every chart.

    The stock-flow adjustment, the residual of the identity, is neutral.
    """
    return dict(zip(COMPONENTS, [*t["series"][:4], t["residual"]]))


def contributions(
    ax,
    positions,
    table: pd.DataFrame,
    colors: dict,
    net: str,
    t: dict = NOTEBOOK,
    width: float = 0.6,
    horizontal: bool = False,
) -> tuple:
    """Contributions stacked from zero, positive ones on one side and negative ones on the other.

    `colors` maps the columns of `table` to stack to their colours, and the diamonds mark its column
    `net`. Returns the negative and the positive end of each stack.
    """
    low, high = np.zeros(len(table)), np.zeros(len(table))
    draw, base = (ax.barh, "left") if horizontal else (ax.bar, "bottom")
    edge = {"edgecolor": t["surface"], "linewidth": 1.4, "zorder": 3}
    for name, color in colors.items():
        v = table[name].to_numpy(dtype=float)
        draw(positions, v, width, color=color, **edge, **{base: np.where(v >= 0, high, low)})
        low, high = low + np.minimum(v, 0.0), high + np.maximum(v, 0.0)
    marks = (table[net], positions) if horizontal else (positions, table[net])
    ring = {"edgecolors": t["surface"], "linewidths": 1.6}
    ax.scatter(*marks, marker="D", s=54, color=t["ink"], zorder=5, **ring)
    (ax.axvline if horizontal else ax.axhline)(0, color=t["axis"], lw=1.0, zorder=4)
    return low, high


def contribution_key(colors: dict, net: str, names: dict = COMPONENTS, t: dict = NOTEBOOK) -> list:
    """Colour key of `contributions`: a patch for each component, a diamond for the net effect."""
    diamond = {"marker": "D", "ls": "none", "ms": 7, "mec": t["surface"], "mew": 1.2}
    parts = [fill_key(names.get(k, k), color, edgecolor="none") for k, color in colors.items()]
    return [*parts, Line2D([], [], color=t["ink"], label=net, **diamond)]


def contribution_rows(
    ax,
    table: pd.DataFrame,
    t: dict = NOTEBOOK,
    decimals: int = 0,
    fontsize: float = 9,
    room: tuple = (0.03, 0.12),
) -> None:
    """Contributions to the change in the debt, one row for each period, with the net change.

    `room` is the space left of the longest bar and right of it, as fractions of the bars.
    """
    rows = row_axis(ax, [name.replace("-", DASH) for name in table.index])
    net = table["change in debt"]
    low, high = contributions(ax, rows, table, component_colors(t), net.name, t, horizontal=True)
    for row, end, change in zip(rows, high, net):
        text = f"net {signed(change, decimals)}"
        note(ax, text, (max(end, change), row), dx=8, fontsize=fontsize, color=t["ink"])
    span = high.max() - low.min()
    ax.set_xlim(low.min() - room[0] * span, high.max() + room[1] * span)
    number_axis(ax, "x", sign=True)


def bar_rows(
    ax,
    values: pd.Series,
    labels,
    colors,
    height: float = 0.64,
    dx: float = 5,
    fontsize: float = 9,
    t: dict = NOTEBOOK,
    **style,
) -> None:
    """Horizontal bars that carry their values, first row on top; the axis then needs no numbers."""
    rows = row_axis(ax, values.index)
    ax.barh(rows, values, height, color=colors, **style)
    for row, value, label in zip(rows, values, labels):
        note(ax, label, (value, row), dx=dx if value >= 0 else -dx, t=t, fontsize=fontsize)
    ax.axvline(0, color=t["axis"], lw=1.0)
    ax.grid(False)
    ax.tick_params(axis="x", labelbottom=False)
