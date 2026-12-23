"""Figures of notebook 3, macro and micro drivers of growth."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..data import NAMES
from .elements import contribution_key, contributions
from .style import (
    DASH,
    NOTEBOOK,
    SERIES,
    figure_headline,
    headline,
    label_ends,
    line_key,
    number_axis,
    panel_title,
    signed,
    source,
)

COLORS = dict(zip(NAMES.values(), SERIES))  # one colour for each country in every chart
PARTS = {
    "productivity per hour": "Productivity per hour",
    "hours per worker": "Hours per worker",
    "employment rate (15-64)": "Employment rate",
    "working-age share": "Working-age share",
}


def _by_country(ax, table: pd.DataFrame, **style) -> None:
    """One line for each country, with Italy in evidence."""
    for name in table:
        italy = name == "Italy"
        ax.plot(table[name].dropna(), color=COLORS[name], lw=2.4 if italy else 1.6, **style)
        ax.lines[-1].set_zorder(3 if italy else 2)


def _country_key(names) -> list:
    return [line_key(name, COLORS[name], 2.4 if name == "Italy" else 1.6) for name in names]


def real_gdp(index: pd.DataFrame):
    """Real GDP by country, index with the first year equal to 100."""
    start, last, change = index.index[0], index.index[-1], index.iloc[-1] - 100
    fig, ax = plt.subplots(figsize=(10, 4.6))
    _by_country(ax, index)
    ax.margins(x=0)
    number_axis(ax)
    headline(
        ax,
        f"Italy\u2019s real GDP grew {change['Italy']:.0f}% between {start} and {last}, against "
        f"{change['EU27']:.0f}% in the EU27",
        f"Real GDP, {start} = 100",
    )
    label_ends(ax, {name: index[name] for name in index}, COLORS, fmt=lambda v: f"{v:.0f}")
    source(fig, "Source: Eurostat, nama_10_gdp")
    return fig


def growth_accounting(table: pd.DataFrame):
    """Growth in GDP per capita and its components, one plot for each period.

    `table` has countries and periods as index (`growth.average_by_period`).
    """
    net, periods = "GDP per capita", table.index.unique("period")
    colors = dict(zip(table.columns.drop(net), SERIES))
    blocks = [table.xs(period, level="period") for period in periods]
    rank = [block[net].rank()["Italy"] for block in blocks]  # 1: the slowest growth of the four
    fig, axes = plt.subplots(1, len(blocks), figsize=(11, 4.6), sharey=True)
    for ax, period, block in zip(axes, periods, blocks):
        pace = f"Italy: {signed(block.loc['Italy', net])}% a year"
        panel_title(ax, NOTEBOOK, period.replace("-", DASH), pace)
        contributions(ax, np.arange(len(block)), block, colors, net)
        ax.set_xticks(range(len(block)), block.index)
        ax.grid(axis="x", visible=False)
    number_axis(axes[0], sign=True)
    figure_headline(
        fig,
        "Italy grew the least of the four countries until 2019 and the most since 2020"
        if rank == [1, 1, 4]
        else "Growth in GDP per capita and its components, by period",
        "Growth in GDP per capita and its components, average percentage points a year",
        key=contribution_key(colors, net, PARTS),
    )
    source(fig, "Source: Eurostat, nama_10_gdp, nama_10_pe, nama_10_a10_e and demo_pjanind")
    return fig


def structural_indicators(indicators: dict):
    """Employment, ageing and research by country: a table years x countries for each indicator."""
    panels = {
        "employment_rate": (f"Employment rate, 20{DASH}64", "% of the population"),
        "old_age_dependency": (
            "Old-age dependency ratio",
            f"people over 64, % of those aged 15{DASH}64",
        ),
        "rd_intensity": ("Research and development", "% of GDP"),
    }
    latest = {name: indicators[name].dropna(how="all").iloc[-1] for name in panels}
    employment, dependency, research = (row["Italy"] - row["EU27"] for row in latest.values())
    short = zip(("employment", "dependency", "research"), latest.values())
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.4))
    for ax, (name, (title, unit)) in zip(axes, panels.items()):
        panel_title(ax, NOTEBOOK, title, unit)
        _by_country(ax, indicators[name])
        ax.margins(x=0)
        number_axis(ax)
    figure_headline(
        fig,
        "Italy employs fewer people, is older and spends less on research than the EU27"
        if employment < 0 < dependency and research < 0
        else "Employment, ageing and research in Italy and its partners",
        "Latest year, Italy and EU27: "
        + "; ".join(f"{name} {row['Italy']:.1f}% and {row['EU27']:.1f}%" for name, row in short),
        key=_country_key(NAMES.values()),
    )
    source(fig, "Source: Eurostat, lfsi_emp_a, demo_pjanind and rd_e_gerdtot")
    return fig


def spreads(yields: pd.DataFrame, spread: pd.Series, average: dict):
    """10-year yields by country, % a year, and the spread between Italy and Germany, basis points.

    `average` has the average spread of each period.
    """
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4))
    panel_title(left, NOTEBOOK, "10-year government bond yields", "% a year")
    _by_country(left, yields)
    left.margins(x=0)
    panel_title(right, NOTEBOOK, f"Italy{DASH}Germany spread", "basis points, annual average")
    right.bar(spread.index, spread, 0.7, color=COLORS["Italy"])
    right.set_xlim(spread.index[0] - 0.6, spread.index[-1] + 0.6)
    for ax in (left, right):
        ax.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
        number_axis(ax)
    crisis = [
        f"{average[k]:.0f} basis points in {k.replace('-', DASH)}"
        for k in ("1999-2007", "2008-2013")
    ]
    before = spread.loc[:1998]
    figure_headline(
        fig,
        f"The Italy{DASH}Germany spread averaged " + " and ".join(crisis),
        f"Before the euro it reached {before.max():,.0f} basis points in {before.idxmax()}",
        key=_country_key(yields),
    )
    source(fig, "Source: Eurostat, irt_lt_mcby_a")
    return fig
