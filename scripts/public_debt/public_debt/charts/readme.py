"""Charts of the README, from the same data, models and seeds as the notebooks.

    python -m public_debt.charts.readme                  # all of them, in docs/figures/
    python -m public_debt.charts.readme --only debt_ratio --out outputs/figures
    python -m public_debt.charts.readme --synthetic      # offline check on random data

Each figure is saved in a light and a dark variant; the README selects one with <picture>.
"""

from __future__ import annotations

import argparse
from functools import cached_property
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .. import accounting, data, dsa, fiscal_space, history
from ..notebook import PLACEHOLDER
from .debt_and_growth_since_1861 import SOURCES as LONG_RUN
from .debt_and_growth_since_1861 import debt_falls, debt_falls_key
from .debt_sustainability_and_policy_options import fan, fan_key
from .elements import bar_rows, component_colors, contribution_key, contribution_rows
from .fiscal_space_and_sovereign_spreads import spread_key, spread_parts
from .style import (
    DASH,
    DASHED,
    DOTTED,
    canvas,
    compose,
    direct_labels,
    fill_key,
    gutter,
    line_key,
    note,
    number_axis,
    panel_title,
    percent_axis,
    render,
    signed,
)

TIMES = "zero once twice three four five six seven eight nine ten".split()
FUNCTIONS = {
    "GF1002": "Old-age pensions",
    "GF0107": "Interest",
    "GF1003": "Survivors\u2019 pensions",
    "GF03": "Public order and safety",
    "GF02": "Defence",
    "GF04": "Economic affairs",
    "GF1005": "Unemployment",
    "GF1004": "Family and children",
    "GF07": "Health",
    "GF09": "Education",
    "GF1001": "Sickness and disability",
}


class Inputs:
    """Data and results that the figures need, computed once and only if a figure asks for them."""

    def __init__(self, official: bool = True, n_paths: int = 100_000):
        self.official, self.n_paths = official, n_paths
        self.data = data if official else data.synthetic

    def source(self, text: str) -> str:
        """The source of a figure, or a warning if the data are synthetic."""
        return text if self.official else PLACEHOLDER

    @cached_property
    def italy(self) -> pd.DataFrame:
        """Fiscal data of Italy."""
        return self.data.fiscal_dataset("IT")

    @cached_property
    def eu27(self) -> pd.DataFrame:
        """Fiscal data of the EU27."""
        return self.data.fiscal_dataset("EU27_2020")

    @cached_property
    def since_1861(self) -> pd.DataFrame:
        """Fiscal data of Italy since Unification."""
        return history.since_unification(self.data.historical_series(), self.italy)

    @cached_property
    def baseline(self) -> dsa.Baseline:
        """Starting point of the projections of notebook 4."""
        return dsa.Baseline.from_data(self.italy, self.data.bond_yields(("IT", "DE")))

    @cached_property
    def spread_model(self) -> dict:
        """Regression of notebook 5, with a slope of the debt that changes in 2009."""
        panel = fiscal_space.prepare(self.data.panel_dataset(fiscal_space.ADVANCED_EU))
        return fiscal_space.spread_regression(panel)


def _times(n: int) -> str:
    return TIMES[n] + (" times" if n > 2 or n == 0 else "")


def debt_since_1861(t: dict, d: Inputs):
    """Debt since Unification and its falls, as in notebook 7."""
    debt = d.since_1861["debt"]
    falls = history.phases(debt).query("change < 0")
    drivers = history.fall_drivers(history.phase_contributions(d.since_1861, falls))
    first, last, surplus = debt.index[0], debt.index[-1], (drivers == "primary deficit").sum()
    fig, ax = canvas(5.6)
    debt_falls(ax, debt, falls, drivers, t)
    ax.set_xlim(first - 1, last + 1)
    ax.set_xticks(range(first + (-first) % 20, last + 1, 20))
    ax.set_ylim(0, max(195, 122 * debt.max()))
    ax.set_yticks([0, 40, 80, 120, 160])
    percent_axis(ax)
    label = f"{100 * debt.iloc[-1]:.1f}% in {last}"
    compose(
        fig,
        ax,
        t,
        f"Italy\u2019s debt fell sharply {_times(len(falls))} since {first}, but only "
        f"{_times(surplus)} through budget surpluses"
        if 0 < surplus < len(falls) <= 10
        else f"Italy\u2019s public debt since {first}",
        "General government gross debt, % of GDP. Bands mark the falls of at least 15 points, with "
        "the points of GDP lost,\n"
        "in the colour of what lowered the ratio most",
        d.source(f"{LONG_RUN}; method in notebook 7"),
        key=debt_falls_key(drivers, t),
        gutter=gutter(fig, [label]),
    )
    direct_labels(ax, t, [(last, 100 * float(debt.iloc[-1]), label, t["ink"])])
    return fig


def debt_ratio(t: dict, d: Inputs):
    """Debt of Italy and of the EU27, with the projection of the IMF if it is available."""
    italy, eu27 = 100 * d.italy["debt"], 100 * d.eu27["debt"]
    blue, rust = t["series"][:2]
    first, last = int(italy.index[0]), int(italy.index[-1])
    projection = d.data.debt_projection(last).loc[: last + 5]
    end = int(projection.index[-1]) if len(projection) > 1 else last
    ring = {"mec": t["surface"], "zorder": 6}
    fig, ax = canvas(5.3)
    if end > last:
        ax.axvspan(last, end + 0.6, color=t["neutral"], lw=0, zorder=0)
        top = {"xycoords": ("data", "axes fraction"), "fontsize": 8.5, "color": t["muted"]}
        note(ax, "IMF projection", (last, 1), dx=6, dy=-3, **top)
        ax.plot(projection, color=blue, lw=2.0, ls=DASHED, zorder=3)
    ax.axhline(60, color=t["muted"], lw=0.9, ls=DOTTED, zorder=1)
    note(ax, "60% reference value", (first, 60), dy=-4, ha="left", fontsize=8.5, color=t["muted"])
    ax.plot(eu27, color=rust, lw=2.2, zorder=4)
    ax.plot(italy, color=blue, lw=2.6, zorder=5)
    for year, dy in ((int(italy.idxmax()), 9), (int(italy.loc[:2010].idxmin()), -11)):
        ax.plot([year], [italy[year]], "o", ms=5.5, color=blue, mew=1.6, **ring)
        note(ax, f"{year}: {italy[year]:.1f}%", (year, italy[year]), dy=dy, t=t)
    ax.set_xlim(first - 0.6, end + 0.6)
    ax.set_xticks(range(first + (-first) % 5, end + 1, 5))
    ax.set_ylim(0, 175)
    ax.set_yticks([0, 40, 80, 120, 160])
    percent_axis(ax)
    key = [line_key("Italy", blue, 2.6), line_key("EU27", rust, 2.2)]
    peers = (int(eu27.index[-1]), float(eu27.iloc[-1]), f"EU27 {eu27.iloc[-1]:.1f}%", rust)
    if end > last:
        key.append(line_key("Italy, IMF projection", blue, 2.0, ls=DASHED))
        final = float(projection.iloc[-1])
        labels, margin = [(end, final, f"{final:.1f}% in {end}", blue), peers], 1
    else:
        labels, margin = (
            [(last, float(italy.iloc[-1]), f"Italy {italy.iloc[-1]:.1f}%", blue), peers],
            2,
        )
    gap = italy.iloc[-1] - eu27.iloc[-1]
    trend = "back on the rise" if italy.iloc[-1] > italy.iloc[-2] else "falling"
    compose(
        fig,
        ax,
        t,
        f"Italy\u2019s public debt is {trend}, {abs(gap):.0f} points of GDP "
        f"{'above' if gap > 0 else 'below'} the EU27",
        "General government gross debt, % of GDP (excessive deficit procedure definition)",
        d.source("Source: Eurostat (gov_10dd_edpt1); IMF World Economic Outlook (projection)"),
        key=key,
        gutter=gutter(fig, [text for _, _, text, _ in labels[:margin]]),
    )
    direct_labels(ax, t, labels)
    if end > last:  # last observation, above the start of the projection
        ax.plot([last], [italy.iloc[-1]], "o", ms=6.5, color=blue, mew=1.8, **ring)
        note(ax, f"{last}: {italy.iloc[-1]:.1f}%", (last, italy.iloc[-1]), dy=10, t=t)
    return fig


def debt_decomposition(t: dict, d: Inputs):
    """Contributions to the change in the debt ratio by period, as in notebook 1."""
    yearly = accounting.debt_decomposition(d.italy)
    last = int(yearly.index[-1])
    periods = {
        "1996-99": (1996, 1999),
        "2000-07": (2000, 2007),
        "2008-13": (2008, 2013),
        "2014-19": (2014, 2019),
        "2020-21": (2020, 2021),
        f"2022-{str(last)[2:]}": (2022, last),
    }
    table = 100 * accounting.by_period(yearly, periods)
    before_2020 = table.loc[[name for name in table.index if name < "2020"], "primary deficit"]
    fig, ax = canvas(5.5)
    contribution_rows(ax, table, t, decimals=1, fontsize=9.5, room=(0.04, 0.17))
    ax.set_ylim(-0.55, len(table) - 0.45)
    compose(
        fig,
        ax,
        t,
        "Interest always raised debt; primary surpluses offset part of it until 2019"
        if (table["interest"] > 0).all() and (before_2020 < 0).all()
        else "What moved the debt ratio, period by period",
        "Contributions to the change in the general government debt ratio, percentage points of "
        "GDP",
        d.source("Source: Eurostat (gov_10dd_edpt1, nama_10_gdp); decomposition as in notebook 1"),
        key=contribution_key(component_colors(t), "Net change", t=t),
    )
    return fig


def spending_gap(t: dict, d: Inputs):
    """Public spending of Italy less that of the EU27, by function."""
    table = d.data.cofog_expenditure()
    year = int(table.groupby("geo")["year"].max().min())
    wide = table[table["year"] == year].pivot(index="cofog", columns="geo", values="value")
    gap = (wide["IT"] - wide["EU27_2020"]).reindex(FUNCTIONS).dropna().rename(index=FUNCTIONS)
    gap = gap.sort_values()[::-1]  # largest difference on top
    more, less = t["series"][1], t["series"][0]
    low, high = min(gap.min(), 0.0), max(gap.max(), 0.0)
    signs = {
        "Old-age pensions": 1,
        "Interest": 1,
        "Health": -1,
        "Education": -1,
        "Family and children": -1,
    }
    fig, ax = canvas(5.6)
    colors = [more if v > 0 else less for v in gap]
    bar_rows(ax, gap, map(signed, gap), colors, 0.62, dx=6, fontsize=9.5, t=t, zorder=3)
    ax.lines[-1].set(zorder=4)
    ax.set_xlim(low - 0.12 * (high - low), high + 0.12 * (high - low))
    ax.set_ylim(-0.6, len(gap) - 0.4)
    compose(
        fig,
        ax,
        t,
        "More on pensions and interest, less on health, education and families"
        if all(sign * gap[name] > 0 for name, sign in signs.items())
        else "How public spending in Italy differs from the EU27, by function",
        f"Italy minus EU27, general government expenditure by function (COFOG), {year}, percentage "
        "points of GDP",
        d.source("Source: Eurostat (gov_10a_exp, COFOG)"),
        key=[
            fill_key("Italy spends more than the EU27", more, edgecolor="none"),
            fill_key("Italy spends less", less, edgecolor="none"),
        ],
    )
    return fig


def debt_fan_chart(t: dict, d: Inputs):
    """Simulated debt without and with a plan of seven years, as in notebook 4."""
    base, start = d.baseline, d.baseline.last_year
    plans = {
        "No policy change": base.scenario,
        "Primary balance +0.5 pp a year for 7 years": base.scenario.with_adjustment(0.005, 7),
    }
    fig, axes = canvas(5.4, ncols=2)
    labels, risks, fans = [], [], []
    for ax, (name, plan) in zip(axes, plans.items()):
        simulated = base.simulate(plan, n_paths=d.n_paths)
        fans.append(fan(ax, 100 * simulated["percentiles"], start, 100 * base.debt, t))
        end, median = int(fans[-1].index[-1]), float(fans[-1]["p50"].iloc[-1])
        risks.append(float(simulated["prob_higher_than_start"].iloc[-1]))
        panel_title(ax, t, name, f"{risks[-1]:.0%} of paths end above the {start} level")
        ax.set_xlim(start - 0.3, end + 0.3)
        ax.set_xticks(range(start + 1, end + 1, 2))
        labels.append((end, median, f"Median {median:.0f}%", t["series"][0]))
    low, high = min(p["p5"].min() for p in fans), max(p["p95"].max() for p in fans)
    for ax in axes:
        ax.set_ylim(np.floor((low - 5) / 10) * 10, np.ceil((high + 5) / 10) * 10)
        percent_axis(ax)
    axes[1].tick_params(labelleft=False)
    compose(
        fig,
        axes,
        t,
        f"Gradual fiscal adjustment cuts the risk of higher debt in {end} from {risks[0]:.0%} to "
        f"{risks[1]:.0%}",
        f"Simulated general government debt, % of GDP: {d.n_paths:,} paths with VAR(1) shocks to "
        "growth, inflation and interest rates",
        d.source(
            "Source: Eurostat (gov_10dd_edpt1, nama_10_gdp, irt_lt_mcby_a); model in notebook 4, "
            "seed 20250101"
        ),
        key=fan_key(start, t),
        gutter=gutter(fig, [text for _, _, text, _ in labels]),
    )
    for ax, label in zip(axes, labels):
        direct_labels(ax, t, [label])
    return fig


def spread_fundamentals(t: dict, d: Inputs):
    """BTP-Bund spread and the part explained by fundamentals, as in notebook 5."""
    slope = fiscal_space.wald_test(d.spread_model, ["debt_lag", "debt_lag x post"])["estimate"]
    parts = fiscal_space.fundamental_spread(d.spread_model, "IT").loc[2005:]
    first, last, end = int(parts.index[0]), int(parts.index[-1]), parts.iloc[-1]
    fig, ax = canvas(5.4)
    spread_parts(ax, parts, t, events=d.official)
    ax.set_xlim(first - 0.7, last + 0.7)
    ax.set_xticks(range(first + (-first) % 5, last + 1, 5))
    top = parts[["actual", "fundamental"]].max().max()
    ax.set_ylim(min(-0.6, 1.4 * parts["residual"].min()), 1.18 * top)
    number_axis(ax)
    labels = [
        (last, float(end["actual"]), f"Spread {end['actual']:.1f}", t["series"][0]),
        (last, float(end["fundamental"]), f"Explained {end['fundamental']:.1f}", t["ink2"]),
    ]
    compose(
        fig,
        ax,
        t,
        "Italy\u2019s spread exceeded fundamentals in 2012 and 2018 and is below them now"
        if (parts.loc[[2012, 2018], "residual"] > 0).all() and end["residual"] < 0
        else f"The BTP{DASH}Bund spread and the part explained by fundamentals",
        f"10-year BTP{DASH}Bund spread, annual average, percentage points, and the part explained "
        "by fundamentals\n"
        "(debt, primary balance, growth, common euro-area shocks); since 2009, 100 points of debt "
        f"add {slope:.1f} points of spread",
        d.source(
            "Source: Eurostat irt_lt_mcby_a, gov_10dd_edpt1, nama_10_gdp; panel of nine euro-area "
            "countries"
        ),
        key=spread_key(t),
        gutter=gutter(fig, [text for _, _, text, _ in labels]),
    )
    direct_labels(ax, t, labels)
    return fig


FIGURES = {
    figure.__name__: figure
    for figure in (
        debt_since_1861,
        debt_ratio,
        debt_decomposition,
        spending_gap,
        debt_fan_chart,
        spread_fundamentals,
    )
}


def main(argv=None) -> None:
    folder = data.repository_root() / "docs" / "figures"
    parser = argparse.ArgumentParser(
        description="Draw the README figures (light and dark variants)."
    )
    parser.add_argument("--out", type=Path, default=folder)
    parser.add_argument("--only", nargs="*", choices=list(FIGURES), help="draw only these figures")
    parser.add_argument("--synthetic", action="store_true", help="use random data, offline")
    parser.add_argument("--paths", type=int, default=100_000, help="number of simulated paths")
    args = parser.parse_args(argv)
    plt.switch_backend("Agg")
    inputs = Inputs(official=not args.synthetic, n_paths=args.paths)
    for name in args.only or FIGURES:
        for path in render(FIGURES[name], name, args.out, inputs):
            print(path)


if __name__ == "__main__":
    main()
