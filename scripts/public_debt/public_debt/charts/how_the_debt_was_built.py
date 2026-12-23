"""Figures of notebook 6, how the debt was built."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from .elements import bar_rows, component_colors, contribution_key, contribution_rows
from .style import (
    DASH,
    DASHED,
    DOTTED,
    NEGATIVE,
    NOTEBOOK,
    SERIES,
    blend,
    figure_headline,
    fill_key,
    headline,
    label_ends,
    note,
    number_axis,
    panel_title,
    percent_axis,
    signed,
    source,
)

IMF = "IMF, Public Finances in Modern History"
SOURCES = f"Sources: European Commission, AMECO, and {IMF}, to 1994; Eurostat from 1995"


def _mark_events(ax) -> None:
    """The end of monetary financing in 1981 and the exit of the lira from the ERM in 1992."""
    events = (
        (1981, -0.5, "right", "1981: Treasury\u2013Bank\nof Italy divorce"),
        (1992, 0.5, "left", "1992: lira leaves\nthe ERM"),
    )
    style = {"va": "top", "fontsize": 8.5, "color": NOTEBOOK["ink2"]}
    for year, shift, side, text in events:
        ax.axvline(year, color=NOTEBOOK["axis"], lw=0.8, ls=DOTTED)
        ax.text(year + shift, 0.98, text, transform=ax.get_xaxis_transform(), ha=side, **style)


def _shade_gap(ax, line: pd.Series, base, above: str, below: str) -> list:
    """Fill between two series, red where `line` exceeds `base` and green elsewhere.

    Returns the colour key.
    """
    red, green = (
        blend(NEGATIVE, NOTEBOOK["surface"], 0.25),
        blend(SERIES[2], NOTEBOOK["surface"], 0.2),
    )
    for where, color in ((line > base, red), (line <= base, green)):
        ax.fill_between(line.index, line, base, where=where, interpolate=True, color=color, lw=0)
    return [fill_key(above, red), fill_key(below, green)]


def debt_since_1861(debt: pd.Series, first: int):
    """Debt ratio since 1861, % of GDP, with the build-up from `first` to 1994 in evidence."""
    last, start = int(debt.index[-1]), first - 1
    peaks = ((1880, 1910), (1915, 1925), (1990, 1996), (2015, last))
    troughs = ((1940, 1950), (1955, 1970), (2000, 2008))
    marks = {int(debt.loc[a:b].idxmax()): 8 for a, b in peaks}
    marks |= {int(debt.loc[a:b].idxmin()): -10 for a, b in troughs}
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.axvspan(first, 1994, color=NOTEBOOK["neutral"], lw=0, zorder=0)
    style = {
        "va": "top",
        "fontsize": 9,
        "color": NOTEBOOK["ink2"],
        "transform": ax.get_xaxis_transform(),
    }
    ax.text(first + 0.7, 0.97, f"{first}{DASH}1994:\nthe build-up", **style)
    ax.plot(debt, color=SERIES[0], lw=2)
    for year, dy in marks.items():
        ring = {"mec": NOTEBOOK["surface"], "mew": 1.8}
        ax.plot([year], [debt[year]], "o", ms=6.5, color=SERIES[0], zorder=6, **ring)
        note(ax, f"{year}\n{debt[year]:.0f}%", (year, debt[year]), dy=dy)
    ax.set_ylim(0, debt.max() * 1.18)
    ax.set_xlim(debt.index[0], last + 4)
    percent_axis(ax)
    headline(
        ax,
        f"Debt rose from {debt[start]:.0f}% of GDP in {start} to {debt[1994]:.0f}% in 1994, in "
        "peacetime",
        "General government gross debt, % of GDP; the labels mark peaks and troughs",
    )
    source(
        fig,
        f"Sources: {IMF} (to 1959); European Commission, AMECO (1960{DASH}1994); Eurostat (from "
        "1995)",
    )
    return fig


def revenue_and_spending(flows: pd.DataFrame, balance: pd.Series):
    """Revenue and primary expenditure, the two columns of `flows`, and the balance, % of GDP."""
    revenue, spending = flows["Revenue"], flows["Primary expenditure"]
    colors = {"Revenue": SERIES[0], "Primary expenditure": NOTEBOOK["ink"]}
    first, surpluses = balance.index[0], balance.index[balance > 0]
    fig, ax = plt.subplots(figsize=(10, 5))
    key = _shade_gap(ax, spending, revenue, "Primary deficit", "Primary surplus")
    for name, color in colors.items():
        ax.plot(flows[name], color=color, lw=2)
    ax.margins(x=0)
    percent_axis(ax)
    headline(
        ax,
        f"Primary spending exceeded revenue in every year from {first} to {surpluses[0] - 1}"
        if len(surpluses) and surpluses[0] > first + 1
        else f"Primary deficits in {(balance < 0).sum()} of the {balance.size} years since {first}",
        "General government revenue and primary expenditure (excluding interest), % of GDP",
        key=key,
    )
    label_ends(ax, dict(flows.items()), colors, fmt=lambda v: f"{v:.0f}%")
    source(fig, f"Source: {IMF}; ratios to 1994 on the AMECO GDP basis")
    return fig


def contributions_by_era(table: pd.DataFrame):
    """Contributions to the change in the debt ratio by era (`history.era_contributions`)."""
    build = table.loc[["1968-1980", "1981-1991"], "primary deficit"].sum()
    fig, ax = plt.subplots(figsize=(10, 5.2))
    contribution_rows(ax, table)
    headline(
        ax,
        f"Primary deficits added {build:.0f} points of GDP to the debt in 1968{DASH}1991",
        "Contributions to the change in the debt ratio by era, percentage points of GDP",
        key=contribution_key(component_colors(), "Net change"),
    )
    source(fig, SOURCES)
    return fig


def cumulative_contributions(table: pd.DataFrame):
    """Running sum of the contributions to the change in the debt ratio, points of GDP."""
    names = {
        "interest": "Interest",
        "stock-flow adjustment": "Stock-flow adjustment",
        "change in debt": "Change in debt",
        "primary deficit": "Primary deficit",
        "real growth": "Real growth",
        "inflation": "Inflation",
    }
    colors = {names[k]: color for k, color in component_colors().items()}
    colors["Change in debt"] = NOTEBOOK["ink"]
    start, end, peak = table.index[0], table.iloc[-1], int(table["primary deficit"].idxmax())
    lines = {name: table[column] for column, name in names.items()}
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for name, line in lines.items():
        total = name == "Change in debt"
        ax.plot(line, color=colors[name], lw=2.6 if total else 1.8, zorder=4 if total else 3)
    ax.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
    ax.margins(x=0)
    number_axis(ax, sign=True)
    headline(
        ax,
        f"Interest added {end['interest']:.0f} points of GDP to the debt ratio since {start}; "
        f"inflation removed {-end['inflation']:.0f}",
        f"Cumulative contributions to the change in the debt ratio since {start}, points of GDP; "
        f"primary deficits had added {table.loc[peak, 'primary deficit']:.0f} by {peak}",
    )
    label_ends(ax, lines, colors, fmt=lambda v: signed(v, 0))
    source(fig, SOURCES)
    return fig


def interest_growth_differential(gap: pd.Series, by_era: pd.Series, events: bool = True):
    """Interest rate on the debt less growth, percentage points, by year and on average by era."""
    early, crisis = by_era["1968-1980"], by_era["1992-1994"]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    above, below = (
        "Interest rate above growth: the debt ratio rises",
        "Interest rate below growth: it falls",
    )
    key = _shade_gap(ax, gap, 0, above, below)
    ax.plot(gap, color=NOTEBOOK["ink"], lw=1.8)
    ax.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
    if events:
        _mark_events(ax)
    ax.margins(x=0)
    ax.set_ylim(gap.min() * 1.1, gap.max() * 1.5)
    number_axis(ax, sign=True)
    headline(
        ax,
        f"The interest rate was {abs(early):.0f} points below growth in 1968{DASH}80 and "
        f"{crisis:.0f} above it in 1992{DASH}94"
        if early < 0 < crisis
        else "The interest rate on the debt compared with nominal growth",
        "Interest\u2013growth differential, (i \u2212 g) / (1 + g), percentage points: how fast "
        "the debt ratio grows with a balanced primary budget",
        key=key,
    )
    source(fig, SOURCES)
    return fig


def stabilising_balance(balance: pd.DataFrame, longest: pd.Series, events: bool = True):
    """Primary balance and the level that stabilises the debt, % of GDP.

    `balance` comes from `accounting.primary_balance_gap`.

    `longest` is the longest run of years below that level, a row of `history.runs`.
    """
    short = balance["gap"] < 0
    lines = {
        "Actual": balance["primary balance"],
        "Debt-stabilising": balance["debt-stabilising primary balance"],
    }
    colors = {"Actual": component_colors()["primary deficit"], "Debt-stabilising": NOTEBOOK["ink"]}
    fig, ax = plt.subplots(figsize=(10, 5))
    texts = ("Shortfall: the debt ratio rises", "Margin: the debt ratio falls")
    key = _shade_gap(ax, lines["Debt-stabilising"], lines["Actual"], *texts)
    ax.plot(lines["Debt-stabilising"], color=colors["Debt-stabilising"], lw=1.6, ls=DASHED)
    ax.plot(lines["Actual"], color=colors["Actual"], lw=2)
    ax.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
    if events:
        _mark_events(ax)
    ax.margins(x=0)
    number_axis(ax, sign=True)
    when = f"every year from {longest['from']} to {longest['to']}"
    headline(
        ax,
        "The primary balance was below its debt-stabilising level "
        + (when if longest["years"] >= 5 else f"in {short.sum()} of {short.size} years"),
        "Actual primary balance and the level that keeps the debt ratio constant, % of GDP; before "
        "stock-flow adjustments",
        key=key,
    )
    label_ends(ax, lines, colors, fmt=lambda v: f"{signed(v)}%")
    source(fig, SOURCES)
    return fig


def counterfactuals(paths: pd.DataFrame):
    """Observed debt and its replays with one component changed, % of GDP, one column for each.

    After 1994 the replays move like the observed ratio (`accounting.carry_forward`).
    """
    names = (
        "Observed",
        "Peers\u2019 median primary balance",
        "No primary deficits",
        "No stock-flow adjustment",
    )
    colors = dict(zip(names, (NOTEBOOK["ink"], *SERIES)))
    paths = paths.set_axis(names, axis=1)
    start, last = paths.index[0], paths.index[-1]
    actual, at_peers = paths.loc[1994].iloc[:2]
    fig, ax = plt.subplots(figsize=(10, 5.4))
    ax.axvspan(1994, last, color=NOTEBOOK["neutral"], lw=0, zorder=0)
    style = {
        "va": "top",
        "fontsize": 9,
        "color": NOTEBOOK["ink2"],
        "transform": ax.get_xaxis_transform(),
    }
    ax.text(1994.8, 0.97, "After 1994 each path\nmoves like the observed ratio", **style)
    for name, color in colors.items():
        width, ls = (2.6, "-") if name == "Observed" else (1.8, DASHED)
        ax.plot(paths.loc[:1994, name], color=color, lw=width)
        ax.plot(paths.loc[1994:, name], color=color, lw=width, ls=ls)
    ax.margins(x=0)
    ax.set_ylim(min(0, paths.min().min() * 1.1), paths.max().max() * 1.12)
    percent_axis(ax)
    headline(
        ax,
        f"At the peers\u2019 median primary balance the 1994 debt ratio would be {at_peers:.0f}%, "
        f"not {actual:.0f}%"
        if actual - at_peers > 1
        else f"The debt ratio under other assumptions about {start + 1}{DASH}1994",
        f"Debt ratio replayed from {start}, % of GDP; each path changes one component",
    )
    label_ends(ax, dict(paths.items()), colors, fmt=lambda v: f"{v:.0f}%")
    source(fig, f"Sources: European Commission, AMECO; {IMF} (primary balances)")
    return fig


def peer_balances(ranking: pd.DataFrame, window: tuple):
    """Primary balances by country, points of GDP (`history.cumulative_primary_balance`)."""
    grey, surface = NOTEBOOK["residual"], NOTEBOOK["surface"]
    balance, changed = (
        ranking["cumulative primary balance"],
        ranking["coverage change"].astype(bool),
    )
    fill = [surface if c else SERIES[0] if name == "Italy" else grey for name, c in changed.items()]
    first = ranking.index[~changed][0]
    span = f"{window[0]}{DASH}{window[1]}"
    fig, ax = plt.subplots(figsize=(10, 6))
    edge = {"edgecolor": [grey if c else "none" for c in changed], "linewidth": 1.2}
    bar_rows(ax, balance, [signed(v, 0) for v in balance], fill, dx=6, **edge)
    ax.set_xlim(balance.min() * 1.12, max(balance.max(), 0) * 1.15)
    ax.set_ylim(-0.6, len(balance) - 0.4)
    for label in ax.get_yticklabels():
        label.set_fontweight("bold" if label.get_text() == "Italy" else "normal")
    headline(
        ax,
        "Italy ran the largest cumulative primary deficit among comparable peers"
        if first == "Italy"
        else f"Italy\u2019s cumulative primary balance in {span}: {signed(balance['Italy'], 0)} "
        "points",
        f"Sum of the annual primary balances of {span}, points of GDP",
        key=[
            fill_key("Italy", SERIES[0]),
            fill_key("Comparable countries", grey),
            fill_key(
                f"Perimeter changed after {window[0]}: not comparable",
                surface,
                edgecolor=grey,
                lw=1.2,
            ),
        ],
    )
    source(fig, f"Source: {IMF}")
    return fig


def below_the_line(table: pd.DataFrame):
    """Transactions that change the debt outside the deficit, by instrument, EUR billion a year."""
    first, last, paid = (
        table.index[0],
        table.index[-1],
        table["Financial derivatives"].loc[2008:].sum(),
    )
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True, sharey=True)
    for ax, name in zip(axes.flat, table):
        before, after = table.loc[:2007, name].sum(), table.loc[2008:, name].sum()
        text = f"{signed(before, 0)} billion in 1995{DASH}2007, {signed(after, 0)} since 2008"
        panel_title(ax, NOTEBOOK, name, text)
        ax.bar(table.index, table[name], 0.72, color=SERIES[0])
        ax.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
        number_axis(ax, sign=True)
    axes[0, 0].set_xlim(first - 0.6, last + 0.6)
    figure_headline(
        fig,
        f"Net payments on derivatives came to EUR {paid:.0f} billion in 2008{DASH}{last}"
        if paid > 0
        else "Financial transactions that change the debt outside the deficit",
        "Net transactions by instrument, EUR billion a year; above zero the debt rises more than "
        "the deficit",
    )
    source(
        fig,
        "Source: Eurostat, financial transactions of general government (nasa_10_f_tr), "
        "consolidated",
    )
    return fig
