"""Figures of notebook 1, debt history and decomposition."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from .elements import component_colors, contribution_key, contributions
from .style import (
    DASH,
    DASHED,
    NOTEBOOK,
    SERIES,
    direct_labels,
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

ACCOUNTS = "Source: Eurostat, gov_10dd_edpt1 and nama_10_gdp"


def debt_ratio(italy: pd.Series, eu27: pd.Series, before: pd.Series, projection: pd.Series):
    """Debt of Italy and of the EU27, % of GDP.

    `before` is the AMECO series, used for the years before the first of `italy`, and `projection`
    that of the IMF, which can be empty.
    """
    first, last, peak = int(italy.index[0]), int(italy.index[-1]), int(italy.idxmax())
    path = pd.concat([before.loc[: first - 1], italy])
    key = [
        line_key(f"Italy (AMECO to {first - 1}, then Eurostat)", SERIES[0], 2.2),
        line_key("EU27", SERIES[1], 2.2),
    ]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot(path, color=SERIES[0], lw=2.2)
    ax.plot(eu27, color=SERIES[1], lw=2.2)
    if len(projection):
        ax.axvspan(last, projection.index[-1], color=NOTEBOOK["neutral"], lw=0, zorder=0)
        ax.plot(pd.concat([italy.iloc[-1:], projection]), color=SERIES[0], lw=1.6, ls=DASHED)
        key.append(line_key("Italy, IMF projection", SERIES[0], 1.6, ls=DASHED))
    ax.margins(x=0)
    ax.set_ylim(0, 1.12 * path.max())
    percent_axis(ax)
    common = int(min(last, eu27.index[-1]))
    headline(
        ax,
        f"Italy\u2019s debt peaked at {italy[peak]:.0f}% of GDP in {peak} and was "
        f"{italy[common]:.0f}% in {common}, {italy[common] - eu27[common]:.0f} points above the "
        "EU27",
        "General government gross debt, % of GDP (excessive deficit procedure definition)",
        key=key,
    )
    for year in [peak, last] if last - peak > 3 else [peak]:  # one label when they are close
        ring = {"mec": NOTEBOOK["surface"], "mew": 1.8}
        ax.plot([year], [italy[year]], "o", ms=6.5, color=SERIES[0], zorder=6, **ring)
        note(ax, f"{year}: {italy[year]:.1f}%", (year, italy[year]), dy=9, va="baseline")
    end = (eu27.index[-1], eu27.iloc[-1], f"{eu27.iloc[-1]:.1f}%", SERIES[1])
    direct_labels(ax, NOTEBOOK, [end], fontsize=9)
    source(
        fig,
        "Sources: European Commission, AMECO; Eurostat, gov_10dd_edpt1; IMF, World Economic "
        "Outlook",
    )
    return fig


def rates_and_primary_balance(rate: pd.Series, growth: pd.Series, balance: pd.DataFrame):
    """Interest rate against growth, and primary balance against its stabilising level.

    `balance` comes from `accounting.primary_balance_gap`; everything is in percent.
    """
    colors, dearer, above = component_colors(), rate > growth, balance["gap"] > 0
    actual, needed = balance["primary balance"], balance["debt-stabilising primary balance"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4))
    shade = {"where": dearer, "interpolate": True, "color": colors["interest"], "alpha": 0.15}
    left.fill_between(rate.index, rate, growth, lw=0, **shade)
    left.plot(rate, color=colors["interest"], lw=2)
    left.plot(growth, color=colors["real growth"], lw=2)
    right.bar(actual.index, actual, 0.7, color=colors["primary deficit"])
    right.plot(needed, "o-", ms=3.5, lw=1.3, color=NOTEBOOK["ink"])
    notes = {
        "Interest rate and growth": "percent a year; shaded: the interest rate exceeds growth",
        "Primary balance": "% of GDP; above the black line the debt ratio falls",
    }
    for ax, (title, text) in zip((left, right), notes.items()):
        panel_title(ax, NOTEBOOK, title, text)
        ax.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
        ax.set_xlim(rate.index[0] - 0.6, rate.index[-1] + 0.6)
        number_axis(ax)
    figure_headline(
        fig,
        f"The interest rate exceeded nominal growth in {dearer.sum()} of {dearer.size} years",
        f"The primary balance was above its debt-stabilising level in {above.sum()} of "
        f"{above.size} years; general government, {rate.index[0]}{DASH}{rate.index[-1]}",
        key=[
            line_key("Effective interest rate on the debt", colors["interest"]),
            line_key("Nominal GDP growth", colors["real growth"]),
            fill_key("Primary balance", colors["primary deficit"]),
            line_key("Debt-stabilising primary balance", NOTEBOOK["ink"], 1.3, marker="o", ms=3.5),
        ],
    )
    source(fig, ACCOUNTS)
    return fig


def decomposition(yearly: pd.DataFrame):
    """Yearly contributions to the change in the debt ratio (`accounting.debt_decomposition`)."""
    colors, total = component_colors(), yearly.sum()
    others = total["change in debt"] - total["interest"]
    first, last = yearly.index[0], yearly.index[-1]
    fig, ax = plt.subplots(figsize=(11, 5))
    low, high = contributions(ax, yearly.index, yearly, colors, "change in debt", width=0.8)
    ax.set_xlim(first - 0.7, last + 0.7)
    ax.set_ylim(low.min() - 1.5, high.max() + 1.5)  # the full stack of every year
    number_axis(ax, sign=True)
    headline(
        ax,
        f"Interest added {total['interest']:.0f} points to the debt ratio since {first}; all other "
        f"drivers together {'removed' if others < 0 else 'added'} {abs(others):.0f}",
        "Contributions to the annual change in the debt ratio, percentage points of GDP; net "
        f"change in {first}{DASH}{last}: {signed(total['change in debt'])} points",
        key=contribution_key(colors, "Net change"),
    )
    source(fig, ACCOUNTS)
    return fig


def past_choices(paths: pd.DataFrame):
    """Observed debt and its path under other choices of the past, % of GDP, one column for each."""
    names = [
        "Observed",
        "1. Euro dividend saved",
        "2. Lower risk premium",
        "3. Growing like the EU27",
        f"4. No deficits in 2020{DASH}23",
    ]
    colors = dict(zip(names, [NOTEBOOK["ink"], *SERIES]))
    lines = {name: paths[column].dropna() for name, column in zip(names, paths)}
    fig, ax = plt.subplots(figsize=(10, 5))
    for name, line in lines.items():
        observed = name == "Observed"
        ax.plot(line, lw=2.4 if observed else 1.7, color=colors[name], zorder=4 if observed else 3)
    ax.margins(x=0)
    percent_axis(ax)
    last, cuts = paths.index[-1], paths.iloc[-1, 1:] - paths.iloc[-1, 0]
    headline(
        ax,
        f"Each alternative lowers the {last} debt ratio by {-cuts.max():.0f} to {-cuts.min():.0f} "
        "points of GDP"
        if (cuts < 0).all()
        else f"The {last} debt ratio under different assumptions about the past",
        "Debt ratio, % of GDP; each path changes one assumption and keeps the observed data for "
        "the rest",
    )
    label_ends(ax, lines, colors, fmt=lambda v: f"{v:.0f}%")
    source(fig, f"{ACCOUNTS}; accounting replay of the debt identity")
    return fig
