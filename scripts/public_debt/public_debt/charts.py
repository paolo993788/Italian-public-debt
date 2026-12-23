"""Chart elements shared by the README figures and the notebooks, on top of the layout helpers of `figstyle`."""

from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from .figstyle import DASH, DASHED, DOTTED, NOTEBOOK, blend, signed

COMPONENTS = {"primary deficit": "Primary deficit", "interest": "Interest", "real growth": "Real growth",
              "inflation": "Inflation", "stock-flow adjustment": "Stock-flow adjustment"}
FALL_DRIVERS = {"primary deficit": "Primary surpluses", "snowball": "Growth and inflation, net of interest",
                "stock-flow adjustment": "Operations outside the budget"}
SPREAD_EVENTS = {2012: "Euro-area crisis", 2018: "Budget dispute"}      # years labelled in the spread charts


def component_colors(t: dict = NOTEBOOK) -> dict:
    """One colour per component of the change in debt, the same in every chart. The stock-flow adjustment, the
    residual of the identity, is neutral."""
    return dict(zip(COMPONENTS, [*t["series"][:4], t["residual"]]))


def contributions(ax, positions, table, colors: dict, net: str, t: dict = NOTEBOOK, width: float = 0.6,
                  horizontal: bool = False) -> tuple:
    """Contributions stacked from zero, positive ones on one side and negative ones on the other, and their net effect.

    `colors` maps the columns of `table` to stack to their colours, and the diamonds mark its column `net`. Returns
    the negative and the positive end of each stack.
    """
    low, high = np.zeros(len(table)), np.zeros(len(table))
    draw, base = (ax.barh, "left") if horizontal else (ax.bar, "bottom")
    for name, color in colors.items():
        v = table[name].to_numpy(dtype=float)
        draw(positions, v, width, color=color, edgecolor=t["surface"], linewidth=1.4, zorder=3,
             **{base: np.where(v >= 0, high, low)})
        low, high = low + np.minimum(v, 0.0), high + np.maximum(v, 0.0)
    marks = (table[net], positions) if horizontal else (positions, table[net])
    ax.scatter(*marks, marker="D", s=54, color=t["ink"], edgecolors=t["surface"], linewidths=1.6, zorder=5)
    (ax.axvline if horizontal else ax.axhline)(0, color=t["axis"], lw=1.0, zorder=4)
    return low, high


def contribution_key(colors: dict, net: str, names: dict = COMPONENTS, t: dict = NOTEBOOK) -> list:
    """Key entries of `contributions`: a patch per component and the diamond of the net effect."""
    return [*(Patch(facecolor=color, edgecolor="none", label=names.get(name, name)) for name, color in colors.items()),
            Line2D([], [], marker="D", ls="none", ms=7, color=t["ink"], mec=t["surface"], mew=1.2, label=net)]


def driver_colors(t: dict = NOTEBOOK) -> dict:
    """Bands for the results of `history.fall_drivers`, in light steps of the colours of the components."""
    c = component_colors(t)
    return {"primary deficit": blend(c["primary deficit"], t["surface"], 0.32), "snowball": blend(c["real growth"], t["surface"], 0.30),
            "stock-flow adjustment": blend(c["stock-flow adjustment"], t["surface"], 0.38)}


def debt_falls(ax, debt: pd.Series, falls: pd.DataFrame, drivers: pd.Series, marks=(), t: dict = NOTEBOOK) -> None:
    """Debt ratio (percent of GDP) with a band for each fall, in the colour of its driver, and the points lost above it.

    `debt` is a fraction of GDP, `falls` has the rows of `history.phases` to mark, `drivers` comes from
    `history.fall_drivers` and `marks` lists the years to label, above the line at a peak and below it at a trough.
    """
    colors, level = driver_colors(t), 100 * debt
    previous, row = -np.inf, 0
    for label, start, end, change in falls[["from", "to", "change"]].itertuples():
        ax.axvspan(start, end, color=colors[drivers[label]], lw=0, zorder=0)
        middle = (start + end) / 2
        row = 1 - row if middle - previous < 0.04 * len(debt) else 0             # two rows where the bands are close
        ax.annotate(signed(100 * change, 0), (middle, 1), xycoords=("data", "axes fraction"), xytext=(0, -3 - 12 * row),
                    textcoords="offset points", ha="center", va="top", fontsize=8.5, color=t["ink2"])
        previous = middle
    ax.plot(level, color=t["ink"], lw=2.0, zorder=4)
    for year in marks:
        peak = level[year] >= level.loc[year - 3:year + 3].max() or level[year] < 0.15 * level.max()       # room below
        ax.plot([year], [level[year]], "o", ms=5.5, color=t["ink"], mec=t["surface"], mew=1.6, zorder=6)
        ax.annotate(f"{year}\n{level[year] + 1e-9:.0f}%", (year, level[year]), xytext=(0, 7 if peak else -8), textcoords="offset points",
                    ha="center", va="bottom" if peak else "top", fontsize=8.5, color=t["ink2"], linespacing=1.15)


def debt_falls_key(drivers: pd.Series, t: dict = NOTEBOOK) -> list:
    """Key entries of `debt_falls`: a band for each driver found in the data."""
    return [Patch(facecolor=color, edgecolor="none", label=FALL_DRIVERS[name])
            for name, color in driver_colors(t).items() if name in set(drivers)]


def _bands(t: dict) -> tuple:
    """Colours of the outer and inner band of a fan; the inner one is drawn over the outer one."""
    outer, inner = t["band"]
    return tuple(blend(t["series"][0], t["surface"], alpha) for alpha in (outer, 1 - (1 - outer) * (1 - inner)))


def fan(ax, percentiles: pd.DataFrame, start_year: int, start: float, t: dict = NOTEBOOK) -> pd.DataFrame:
    """Simulated paths as a fan: bands with half and 90% of the paths around the median, opening from the last
    observation, `start` in `start_year`, whose level is a dotted line.

    `percentiles` has the years as index and the columns p5, p25, p50, p75 and p95. Returns it with the first point added.
    """
    p = pd.concat([pd.DataFrame(start, index=[start_year], columns=percentiles.columns), percentiles])
    outer, inner = _bands(t)
    ax.fill_between(p.index, p["p5"], p["p95"], color=outer, lw=0, zorder=1)
    ax.fill_between(p.index, p["p25"], p["p75"], color=inner, lw=0, zorder=2)
    ax.axhline(start, color=t["ink2"], lw=1.0, ls=DOTTED, zorder=3)
    ax.plot(p.index, p["p50"], color=t["series"][0], lw=2.4, zorder=4)
    return p


def fan_key(start_year: int, t: dict = NOTEBOOK) -> list:
    """Key entries of `fan`."""
    outer, inner = _bands(t)
    return [Line2D([], [], color=t["series"][0], lw=2.4, label="Median"),
            Patch(facecolor=inner, edgecolor="none", label="Half of the paths"),
            Patch(facecolor=outer, edgecolor="none", label="90% of the paths"),
            Line2D([], [], color=t["ink2"], lw=1.0, ls=DOTTED, label=f"Debt in {start_year}")]


def spread_parts(ax, frame: pd.DataFrame, t: dict = NOTEBOOK, events: bool = True) -> None:
    """Sovereign spread, the part explained by fundamentals and the rest as bars: `fiscal_space.fundamental_spread`.

    `events` labels the two episodes of `SPREAD_EVENTS`: switch it off when the data are synthetic.
    """
    ax.bar(frame.index, frame["residual"], 0.62, color=t["series"][1], zorder=2)
    ax.axhline(0, color=t["axis"], lw=1, zorder=1)
    ax.plot(frame.index, frame["fundamental"], color=t["ink2"], lw=1.7, ls=DASHED, zorder=3)
    ax.plot(frame.index, frame["actual"], color=t["series"][0], lw=2.6, zorder=4)
    for year, text in SPREAD_EVENTS.items() if events else ():
        if year in frame.index:
            ax.annotate(text, (year, frame.loc[year, ["actual", "fundamental"]].max()), xytext=(0, 9),
                        textcoords="offset points", ha="center", va="bottom", fontsize=9, color=t["ink2"])


def spread_key(t: dict = NOTEBOOK) -> list:
    """Key entries of `spread_parts`."""
    return [Line2D([], [], color=t["series"][0], lw=2.6, label=f"BTP{DASH}Bund spread"),
            Line2D([], [], color=t["ink2"], lw=1.7, ls=DASHED, label="Explained by fundamentals"),
            Patch(facecolor=t["series"][1], edgecolor="none", label="Not explained by fundamentals")]


def source_note(fig, text: str, official: bool = True) -> None:
    """Source of the data under the plots of a notebook figure, on the left edge shared by its title and key. With
    synthetic data (`official` false) it says so instead."""
    fig.supxlabel(text if official else "Synthetic placeholder data, not statistics about Italy", ha="left",
                  x=0.08 / fig.get_figwidth(), fontsize=8.5, color=NOTEBOOK["ink2"])
