"""Figures of notebook 5, fiscal space and sovereign spreads."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .style import (
    DASH,
    DASHED,
    DOTTED,
    MINUS,
    NOTEBOOK,
    SERIES,
    blend,
    dot_key,
    figure_headline,
    fill_key,
    headline,
    label_ends,
    line_key,
    note,
    number_axis,
    panel_title,
    percent_axis,
    row_axis,
    signed,
    source,
)

ESTIMATES = "Source: Eurostat, gov_10dd_edpt1 and nama_10_gdp; panel estimates of section 2"
EVENTS = {2012: "Euro-area crisis", 2018: "Budget dispute"}  # years labelled in the spread charts

# --------------------------------------------------------------------------- sovereign spread


def spread_parts(ax, frame: pd.DataFrame, t: dict = NOTEBOOK, events: bool = True) -> None:
    """Spread, its part explained by fundamentals and the rest (`fiscal_space.fundamental_spread`).

    `events` labels the two episodes of `EVENTS`: switch it off when the data are synthetic.
    """
    ax.bar(frame.index, frame["residual"], 0.62, color=t["series"][1], zorder=2)
    ax.axhline(0, color=t["axis"], lw=1, zorder=1)
    ax.plot(frame.index, frame["fundamental"], color=t["ink2"], lw=1.7, ls=DASHED, zorder=3)
    ax.plot(frame.index, frame["actual"], color=t["series"][0], lw=2.6, zorder=4)
    for year in frame.index.intersection(list(EVENTS)) if events else ():
        note(ax, EVENTS[year], (year, frame.loc[year, ["actual", "fundamental"]].max()), dy=9, t=t)


def spread_key(t: dict = NOTEBOOK) -> list:
    """Colour key of `spread_parts`."""
    return [
        line_key(f"BTP{DASH}Bund spread", t["series"][0], 2.6),
        line_key("Explained by fundamentals", t["ink2"], 1.7, ls=DASHED),
        fill_key("Not explained by fundamentals", t["series"][1], edgecolor="none"),
    ]


# --------------------------------------------------------------------------- figures


def panel(data: pd.DataFrame, summary: pd.DataFrame):
    """Debt and primary balance of every country, % of GDP, with three of them in evidence.

    `summary` has the first and the last debt and the mean primary balance of each country, in %.
    """
    shown = {
        "IT": ("Italy", SERIES[0], 2.4),
        "EL": ("Greece", SERIES[1], 1.6),
        "DE": ("Germany", SERIES[2], 1.6),
    }
    others = blend(NOTEBOOK["axis"], NOTEBOOK["surface"], 0.5)  # grey context
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    titles = {"debt": "General government debt", "primary_balance": "Primary balance"}
    for ax, (column, title) in zip(axes, titles.items()):
        panel_title(ax, NOTEBOOK, title, "% of GDP")
        for geo, g in data.groupby("geo"):
            _, color, width = shown.get(geo, ("", others, 0.9))
            ax.plot(
                g["year"], 100 * g[column], color=color, lw=width, zorder=3 if geo in shown else 1
            )
        ax.margins(x=0)
        number_axis(ax)
    axes[1].axhline(0, color=NOTEBOOK["axis"], lw=0.8)
    first, last, balance = summary.loc["IT", ["debt_1995", "debt_2025", "mean_primary_balance"]]
    beaten = int((summary["mean_primary_balance"].drop("IT") < balance).sum())
    despite = " despite primary surpluses" if balance > 0 and last > first else ""
    key = [line_key(name, color, width) for name, color, width in shown.values()]
    figure_headline(
        fig,
        f"Italy\u2019s debt went from {first:.0f}% to {last:.0f}% of GDP{despite}",
        f"Its primary balance averaged {signed(balance)}% of GDP in "
        f"{data['year'].min()}{DASH}{data['year'].max()}, above {beaten} of the other "
        f"{len(summary) - 1} countries",
        key=[*key, line_key(f"Other {len(summary) - len(shown)} countries", others, 0.9)],
    )
    source(fig, "Source: Eurostat, gov_10dd_edpt1")
    return fig


def _needed_balances(
    ax, needed: pd.DataFrame, limits: pd.Series, growth: float, now: float
) -> dict:
    """Balance that stabilises the debt at each interest rate, with a mark at the limits above
    `now`.

    Returns the lines by name.
    """
    ink, ring = NOTEBOOK["ink"], {"mec": NOTEBOOK["surface"], "mew": 1.8}
    lines = {}
    for rate in needed:
        name = f"r {MINUS} g = {100 * (rate - growth):.1f}"
        lines[name] = pd.Series(100 * needed[rate].to_numpy(), index=100 * needed.index)
        ax.plot(lines[name], color=ink, lw=1.2)
        if np.isfinite(limits[rate]) and limits[rate] > now:  # where the reaction stops covering it
            x, y = 100 * limits[rate], 100 * (rate - growth) / (1 + growth) * limits[rate]
            ax.plot([x], [y], "o", ms=7, color=ink, zorder=6, **ring)
            style = {"va": "baseline", "color": ink, "zorder": 6}
            note(ax, f"limit {x:.0f}%", (x, y), dx=7, dy=5, **style)
    return lines


def debt_limit(
    italy: pd.DataFrame,
    reactions: pd.DataFrame,
    needed: pd.DataFrame,
    limits: pd.DataFrame,
    growth: float,
    btp: float,
):
    """Reaction of Italy's primary balance to debt and the balance that stabilises the debt.

    The two estimates of the reaction, `baseline` and `with Greece`, are the columns of `reactions`
    and the rows of `limits`, the debt limits. The interest rates are the columns of `needed` and of
    `limits`; `btp` is the one of the title. Everything is in fractions of GDP and decimals.
    """
    now = italy["debt"].dropna()
    year, now = now.index[-1], now.iloc[-1]
    blue, rust, ink = SERIES[0], SERIES[1], NOTEBOOK["ink"]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.axhline(0, color=NOTEBOOK["axis"], lw=0.8)
    ax.axvline(100 * now, color=NOTEBOOK["ink2"], lw=1.0, ls=DOTTED)
    debt = 100 * reactions.index
    ax.plot(debt, 100 * reactions["baseline"], color=blue, lw=2.4, zorder=3)
    ax.plot(debt, 100 * reactions["with Greece"], color=blue, lw=1.6, ls=DASHED, zorder=3)
    ring = {"edgecolors": NOTEBOOK["surface"], "linewidths": 1}
    observed = (100 * italy["debt_lag"], 100 * italy["primary_balance"])
    ax.scatter(*observed, s=26, color=rust, zorder=4, **ring)
    lines = _needed_balances(ax, needed, limits.loc["baseline"], growth, now)
    side = -1 if 100 * now > debt.to_numpy().mean() else 1  # the label stays inside the plot
    note(ax, f"debt in {year}: {100 * now:.0f}%", (100 * now, -8), dx=5 * side, dy=6, va="baseline")
    ax.margins(x=0)
    ax.set_ylim(-8, 8)
    percent_axis(ax, "x")
    number_axis(ax, sign=True)
    ax.set_xlabel("debt at the end of the previous year, % of GDP", loc="left")
    base, greece = limits[btp]
    since = f"{int(italy['debt_lag'].first_valid_index())}{DASH}{italy.index[-1]}"
    headline(
        ax,
        f"Italy\u2019s estimated debt limit is {100 * base:.0f}% of GDP, "
        f"{100 * abs(base - now):.0f} points {'above' if base > now else 'below'} its current debt"
        if np.isfinite([base, greece]).all()
        else "The baseline reaction function has no finite debt limit",
        "Primary balance, % of GDP. Debt is stable where Italy\u2019s reaction meets the balance "
        f"needed; at the BTP yield of {100 * btp:.1f}%\n"
        f"(r {MINUS} g = {100 * (btp - growth):.1f} points) the limit is {100 * base:.0f}%, or "
        f"{100 * greece:.0f}% with Greece in the panel",
        key=[
            line_key("Italy\u2019s reaction to debt", blue, 2.4),
            line_key("the same, with Greece in the panel", blue, 1.6, ls=DASHED),
            line_key("Balance needed", ink, 1.2),
            dot_key(f"Observed, {since}", rust, 5.5),
        ],
    )
    label_ends(ax, lines, dict.fromkeys(lines, ink))
    source(fig, ESTIMATES)
    return fig


def debt_limit_uncertainty(
    draws: pd.DataFrame, now: float, growth: float, btp: float, n_draws: int
):
    """Median and 90% interval of the debt limit by estimate and interest rate (index), % of GDP."""
    colors, rates = {"baseline": SERIES[0], "with Greece": SERIES[1]}, draws.index.unique(1)
    names = [f"r {MINUS} g = {100 * (r - growth):.1f}\n(r = {100 * r:.1f}%)" for r in rates]
    fig, ax = plt.subplots(figsize=(10, 4))
    rows = row_axis(ax, names)
    for (estimate, color), shift in zip(colors.items(), (0.14, -0.14)):
        table, height = draws.loc[estimate], rows + shift
        shade = blend(color, NOTEBOOK["surface"], 0.45)
        ax.hlines(height, table["5%"], table["95%"], color=shade, lw=7)
        ax.plot(table["median"], height, "o", ms=8, color=color, mec=NOTEBOOK["surface"], mew=1.5)
        for y, median in zip(height, table["median"]):
            note(ax, f"{median:.0f}%", (median, y), dy=7 if shift > 0 else -7)
    ax.axvline(now, color=NOTEBOOK["ink2"], lw=1.0, ls=DOTTED)
    ax.set_ylim(-0.6, len(rates) - 0.4)
    ax.set_xlim(0, 305)
    percent_axis(ax, "x")
    at_btp = draws.loc[("baseline", btp)]
    labels = ("Baseline: 12 countries without Greece", "With Greece")
    key = [line_key(label, c, 3, marker="o", ms=7) for label, c in zip(labels, colors.values())]
    headline(
        ax,
        "At the BTP yield the 90% interval of the debt limit is "
        f"{at_btp['5%']:.0f}{DASH}{at_btp['95%']:.0f}% of GDP",
        f"Italy\u2019s debt limit, % of GDP: median and 90% interval of {n_draws:,} draws of the "
        "coefficients; values above 300% are shown at 300%",
        key=[*key, line_key(f"Current debt, {now:.0f}%", NOTEBOOK["ink2"], 1.0, ls=DOTTED)],
    )
    source(fig, ESTIMATES)
    return fig


def btp_bund_spread(parts: pd.DataFrame, events: bool = True):
    """BTP-Bund spread and the part explained by fundamentals, percentage points."""
    residual = parts["residual"].dropna()
    crises = all(residual.get(year, 0) > 0 for year in EVENTS)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    spread_parts(ax, parts, events=events)
    ax.set_xlim(parts.index[0] - 0.6, parts.index[-1] + 0.6)
    number_axis(ax)
    headline(
        ax,
        "Italy\u2019s spread exceeded fundamentals in 2012 and 2018 and is below them now"
        if crises and residual.iloc[-1] < 0
        else f"The BTP{DASH}Bund spread and the part explained by fundamentals",
        f"10-year spread over the Bund, percentage points; the gap was {signed(residual.max(), 2)} "
        f"in {residual.idxmax()} and {signed(residual.iloc[-1], 2)} in {residual.index[-1]}",
        key=spread_key(),
    )
    ends = {"Spread": parts["actual"], "Explained": parts["fundamental"]}
    colors = {"Spread": SERIES[0], "Explained": NOTEBOOK["ink2"]}
    label_ends(ax, ends, colors, fmt=lambda v: f"{v:.1f}")
    source(
        fig,
        "Source: Eurostat, irt_lt_mcby_a, gov_10dd_edpt1 and nama_10_gdp; panel of nine euro-area "
        "countries",
    )
    return fig
