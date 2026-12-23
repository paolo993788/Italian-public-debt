"""Figures shown in the README, computed from the same data and engines as the notebooks.

Run from the repository root (official data are downloaded and cached on first use):

    python -m public_debt.readme_figures              # writes docs/figures/*-light.png and *-dark.png
    python -m public_debt.readme_figures --synthetic  # offline check on placeholder data

Each figure is saved in a light and a dark variant; the README selects one with <picture>.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from . import accounting, data, dsa, fiscal_space as fs, history, synthetic
from .charts import (component_colors, contribution_key, contributions, debt_falls, debt_falls_key, fan, fan_key, spread_key,
                     spread_parts)
from .figstyle import (DASH, DASHED, DOTTED, canvas, compose, direct_labels, gutter, number_axis, panel_title, percent_axis,
                       render, signed)
from .var import fit_var1

# Assumptions shared with notebook 4 (see its first cell).
REAL_GROWTH, INFLATION, REFINANCING_SHARE, EPSILON, SEED = 0.008, 0.020, 0.15, 0.5, 20250101
COFOG_SHOWN = {"GF1002": "Old-age pensions", "GF0107": "Interest", "GF1003": "Survivors\u2019 pensions",
               "GF03": "Public order and safety", "GF02": "Defence", "GF04": "Economic affairs",
               "GF1005": "Unemployment", "GF1004": "Family and children", "GF07": "Health",
               "GF09": "Education", "GF1001": "Sickness and disability"}


def load(official=True, n_paths=100_000) -> dict:
    if official:
        it, peer = data.fiscal_dataset("IT"), data.fiscal_dataset("EU27_2020")
        cof, yields = data.cofog_expenditure(), data.bond_yields(("IT", "DE"))
        try:
            imf = data.imf_series("GGXWDG_NGDP", "ITA")
        except Exception:  # the projection line is optional
            imf = None
        source = "Source: Eurostat ({datasets})"
    else:
        it, peer = synthetic.fiscal_dataset(seed=5), synthetic.fiscal_dataset(seed=15)
        cof, yields, imf = synthetic.cofog_expenditure(), synthetic.bond_yields(), None
        source = "Synthetic placeholder data, not statistics about Italy ({datasets})"
    out = {"it": it, "peer": peer, "cof": cof, "yields": yields, "imf": imf, "source": source, "n_paths": n_paths}

    dec = accounting.debt_decomposition(it)
    last = int(dec.index.max())
    periods = {"1996-99": (1996, 1999), "2000-07": (2000, 2007), "2008-13": (2008, 2013), "2014-19": (2014, 2019),
               "2020-21": (2020, 2021), f"2022-{str(last)[2:]}": (2022, last)}
    out["periods"] = 100 * accounting.by_period(dec, {k: v for k, v in periods.items() if v[0] <= last})

    d0, i0 = float(it["debt"].iloc[-1]), float(it["effective_rate"].iloc[-1])
    pb0, r0 = float(it["primary_balance"].iloc[-1]), float(yields["IT"].dropna().iloc[-1]) / 100
    base = dsa.Scenario.constant(int(it.index.max()) + 1, 10, REAL_GROWTH, INFLATION, r0, pb0)
    macro = pd.DataFrame({"real_growth": it["real_growth"], "inflation": it["inflation"],
                          "long_rate": yields["IT"].reindex(it.index) / 100}).dropna()
    var = fit_var1(macro)
    out["fans"] = {name: dsa.stochastic(d0, i0, REFINANCING_SHARE, sc, var, np.zeros(3), epsilon=EPSILON,
                                        n_paths=n_paths, seed=SEED)
                   for name, sc in (("No policy change", base),
                                    ("Primary balance +0.5 pp a year for 7 years", base.with_adjustment(0.005, 7)))}
    out["d0"], out["start_year"] = d0, int(it.index.max())
    return out


def load_history(official=True) -> dict:
    """Debt since 1861 and its falls, as in notebook 7."""
    f = history.since_unification(*((data.historical_series(), data.fiscal_dataset("IT")) if official
                                    else (synthetic.historical_series(), synthetic.fiscal_dataset(seed=5))))
    falls = history.phases(f["debt"]).query("change < 0")
    return {"debt": f["debt"], "falls": falls, "drivers": history.fall_drivers(history.phase_contributions(f, falls)),
            "source": ("Sources: Osservatorio CPI on Bank of Italy, Istat, IMF and AMECO data (to 1994); Eurostat (from 1995); "
                       "method in notebook 7" if official else "Synthetic placeholder data, not statistics about Italy")}


def debt_since_1861(t, d):
    debt, falls, drivers = d["debt"], d["falls"], d["drivers"]
    first, last = int(debt.index.min()), int(debt.index.max())
    fig, ax = canvas(5.6)
    marks = [y for y in (1894, 1913, 1920, 1947, 1994, 2007, 2020) if y in {*falls["from"], *falls["to"]}]
    debt_falls(ax, debt, falls, drivers, marks, t)
    ax.set_xlim(first - 1, last + 1)
    ax.set_xticks(range(first + (-first) % 20, last + 1, 20))
    ax.set_ylim(0, max(195, 122 * debt.max()))
    ax.set_yticks([0, 40, 80, 120, 160])
    percent_axis(ax)
    names = {1: "once", 2: "twice"}
    surplus = int((drivers == "primary deficit").sum())
    times = {n: names.get(n, f"{w} times") for n, w in enumerate("zero one two three four five six seven eight nine ten".split())}
    title = (f"Italy\u2019s debt fell sharply {times[len(falls)]} since {first}, but only {times[surplus]} through budget surpluses"
             if 0 < surplus < len(falls) <= 10 else f"Italy\u2019s public debt since {first}")
    label = f"{100 * debt.iloc[-1]:.1f}% in {last}"
    compose(fig, ax, t, title,
            "General government gross debt, % of GDP. Bands mark the falls of at least 15 points, with the points of GDP lost,\n"
            "in the colour of what lowered the ratio most",
            d["source"], key=debt_falls_key(drivers, t), gutter=gutter(fig, [label]))
    direct_labels(ax, t, [(last, 100 * float(debt.iloc[-1]), label, t["ink"])])
    return fig


def debt_ratio(t, d):
    it, peer, imf = d["it"], d["peer"], d["imf"]
    fig, ax = canvas(5.3)
    c_it, c_eu = t["series"][0], t["series"][1]
    y_it, y_eu = 100 * it["debt"], 100 * peer["debt"]
    first, last = int(y_it.index.min()), int(y_it.index.max())
    end, proj = last, None
    if imf is not None and imf.index.max() > last:
        proj = imf.loc[last:last + 5].astype(float)
        end = int(proj.index.max())
        ax.axvspan(last, end + 0.6, color=t["neutral"], lw=0, zorder=0)
        ax.annotate("IMF projection", (last, 1), xycoords=("data", "axes fraction"), xytext=(6, -3),
                    textcoords="offset points", ha="left", va="top", fontsize=8.5, color=t["muted"])
        ax.plot(proj.index, proj.to_numpy(), color=c_it, lw=2.0, ls=DASHED, zorder=3)
    ax.axhline(60, color=t["muted"], lw=0.9, ls=DOTTED, zorder=1)
    ax.annotate("60% reference value", (first, 60), xytext=(0, -4), textcoords="offset points", ha="left",
                va="top", fontsize=8.5, color=t["muted"])
    ax.plot(y_eu.index, y_eu, color=c_eu, lw=2.2, zorder=4)
    ax.plot(y_it.index, y_it, color=c_it, lw=2.6, zorder=5)
    peak, low = int(y_it.idxmax()), int(y_it.loc[:2010].idxmin())
    for year, dy, va in ((peak, 9, "bottom"), (low, -11, "top")):
        ax.plot([year], [y_it[year]], "o", ms=5.5, color=c_it, mec=t["surface"], mew=1.6, zorder=6)
        ax.annotate(f"{year}: {y_it[year]:.1f}%", (year, y_it[year]), xytext=(0, dy), textcoords="offset points",
                    ha="center", va=va, fontsize=9, color=t["ink2"])
    ax.set_xlim(first - 0.6, end + 0.6)
    ax.set_xticks(range(first + (-first) % 5, end + 1, 5))
    ax.set_ylim(0, 175)
    ax.set_yticks([0, 40, 80, 120, 160])
    percent_axis(ax)
    key = [Line2D([], [], color=c_it, lw=2.6, label="Italy"), Line2D([], [], color=c_eu, lw=2.2, label="EU27")]
    eu_end = int(y_eu.index.max())
    if proj is not None:
        key.append(Line2D([], [], color=c_it, lw=2.0, ls=DASHED, label="Italy, IMF projection"))
        margin = [(end, float(proj.iloc[-1]), f"{proj.iloc[-1]:.1f}% in {end}", c_it)]
        inside = [(eu_end, float(y_eu.iloc[-1]), f"EU27 {y_eu.iloc[-1]:.1f}%", c_eu)]
    else:
        margin = [(last, float(y_it.iloc[-1]), f"Italy {y_it.iloc[-1]:.1f}%", c_it),
                  (eu_end, float(y_eu.iloc[-1]), f"EU27 {y_eu.iloc[-1]:.1f}%", c_eu)]
        inside = []
    gap, trend = y_it.iloc[-1] - y_eu.iloc[-1], "back on the rise" if y_it.iloc[-1] > y_it.iloc[-2] else "falling"
    compose(fig, ax, t, f"Italy\u2019s public debt is {trend}, {abs(gap):.0f} points of GDP {'above' if gap > 0 else 'below'} the EU27",
            "General government gross debt, % of GDP (excessive deficit procedure definition)",
            d["source"].format(datasets="gov_10dd_edpt1") + "; IMF World Economic Outlook (projection)",
            key=key, gutter=gutter(fig, [s for _, _, s, _ in margin]))
    direct_labels(ax, t, margin + inside)
    if proj is not None:   # last observation, above the start of the projection
        ax.plot([last], [y_it.iloc[-1]], "o", ms=6.5, color=c_it, mec=t["surface"], mew=1.8, zorder=6)
        ax.annotate(f"{last}: {y_it.iloc[-1]:.1f}%", (last, y_it.iloc[-1]), xytext=(0, 10), textcoords="offset points",
                    ha="center", va="bottom", fontsize=9, color=t["ink2"])
    return fig


def decomposition(t, d):
    table = d["periods"]
    fig, ax = canvas(5.5)
    colors = component_colors(t)
    rows = np.arange(len(table))[::-1]                     # first period on top
    neg, pos = contributions(ax, rows, table, colors, "change in debt", t, horizontal=True)
    change = table["change in debt"].to_numpy()
    for r, p, c in zip(rows, pos, change):
        ax.annotate(f"net {signed(c)}", (max(p, c), r), xytext=(8, 0), textcoords="offset points", va="center",
                    ha="left", fontsize=9.5, color=t["ink"])
    lo, hi = float(neg.min()), float(max(pos.max(), change.max()))
    ax.set_xlim(lo - 0.04 * (hi - lo), hi + 0.17 * (hi - lo))
    ax.set_ylim(rows.min() - 0.55, rows.max() + 0.55)
    ax.set_yticks(rows, [p.replace("-", DASH) for p in table.index])
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.spines["bottom"].set_visible(False)
    number_axis(ax, "x", sign=True)
    early = table.loc[[p for p in table.index if int(p[:4]) < 2020], "primary deficit"]
    title = ("Interest always raised debt; primary surpluses offset part of it until 2019"
             if (table["interest"] > 0).all() and (early < 0).all() else "What moved the debt ratio, period by period")
    compose(fig, ax, t, title,
            "Contributions to the change in the general government debt ratio, percentage points of GDP",
            d["source"].format(datasets="gov_10dd_edpt1, nama_10_gdp") + "; decomposition as in notebook 1",
            key=contribution_key(colors, "Net change", t=t))
    return fig


def spending_gap(t, d):
    cof = d["cof"]
    year = int(cof.groupby("geo")["year"].max().min())
    w = cof[cof["year"] == year].pivot_table(index="cofog", columns="geo", values="value")
    gap = (w["IT"] - w["EU27_2020"]).reindex(list(COFOG_SHOWN)).dropna()
    gap.index = [COFOG_SHOWN[c] for c in gap.index]
    gap = gap.sort_values()                                # largest difference on top
    fig, ax = canvas(5.6)
    more, less = t["series"][1], t["series"][0]
    rows = np.arange(len(gap))
    ax.barh(rows, gap.to_numpy(), 0.62, color=[more if v > 0 else less for v in gap], zorder=3)
    for r, v in zip(rows, gap):
        ax.annotate(signed(v), (v, r), xytext=(6 if v >= 0 else -6, 0), textcoords="offset points",
                    ha="left" if v >= 0 else "right", va="center", fontsize=9.5, color=t["ink2"])
    ax.axvline(0, color=t["axis"], lw=1, zorder=4)
    lo, hi = min(float(gap.min()), 0.0), max(float(gap.max()), 0.0)
    ax.set_xlim(lo - 0.12 * (hi - lo), hi + 0.12 * (hi - lo))
    ax.set_ylim(-0.6, len(gap) - 0.4)
    ax.set_yticks(rows, gap.index)
    ax.grid(False)
    ax.tick_params(axis="x", labelbottom=False)            # every bar carries its value
    ax.spines["bottom"].set_visible(False)
    key = [Patch(facecolor=more, edgecolor="none", label="Italy spends more than the EU27"),
           Patch(facecolor=less, edgecolor="none", label="Italy spends less")]
    expected = {"Old-age pensions": 1, "Interest": 1, "Health": -1, "Education": -1, "Family and children": -1}
    title = ("More on pensions and interest, less on health, education and families"
             if all(sign * gap[item] > 0 for item, sign in expected.items() if item in gap)
             else "How public spending in Italy differs from the EU27, by function")
    compose(fig, ax, t, title,
            f"Italy minus EU27, general government expenditure by function (COFOG), {year}, percentage points of GDP",
            d["source"].format(datasets="gov_10a_exp, COFOG"), key=key)
    return fig


def fan_chart(t, d):
    fig, axes = canvas(5.4, ncols=2)
    start = d["start_year"]
    labels, probs, lo, hi = [], [], np.inf, -np.inf
    for ax, (name, simulated) in zip(axes, d["fans"].items()):
        p = fan(ax, 100 * simulated["percentiles"], start, 100 * d["d0"], t)
        end, median = int(p.index[-1]), float(p["p50"].iloc[-1])
        probs.append(float(simulated["prob_higher_than_start"].iloc[-1]))
        panel_title(ax, t, name, f"{probs[-1]:.0%} of paths end above the {start} level")
        ax.set_xlim(start - 0.3, end + 0.3)
        ax.set_xticks(range(start + 1, end + 1, 2))
        lo, hi = min(lo, p["p5"].min()), max(hi, p["p95"].max())
        labels.append((ax, [(end, median, f"Median {median:.0f}%", t["series"][0])]))
    for ax in axes:
        ax.set_ylim(np.floor((lo - 5) / 10) * 10, np.ceil((hi + 5) / 10) * 10)
        percent_axis(ax)
    axes[1].tick_params(labelleft=False)
    compose(fig, axes, t, f"Gradual fiscal adjustment cuts the risk of higher debt in {end} from {probs[0]:.0%} to {probs[1]:.0%}",
            f"Simulated general government debt, % of GDP: {d['n_paths']:,} paths with VAR(1) shocks to growth, "
            "inflation and interest rates",
            d["source"].format(datasets="gov_10dd_edpt1, nama_10_gdp, irt_lt_mcby_a") + f"; model in notebook 4, seed {SEED}",
            key=fan_key(start, t), gutter=gutter(fig, [s for _, items in labels for *_, s, _ in items]))
    for ax, items in labels:
        direct_labels(ax, t, items)
    return fig


def load_spreads(official=True) -> dict:
    """Euro-area spread regression of notebook 5 (country and year effects, debt slope changing in 2009)."""
    panel = fs.panel_dataset(fs.ADVANCED_EU, official=official)
    res = fs.spread_regression(panel, fs.EURO_AREA_SPREAD, 1999, 2009, time_effects=True, lags=2)
    source = ("Source: Eurostat irt_lt_mcby_a, gov_10dd_edpt1, nama_10_gdp; panel of nine euro-area countries" if official
              else "Placeholder data, not official statistics")
    return {"spread": fs.fundamental_spread(res, "IT"), "slope": fs.wald_test(res, ["debt_lag", "debt_lag x post"]),
            "source": source, "official": official}


def spread_fundamentals(t, d):
    f = d["spread"].loc[2005:]
    fig, ax = canvas(5.4)
    first, last = int(f.index.min()), int(f.index.max())
    spread_parts(ax, f, t, events=d["official"])
    ax.set_xlim(first - 0.7, last + 0.7)
    ax.set_xticks(range(first + (-first) % 5, last + 1, 5))
    ax.set_ylim(min(-0.6, 1.4 * f["residual"].min()), 1.18 * max(f["actual"].max(), f["fundamental"].max()))
    number_axis(ax)
    items = [(last, float(f.loc[last, "actual"]), f"Spread {f.loc[last, 'actual']:.1f}", t["series"][0]),
             (last, float(f.loc[last, "fundamental"]), f"Explained {f.loc[last, 'fundamental']:.1f}", t["ink2"])]
    title = ("Italy\u2019s spread exceeded fundamentals in 2012 and 2018 and is below them now"
             if f.loc[[2012, 2018], "residual"].gt(0).all() and f.loc[last, "residual"] < 0
             else f"The BTP{DASH}Bund spread and the part explained by fundamentals")
    compose(fig, ax, t, title,
            f"10-year BTP{DASH}Bund spread, annual average, percentage points, and the part explained by fundamentals\n"
            f"(debt, primary balance, growth, common euro-area shocks); since 2009, 100 points of debt add "
            f"{d['slope']['estimate']:.1f} points of spread",
            d["source"], key=spread_key(t), gutter=gutter(fig, [s for *_, s, _ in items]))
    direct_labels(ax, t, items)
    return fig


FIGURES = {"debt_since_1861": (debt_since_1861, "history"), "debt_ratio": (debt_ratio, "main"),
           "debt_decomposition": (decomposition, "main"),
           "spending_gap": (spending_gap, "main"), "debt_fan_chart": (fan_chart, "main"),
           "spread_fundamentals": (spread_fundamentals, "spreads")}
LOADERS = {"main": load, "history": load_history, "spreads": load_spreads}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw the README figures (light and dark variants).")
    parser.add_argument("--out", default=str(data.repository_root() / "docs" / "figures"))
    parser.add_argument("--synthetic", action="store_true", help="use offline placeholder data")
    parser.add_argument("--paths", type=int, default=100_000)
    parser.add_argument("--only", nargs="*", choices=list(FIGURES), help="draw only these figures")
    args = parser.parse_args(argv)
    plt.switch_backend("Agg")
    names = args.only or list(FIGURES)
    inputs = {}
    for key in {FIGURES[n][1] for n in names}:
        inputs[key] = (load(official=not args.synthetic, n_paths=args.paths) if key == "main"
                       else LOADERS[key](official=not args.synthetic))
    for name in names:
        builder, key = FIGURES[name]
        for path in render(builder, name, Path(args.out), inputs[key]):
            print(path)


if __name__ == "__main__":
    main()
