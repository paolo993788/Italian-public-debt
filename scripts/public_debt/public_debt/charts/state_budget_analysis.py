"""Figures of notebook 2, state budget analysis."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from ..data import COFOG
from .elements import bar_rows
from .style import (
    DASH,
    DASHED,
    NEGATIVE,
    NOTEBOOK,
    SERIES,
    blend,
    figure_headline,
    fill_key,
    headline,
    label_ends,
    line_key,
    note,
    number_axis,
    panel_title,
    percent_axis,
    signed,
    source,
)


def revenue_and_expenditure(italy: pd.DataFrame):
    """Revenue and expenditure of general government, % of GDP: years x ESA 2010 items."""
    totals = {"Expenditure": "TE", "Revenue": "TR"}
    totals = {name: italy[code] for name, code in totals.items()}
    totals["Before interest"] = italy["TE"] - italy["D41PAY"]
    items = {
        "Cash benefits": "D62PAY",
        "Public wages": "D1PAY",
        "Interest": "D41PAY",
        "Investment": "P51G",
    }
    items = {name: italy[code] for name, code in items.items()}
    colors = {
        "Expenditure": NOTEBOOK["ink"],
        "Revenue": SERIES[0],
        "Before interest": NOTEBOOK["ink2"],
        "Interest": SERIES[1],
        "Cash benefits": SERIES[2],
        "Public wages": SERIES[3],
        "Investment": SERIES[4],
    }
    first, last = int(italy.index.min()), int(italy.index.max())
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    panels = {"Expenditure and revenue": totals, "Main spending items": items}
    for ax, (title, lines) in zip(axes, panels.items()):
        panel_title(ax, NOTEBOOK, title)
        for name, line in lines.items():
            thin = name == "Before interest"
            ax.plot(line, color=colors[name], lw=1.6 if thin else 2, ls=DASHED if thin else "-")
        ax.margins(x=0)
        percent_axis(ax)
    axes[1].set_ylim(bottom=0)
    figure_headline(
        fig,
        f"Italy has spent more than it collected in every year since {first}"
        if (italy["TE"] > italy["TR"]).all()
        else f"Italy\u2019s public expenditure and revenue, {first}{DASH}{last}",
        f"General government, % of GDP; in {last} expenditure was {italy['TE'][last]:.1f}% and "
        f"revenue {italy['TR'][last]:.1f}%; cash social benefits are mainly pensions",
    )
    for ax, lines in zip(axes, panels.values()):
        label_ends(ax, lines, colors, fmt=lambda v: f"{v:.1f}%")
    source(fig, "Source: Eurostat, gov_10a_main")
    return fig


def spending_gap(gap: pd.Series, year: int):
    """Spending of Italy minus that of the EU27 by COFOG code, points of GDP.

    The functions are in order of size, each followed by the groups that it includes.
    """
    order = []
    for function in gap[gap.index.str.len() == 4].sort_values(ascending=False).index:
        groups = gap[gap.index.str.startswith(function) & (gap.index.str.len() > 4)]
        order += [function, *groups.sort_values(ascending=False).index]
    gap, more, less = gap[order], SERIES[1], SERIES[0]
    names, colors = [], []
    for code, value in gap.items():
        part = len(code) > 4
        names.append(
            f"of which: {COFOG[code]}" if part else COFOG[code][0].upper() + COFOG[code][1:]
        )
        colors.append(blend(more if value > 0 else less, NOTEBOOK["surface"], 0.5 if part else 1.0))
    fig, ax = plt.subplots(figsize=(10, 5.8))
    bar_rows(ax, gap.set_axis(names), map(signed, gap), colors)
    for label, code in zip(ax.get_yticklabels(), gap.index):
        label.set_color(NOTEBOOK["muted" if len(code) > 4 else "ink"])
    ax.margins(x=0.08, y=0.02)
    largest = [f"{COFOG[code]} ({signed(gap[code])})" for code in gap.abs().nlargest(2).index]
    headline(
        ax,
        "Largest differences from the EU27: " + " and ".join(largest),
        f"Italy minus EU27, general government expenditure by function, {year}, percentage points "
        "of GDP",
        key=[
            fill_key("Italy spends more", more),
            fill_key("Italy spends less", less),
            fill_key(
                "Paler bars: part of the function above", blend(more, NOTEBOOK["surface"], 0.5)
            ),
        ],
    )
    source(fig, "Source: Eurostat, gov_10a_exp (COFOG)")
    return fig


def fiscal_stance(balances: pd.DataFrame, stance: pd.DataFrame, correlation: float, p_value: float):
    """Budget balances, and the change in the adjusted balance against the output gap, in percent.

    `stance` has two columns, the output gap and the change in the balance, whose correlation and
    p-value are given.
    """
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.6))
    panel_title(left, NOTEBOOK, "Balances", "% of GDP")
    for name, color in zip(balances, SERIES):
        left.plot(balances[name], color=color, lw=2)
    left.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
    left.axhline(-3, color=NEGATIVE, ls=DASHED, lw=1.0)
    left.margins(x=0)
    number_axis(left)
    panel_title(
        right,
        NOTEBOOK,
        "Fiscal stance against the output gap",
        "change in the adjusted balance before interest, points; gap in %",
    )
    ring = {"edgecolors": NOTEBOOK["surface"], "linewidths": 1}
    right.scatter(stance.iloc[:, 0], stance.iloc[:, 1], s=34, color=SERIES[2], zorder=3, **ring)
    for year, (gap, change) in stance.iterrows():
        if abs(gap) > 2.5 or abs(change) > 1.4 or year == stance.index.max():
            note(right, str(year), (gap, change), dx=5, dy=3, va="baseline", fontsize=8.5)
    right.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
    right.axvline(0, color=NOTEBOOK["axis"], lw=0.8)
    number_axis(right, "x", sign=True)
    number_axis(right, "y", sign=True)
    headline_balance = balances.iloc[:, 0].dropna()
    figure_headline(
        fig,
        f"The deficit exceeded 3% of GDP in {(headline_balance < -3).sum()} of "
        f"{len(headline_balance)} years",
        f"Policy {'tightened' if correlation > 0 else 'loosened'} slightly in good times on "
        f"average, but the correlation of {signed(correlation, 2)} is "
        f"{'' if p_value < 0.05 else 'not '}statistically significant (p = {p_value:.2f})",
        key=[
            *(line_key(name, color) for name, color in zip(balances, SERIES)),
            line_key("3% deficit reference", NEGATIVE, 1.0, ls=DASHED),
        ],
    )
    source(
        fig,
        "Source: Eurostat, gov_10dd_edpt1 and nama_10_gdp; output gap from a Hodrick\u2013Prescott "
        "filter",
    )
    return fig
