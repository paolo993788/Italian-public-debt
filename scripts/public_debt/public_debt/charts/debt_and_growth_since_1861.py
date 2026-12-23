"""Figures of notebook 7, debt and growth since 1861."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .elements import component_colors, contribution_key, contribution_rows
from .style import (
    DASH,
    NOTEBOOK,
    ORDINAL,
    SERIES,
    blend,
    dot_key,
    fill_key,
    headline,
    label_ends,
    line_key,
    note,
    number,
    number_axis,
    percent_axis,
    row_axis,
    signed,
    source,
)

SOURCES = (
    "Sources: Osservatorio CPI on Bank of Italy, Istat, IMF and AMECO data (to 1994); Eurostat "
    "(from 1995)"
)
NUMBERS = "no one two three four five six seven eight nine ten".split()
TURNING_POINTS = (1894, 1913, 1920, 1947, 1994, 2007, 2020)  # the years with a label
DRIVERS = {
    "primary deficit": "Primary surpluses",
    "snowball": "Growth and inflation, net of interest",
    "stock-flow adjustment": "Operations outside the budget",
}

# --------------------------------------------------------------------------- falls of the debt


def driver_colors(t: dict = NOTEBOOK) -> dict:
    """Bands for the results of `history.fall_drivers`, in light steps of the component colours."""
    c = component_colors(t)
    steps = {"primary deficit": 0.32, "snowball": 0.30, "stock-flow adjustment": 0.38}
    base = {**c, "snowball": c["real growth"]}
    return {name: blend(base[name], t["surface"], step) for name, step in steps.items()}


def debt_falls(
    ax, debt: pd.Series, falls: pd.DataFrame, drivers: pd.Series, t: dict = NOTEBOOK
) -> None:
    """Debt ratio, % of GDP, with a band for each fall in the colour of its driver.

    `debt` is a fraction of GDP, `falls` has the rows of `history.phases` to mark, with the points
    lost written above, and `drivers` comes from `history.fall_drivers`. The turning points are
    labelled above the line at a peak and below it at a trough.
    """
    colors, level = driver_colors(t), 100 * debt
    previous, row = -np.inf, 0
    for label, start, end, change in falls[["from", "to", "change"]].itertuples():
        ax.axvspan(start, end, color=colors[drivers[label]], lw=0, zorder=0)
        middle = (start + end) / 2
        row = 1 - row if middle - previous < 0.04 * len(debt) else 0  # two rows for close bands
        top = {"xycoords": ("data", "axes fraction"), "fontsize": 8.5}
        note(ax, signed(100 * change, 0), (middle, 1), dy=-3 - 12 * row, t=t, **top)
        previous = middle
    ax.plot(level, color=t["ink"], lw=2.0, zorder=4)
    for year in sorted({*falls["from"], *falls["to"]} & set(TURNING_POINTS)):
        value, around = level[year], level.loc[year - 3 : year + 3]
        above = value >= around.max() or value < 0.15 * level.max()  # no room below
        ax.plot([year], [value], "o", ms=5.5, color=t["ink"], mec=t["surface"], mew=1.6, zorder=6)
        style = {"fontsize": 8.5, "linespacing": 1.15}
        note(ax, f"{year}\n{value + 1e-9:.0f}%", (year, value), dy=7 if above else -8, t=t, **style)


def debt_falls_key(drivers: pd.Series, t: dict = NOTEBOOK) -> list:
    """Colour key of `debt_falls`: a band for each driver found in the data."""
    found = set(drivers)
    colors = driver_colors(t).items()
    return [fill_key(DRIVERS[name], c, edgecolor="none") for name, c in colors if name in found]


# --------------------------------------------------------------------------- figures


def debt_ratio(debt: pd.Series, falls: pd.DataFrame, drivers: pd.Series):
    """Debt ratio since 1861 with its falls of at least 15 points (see `debt_falls`)."""
    first, last, surplus = debt.index[0], debt.index[-1], (drivers == "primary deficit").sum()
    fig, ax = plt.subplots(figsize=(11, 5))
    debt_falls(ax, debt, falls, drivers)
    ax.set_xlim(first - 2, last)
    ax.set_ylim(0, 1.24 * 100 * debt.max())
    percent_axis(ax)
    headline(
        ax,
        f"Debt fell sharply {NUMBERS[len(falls)]} times, {NUMBERS[surplus]} of them through budget "
        "surpluses"
        if len(falls) <= 10
        else "Rises and falls of the debt ratio",
        "General government gross debt, % of GDP. Bands mark the falls of at least 15 points, with "
        "the points of GDP lost, in the colour of what lowered the ratio most",
        key=debt_falls_key(drivers),
    )
    end = f"{100 * debt.iloc[-1]:.1f}% in {last}"
    label_ends(ax, {end: 100 * debt}, {end: NOTEBOOK["ink"]})
    source(fig, SOURCES)
    return fig


def _by_phase(table: pd.DataFrame, title: str):
    """Contributions to the change in the debt ratio in each phase, the first one on top."""
    fig, ax = plt.subplots(figsize=(11, 0.52 * len(table) + 2.0))
    contribution_rows(ax, table)
    headline(
        ax,
        title,
        "Contributions to the change in the debt ratio, percentage points of GDP, over each phase",
        key=contribution_key(component_colors(), "Net change"),
    )
    source(fig, SOURCES)
    return fig


def rises(table: pd.DataFrame):
    """What raised the debt ratio in each rise (`history.phase_contributions`)."""
    surplus = (table["primary deficit"] < 0).sum()
    title = (
        f"{NUMBERS[surplus].capitalize()} of the {NUMBERS[len(table)]} rises came with a primary "
        "surplus"
    )
    return _by_phase(table, title if surplus else "What raised the debt ratio")


def falls(table: pd.DataFrame):
    """What lowered the debt ratio in each fall (`history.phase_contributions`)."""
    long_ones = table.loc[table.index.intersection(["1894-1913", "1994-2007"])]
    uncovered = (
        len(long_ones) == 2 and (-long_ones["primary deficit"] < long_ones["interest"]).all()
    )
    return _by_phase(
        table,
        "Inflation made the largest fall; in the two long ones surpluses did not cover interest"
        if uncovered and table["inflation"].idxmin() == "1942-1947"
        else "What lowered the debt ratio",
    )


def foreign_currency_debt(debt: pd.DataFrame):
    """Debt by currency, % of GDP: columns `domestic` and `foreign`."""
    domestic, foreign, total = debt["domestic"], debt["foreign"], debt.sum(axis=1, skipna=False)
    top, light = int(foreign.idxmax()), blend(SERIES[0], NOTEBOOK["surface"], 0.55)
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.fill_between(debt.index, 0, domestic, color=light, lw=0, zorder=2)
    ax.fill_between(debt.index, domestic, total, color=SERIES[1], lw=0, zorder=2)
    ax.plot(total, color=NOTEBOOK["ink"], lw=1.4, zorder=3)
    ax.margins(x=0)
    ax.set_ylim(0, None)
    percent_axis(ax)
    headline(
        ax,
        f"In {top} debt in foreign currency was {foreign[top]:.0f}% of GDP, "
        f"{100 * foreign[top] / total[top]:.0f}% of the total",
        "General government gross debt by currency, % of GDP",
        key=[
            fill_key("In foreign currency", SERIES[1]),
            fill_key("In domestic currency", light),
            line_key("Total", NOTEBOOK["ink"], 1.4),
        ],
    )
    source(fig, "Source: Osservatorio CPI on Bank of Italy data; total from 1995: Eurostat")
    return fig


def gdp_per_head(level: pd.Series, growth: pd.Series, eras: dict):
    """GDP per head, euro at constant prices, with the average growth of each era, % a year."""
    last_era = growth.index[-1]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    for k, (name, (first, last)) in enumerate(eras.items()):
        if k % 2 == 0:
            ax.axvspan(first - 1, last, color=NOTEBOOK["neutral"], lw=0, zorder=0)
        top = {"xycoords": ("data", "axes fraction"), "fontsize": 9.5, "fontweight": "bold"}
        middle = ((first - 1 + last) / 2, 1)
        note(ax, f"{number(growth[name], 1)}%", middle, dy=-4, color=NOTEBOOK["ink"], **top)
    ax.plot(level, color=SERIES[2], lw=2.2, zorder=3)
    ax.set_yscale("log")
    low, high = 0.8 * level.min(), 2.0 * level.max()
    ax.set_ylim(low, high)
    ticks = [v for v in (2_500, 5_000, 10_000, 20_000, 40_000) if low < v < high]
    ax.set_yticks(ticks, [f"{v:,}" for v in ticks])
    ax.minorticks_off()
    ax.margins(x=0)
    headline(
        ax,
        f"Growth per head since 2008 is {number(growth[last_era], 1)}% a year, the lowest of any "
        "period since Unification"
        if growth.idxmin() == last_era
        else "GDP per head and its growth by period",
        "GDP per head, euro at 2020 prices, logarithmic scale; the figures at the top are the "
        "average growth of each period",
    )
    name = "GDP per head"
    label_ends(ax, {name: level}, {name: SERIES[2]}, fmt=lambda v: f"\n{v:,.0f}")
    source(fig, SOURCES)
    return fig


def interest_against_growth(quartiles: pd.DataFrame):
    """Interest rate less nominal growth by era: quartiles of the years, percentage points."""
    low, median, high = (quartiles[q] for q in (0.25, 0.5, 0.75))
    light = blend(SERIES[0], NOTEBOOK["surface"], 0.4)
    fig, ax = plt.subplots(figsize=(11, 4.2))
    rows = row_axis(ax, [name.replace("-", DASH) for name in quartiles.index])
    ax.hlines(rows, low, high, color=light, lw=11, zorder=2)
    ring = {"edgecolors": NOTEBOOK["surface"], "linewidths": 1.6}
    ax.scatter(median, rows, s=70, color=SERIES[0], zorder=4, **ring)
    for row, value in zip(rows, median):
        style = {"va": "baseline", "fontsize": 9.5, "color": NOTEBOOK["ink"]}
        note(ax, signed(value), (value, row), dy=11, **style)
    ax.axvline(0, color=NOTEBOOK["axis"], lw=1.1, zorder=3)
    ax.set_ylim(-0.6, len(rows) - 0.3)
    number_axis(ax, "x", sign=True)
    headline(
        ax,
        "Since 1995 the interest rate on the debt has exceeded growth in the median year"
        if (median.iloc[-2:] > 0).all()
        else "Interest rate and growth by period",
        "Effective interest rate minus nominal GDP growth, percentage points, by period: median "
        "year and middle half of the years",
        key=[dot_key("Median year", SERIES[0]), fill_key("Middle half of the years", light)],
    )
    source(fig, SOURCES)
    return fig


def growth_by_debt(table: pd.DataFrame):
    """Growth of GDP per head by debt ratio of the year before, in two periods of peace.

    `table` has periods and classes of debt as index, and the columns mean and count.
    """
    classes = table.index.unique(1)
    shades = dict(zip(classes, ORDINAL[::2]))
    low = table.xs(classes[0], level=1)["count"]  # years with a low debt in each period
    fig, ax = plt.subplots(figsize=(11, 4.4))
    x, centres = 0.0, {}
    for period in table.index.unique(0):
        start = x
        for name, color in shades.items():
            mean, years = table.loc[(period, name)]
            if years:
                ax.bar(x, mean, 0.72, color=color, zorder=3)
                box = {"facecolor": NOTEBOOK["surface"], "edgecolor": "none", "pad": 1.0}
                note(
                    ax, f"{number(mean, 1)}%\n{int(years)} years", (x, max(mean, 0)), dy=5, bbox=box
                )
            x += 1
        centres[(start + x - 1) / 2] = period.replace("-", DASH)
        x += 0.7
    ax.set_xticks(list(centres), centres.values())
    ax.set_ylim(min(0, 1.2 * table["mean"].min()), 1.22 * table["mean"].max())
    percent_axis(ax)
    headline(
        ax,
        "Growth was high when debt was low mostly because of the postwar decades"
        if low.iloc[1] > 3 * low.iloc[0]
        else "Growth and debt",
        "Average growth of GDP per head by debt ratio at the end of the previous year; wars and "
        f"their aftermath (1914{DASH}1949) left out",
        key=[fill_key(f"Debt {name.replace('-', DASH)} of GDP", c) for name, c in shades.items()],
    )
    source(fig, SOURCES)
    return fig


def years_to_target(paths: dict, gaps: dict, surplus: float):
    """Debt ratio with a constant surplus under different gaps between interest and growth, %.

    `paths` maps each case to its path (`accounting.path_to`), which ends at 100% of GDP, and `gaps`
    to its interest-growth differential.
    """
    colors = dict(zip(paths, (SERIES[2], SERIES[0], SERIES[1])))
    lengths = [len(path) - 1 for path in paths.values()]
    start = next(iter(paths.values())).index[0]
    horizon = start + min(45, max(lengths) + 2)
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.axhline(100, color=NOTEBOOK["axis"], lw=1.1, zorder=1)
    for name, path in paths.items():
        ax.plot(path.loc[:horizon], color=colors[name], lw=2.2, zorder=3)
        year, value = path.index[-1], path.iloc[-1]
        if value <= 100:
            ring = {"mec": NOTEBOOK["surface"], "mew": 1.6}
            ax.plot([year], [value], "o", ms=6.5, color=colors[name], zorder=5, **ring)
            note(ax, str(year), (year, value), dy=-9, fontsize=9.5, color=NOTEBOOK["ink"])
    ax.set_xlim(start, horizon)
    top = max(path.max() for path in paths.values())
    ax.set_ylim(90, min(top + 6, 1.5 * path.iloc[0]))
    percent_axis(ax)
    headline(
        ax,
        f"The same surplus takes {min(lengths)} to {max(lengths)} years to bring the debt to 100% "
        "of GDP"
        if max(lengths) < 100
        else "The same surplus under three gaps between interest and growth",
        f"Debt ratio with a primary surplus of {surplus:.1f}% of GDP every year, by gap between "
        "interest and growth, % of GDP",
        key=[
            line_key(f"As in {name.replace('-', DASH)} ({signed(gap)}%)", colors[name], 2.2)
            for name, gap in gaps.items()
        ],
    )
    source(
        fig, "Calculation on the data of this notebook, with constant surplus, interest and growth"
    )
    return fig
