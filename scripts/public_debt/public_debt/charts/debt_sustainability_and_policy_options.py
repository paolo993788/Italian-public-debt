"""Figures of notebook 4, debt sustainability and policy options."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from .elements import bar_rows
from .style import (
    DOTTED,
    NOTEBOOK,
    SERIES,
    blend,
    figure_headline,
    fill_key,
    headline,
    label_ends,
    line_key,
    note,
    panel_title,
    percent_axis,
    source,
)

DATA = "Source: Eurostat, gov_10dd_edpt1, nama_10_gdp and irt_lt_mcby_a"
RING = {"mec": NOTEBOOK["surface"], "mew": 1.8}

# --------------------------------------------------------------------------- fan chart


def _bands(t: dict) -> tuple:
    """Colours of the outer and inner band of a fan; the inner one is drawn over the outer one."""
    outer, inner = t["band"]
    opacities = (outer, 1 - (1 - outer) * (1 - inner))
    return tuple(blend(t["series"][0], t["surface"], alpha) for alpha in opacities)


def fan(
    ax, percentiles: pd.DataFrame, start_year: int, start: float, t: dict = NOTEBOOK
) -> pd.DataFrame:
    """Median and bands with half and 90% of the paths, opening from the last observation.

    The observation is `start` in `start_year`, and its level a dotted line. `percentiles` has the
    years as index and the columns p5, p25, p50, p75 and p95; returns it with the first point added.
    """
    first = pd.DataFrame(start, index=[start_year], columns=percentiles.columns)
    p = pd.concat([first, percentiles])
    outer, inner = _bands(t)
    ax.fill_between(p.index, p["p5"], p["p95"], color=outer, lw=0, zorder=1)
    ax.fill_between(p.index, p["p25"], p["p75"], color=inner, lw=0, zorder=2)
    ax.axhline(start, color=t["ink2"], lw=1.0, ls=DOTTED, zorder=3)
    ax.plot(p.index, p["p50"], color=t["series"][0], lw=2.4, zorder=4)
    return p


def fan_key(start_year: int, t: dict = NOTEBOOK) -> list:
    """Colour key of `fan`."""
    outer, inner = _bands(t)
    return [
        line_key("Median", t["series"][0], 2.4),
        fill_key("Half of the paths", inner, edgecolor="none"),
        fill_key("90% of the paths", outer, edgecolor="none"),
        line_key(f"Debt in {start_year}", t["ink2"], 1.0, ls=DOTTED),
    ]


# --------------------------------------------------------------------------- figures


def scenarios(observed: pd.Series, projections: pd.DataFrame):
    """Observed debt and its projection in each scenario, % of GDP."""
    colors = dict(zip(projections, SERIES))
    last, now, end = observed.index[-1], observed.iloc[-1], projections.iloc[-1]
    lines = {name: pd.concat([observed.iloc[-1:], projections[name]]) for name in projections}
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.axvspan(last, projections.index[-1], color=NOTEBOOK["neutral"], lw=0, zorder=0)
    ax.plot(observed, color=NOTEBOOK["ink"], lw=2.4)
    for name, line in lines.items():
        ax.plot(line, color=colors[name], lw=2.4 if name == "No policy change" else 1.7)
    ax.plot([last], [now], "o", ms=6.5, color=NOTEBOOK["ink"], zorder=6, **RING)
    note(ax, f"{last}: {now:.1f}%", (last, now), dy=10, va="baseline")
    ax.margins(x=0)
    ax.set_xticks(range(observed.index[0], projections.index[-1] + 1, 5))
    percent_axis(ax)
    headline(
        ax,
        f"Debt in {projections.index[-1]}: {end['No policy change']:.0f}% of GDP with no policy "
        f"change, {end['Seven-year plan']:.0f}% with the seven-year plan",
        f"General government debt, % of GDP: observed to {last}, then deterministic scenarios "
        "(shaded)",
    )
    label_ends(ax, lines, colors, fmt=lambda v: f"{v:.0f}%")
    source(fig, f"{DATA}; projections of the debt identity")
    return fig


def fan_charts(simulations: dict, start_year: int, start: float, n_paths: int, seed: int):
    """Simulated debt (`Baseline.simulate`) without and with a plan, % of GDP."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    medians, risks = [], []
    for ax, (name, simulated) in zip(axes, simulations.items()):
        p = fan(ax, 100 * simulated["percentiles"], start_year, start)
        medians.append(p["p50"])
        risks.append(simulated["prob_higher_than_start"].iloc[-1])
        panel_title(
            ax, NOTEBOOK, name, f"{risks[-1]:.0%} of paths end above the {start_year} level"
        )
        ax.margins(x=0)
        ax.set_xticks(range(start_year, p.index[-1] + 1, 2))
    percent_axis(axes[0])
    figure_headline(
        fig,
        f"The seven-year plan {'cuts' if risks[1] < risks[0] else 'raises'} the risk of higher "
        f"debt in {p.index[-1]} from {risks[0]:.0%} to {risks[1]:.0%}",
        f"Debt, % of GDP: {n_paths:,} simulated paths with shocks to growth, inflation and "
        "interest rates",
        key=fan_key(start_year),
    )
    for ax, median in zip(axes, medians):
        label_ends(ax, {"Median": median}, {"Median": SERIES[0]}, fmt=lambda v: f"{v:.0f}%")
    source(fig, f"{DATA}; simulation with seed {seed}")
    return fig


def adjustment_size(
    risk: pd.DataFrame, required: pd.Series, ceiling: float, years: tuple, n_paths: int, seed: int
):
    """Risk of a higher debt by annual step of a plan, for plans of 4 and 7 years, everything in %.

    `risk` has the steps as index and the lengths of the plans as columns, `required` the step at
    which each plan meets the `ceiling`, and `years` are the first and the last of the comparison.
    """
    names, colors = {4: "Four-year plan", 7: "Seven-year plan"}, {4: NOTEBOOK["ink2"], 7: SERIES[4]}
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.axhline(ceiling, color=NOTEBOOK["ink2"], lw=1.0, ls=DOTTED)
    for length, side in ((4, 1), (7, -1)):
        step = required[length]
        ax.plot(risk[length], color=colors[length], lw=2)
        if 0 < step <= risk.index[-1]:  # the curve crosses the ceiling
            ax.plot([step], [ceiling], "o", ms=6.5, color=colors[length], zorder=6, **RING)
            note(ax, f"{step:.2f}", (step, ceiling), dx=6 * side, dy=6 * side)
    ax.margins(x=0)
    ax.set_ylim(bottom=0)
    percent_axis(ax)
    ax.set_xlabel("annual improvement of the primary balance, points of GDP", loc="left")
    headline(
        ax,
        f"Seven annual steps of {required[7]:.2f} points of GDP bring the risk of higher debt to "
        f"{ceiling:.0f}%"
        if required[7] > 0
        else f"The risk of higher debt is below {ceiling:.0f}% with no adjustment",
        f"Probability that debt in {years[1]} exceeds its {years[0]} level, by size and length of "
        f"the plan; dots: exact step for {ceiling:.0f}%",
    )
    lines = {names[length]: risk[length] for length in names}
    label_ends(ax, lines, {names[k]: colors[k] for k in names}, fmt=lambda v: f"{v:.0f}%")
    source(fig, f"Source: Eurostat; {n_paths:,} simulated paths with seed {seed}")
    return fig


def policy_levers(cut: pd.Series, risk: pd.Series, years: tuple, n_paths: int, seed: int):
    """Debt cut by each measure, points of GDP, with the risk of a higher debt (a probability).

    `risk` has one row more than `cut`: that of no policy change.
    """
    labels = [f"{value:.1f} points; risk {risk[name]:.0%}" for name, value in cut.items()]
    colors = [NOTEBOOK["ink"] if name == "package" else SERIES[0] for name in cut.index]
    fig, ax = plt.subplots(figsize=(10, 3.9))
    names = [name[0].upper() + name[1:] for name in cut.index]
    bar_rows(ax, cut.set_axis(names), labels, colors, height=0.6, dx=6)
    ax.set_xlim(min(cut.min(), 0), 1.25 * cut.max())
    headline(
        ax,
        f"The four measures together cut debt in {years[1]} by {cut['package']:.0f} points of GDP",
        f"Reduction in the {years[1]} debt ratio from no policy change, points of GDP, and risk "
        f"that debt exceeds its {years[0]} level (no policy change: "
        f"{risk.drop(cut.index).iloc[0]:.0%})",
    )
    source(fig, f"Source: Eurostat; {n_paths:,} simulated paths with seed {seed}")
    return fig
