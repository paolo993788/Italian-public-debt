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
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from . import accounting, data, dsa, fiscal_space as fs, synthetic
from .figstyle import MINUS, WIDTH, compose, direct_labels, render, signed, text_width
from .var import fit_var1

# Assumptions shared with notebook 4 (see its first cell).
REAL_GROWTH, INFLATION, REFINANCING_SHARE, EPSILON, SEED = 0.008, 0.020, 0.15, 0.5, 20250101
COMPONENTS = ["primary deficit", "interest", "real growth", "inflation", "stock-flow adjustment"]
LABELS = {"primary deficit": "Primary deficit", "interest": "Interest", "real growth": "Real growth",
          "inflation": "Inflation", "stock-flow adjustment": "Stock-flow adjustment"}
COFOG_SHOWN = {"GF1002": "Old-age pensions", "GF0107": "Interest", "GF1003": "Survivors' pensions",
               "GF03": "Public order and safety", "GF02": "Defence", "GF04": "Economic affairs",
               "GF1005": "Unemployment", "GF1004": "Family and children", "GF07": "Health",
               "GF09": "Education", "GF1001": "Sickness and disability"}
DASH = "\u2013"   # en dash, for ranges of years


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


def _figure(height: float):
    fig = plt.figure(figsize=(WIDTH, height))
    return fig, fig.add_axes([0.1, 0.12, 0.8, 0.7])


def _gutter(fig, labels, dx: float = 10.0) -> float:
    """Room in inches for direct labels right of a plot."""
    return (dx + 6) / 72 + max(text_width(fig, s, 9.5) for s in labels)


def _blend(color, surface, alpha: float) -> tuple:
    """Opaque equivalent of `color` drawn with `alpha` over `surface`, so that keys match overlapping bands."""
    c, s = np.array(to_rgb(color)), np.array(to_rgb(surface))
    return tuple(alpha * c + (1 - alpha) * s)


def _percent(ax, axis="y"):
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))


def debt_ratio(t, d):
    it, peer, imf = d["it"], d["peer"], d["imf"]
    fig, ax = _figure(5.3)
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
        ax.plot(proj.index, proj.to_numpy(), color=c_it, lw=2.0, ls=(0, (3, 2)), zorder=3)
    ax.axhline(60, color=t["muted"], lw=0.9, ls=(0, (1, 2.5)), zorder=1)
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
    _percent(ax)
    key = [Line2D([], [], color=c_it, lw=2.6, label="Italy"), Line2D([], [], color=c_eu, lw=2.2, label="EU27")]
    eu_end = int(y_eu.index.max())
    if proj is not None:
        key.append(Line2D([], [], color=c_it, lw=2.0, ls=(0, (3, 2)), label="Italy, IMF projection"))
        margin = [(end, float(proj.iloc[-1]), f"{proj.iloc[-1]:.1f}% in {end}", c_it)]
        inside = [(eu_end, float(y_eu.iloc[-1]), f"EU27 {y_eu.iloc[-1]:.1f}%", c_eu)]
    else:
        margin = [(last, float(y_it.iloc[-1]), f"Italy {y_it.iloc[-1]:.1f}%", c_it),
                  (eu_end, float(y_eu.iloc[-1]), f"EU27 {y_eu.iloc[-1]:.1f}%", c_eu)]
        inside = []
    gap = y_it.iloc[-1] - y_eu.iloc[-1]
    compose(fig, ax, t, f"Italy's public debt is back on the rise, {gap:.0f} points of GDP above the EU27",
            "General government gross debt, % of GDP (excessive deficit procedure definition)",
            d["source"].format(datasets="gov_10dd_edpt1") + "; IMF World Economic Outlook (projection)",
            key=key, gutter=_gutter(fig, [s for _, _, s, _ in margin]))
    direct_labels(ax, t, margin + inside)
    if proj is not None:   # last observation, above the start of the projection
        ax.plot([last], [y_it.iloc[-1]], "o", ms=6.5, color=c_it, mec=t["surface"], mew=1.8, zorder=6)
        ax.annotate(f"{last}: {y_it.iloc[-1]:.1f}%", (last, y_it.iloc[-1]), xytext=(0, 10), textcoords="offset points",
                    ha="center", va="bottom", fontsize=9, color=t["ink2"])
    return fig


def decomposition(t, d):
    table = d["periods"]
    fig, ax = _figure(5.5)
    colors = {c: t["series"][k] for k, c in enumerate(COMPONENTS[:4])}
    colors["stock-flow adjustment"] = t["residual"]      # a residual, drawn in a neutral colour
    rows = np.arange(len(table))[::-1]                     # first period on top
    pos, neg = np.zeros(len(table)), np.zeros(len(table))
    for comp in COMPONENTS:
        v = table[comp].to_numpy()
        up, down = np.where(v > 0, v, 0.0), np.where(v < 0, v, 0.0)
        for values, left in ((up, pos), (down, neg)):
            ax.barh(rows, values, 0.6, left=left, color=colors[comp], edgecolor=t["surface"], linewidth=1.4, zorder=3)
        pos, neg = pos + up, neg + down
    change = table["change in debt"].to_numpy()
    ax.scatter(change, rows, marker="D", s=54, color=t["ink"], edgecolors=t["surface"], linewidths=1.6, zorder=5)
    for r, p, c in zip(rows, pos, change):
        ax.annotate(f"net {signed(c)}", (max(p, c), r), xytext=(8, 0), textcoords="offset points", va="center",
                    ha="left", fontsize=9.5, color=t["ink"])
    ax.axvline(0, color=t["axis"], lw=1, zorder=4)
    lo, hi = float(neg.min()), float(max(pos.max(), change.max()))
    ax.set_xlim(lo - 0.04 * (hi - lo), hi + 0.17 * (hi - lo))
    ax.set_ylim(rows.min() - 0.55, rows.max() + 0.55)
    ax.set_yticks(rows, [p.replace("-", DASH) for p in table.index])
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.spines["bottom"].set_visible(False)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: signed(v, 0)))
    key = [Patch(facecolor=colors[c], edgecolor="none", label=LABELS[c]) for c in COMPONENTS]
    key.append(Line2D([], [], marker="D", ls="none", ms=7, color=t["ink"], mec=t["surface"], mew=1.2,
                      label="Net change"))
    early = table.loc[[p for p in table.index if int(p[:4]) < 2020], "primary deficit"]
    title = ("Interest raised debt in every period; primary surpluses offset it until 2019"
             if (table["interest"] > 0).all() and (early < 0).all() else "What moved the debt ratio, period by period")
    compose(fig, ax, t, title,
            "Contributions to the change in the general government debt ratio, percentage points of GDP",
            d["source"].format(datasets="gov_10dd_edpt1, nama_10_gdp") + "; decomposition as in notebook 1", key=key)
    return fig


def spending_gap(t, d):
    cof = d["cof"]
    year = int(cof.groupby("geo")["year"].max().min())
    w = cof[cof["year"] == year].pivot_table(index="cofog", columns="geo", values="value")
    gap = (w["IT"] - w["EU27_2020"]).reindex(list(COFOG_SHOWN)).dropna()
    gap.index = [COFOG_SHOWN[c] for c in gap.index]
    gap = gap.sort_values()                                # largest difference on top
    fig, ax = _figure(5.6)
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
    compose(fig, ax, t, "More on pensions and interest, less on health, education and families",
            f"Italy minus EU27, general government expenditure by function (COFOG), {year}, percentage points of GDP",
            d["source"].format(datasets="gov_10a_exp, COFOG"), key=key)
    return fig


def fan_chart(t, d):
    fig = plt.figure(figsize=(WIDTH, 5.4))
    axes = [fig.add_axes([0.08, 0.12, 0.36, 0.6]), fig.add_axes([0.55, 0.12, 0.36, 0.6])]
    c, start, d0 = t["series"][0], d["start_year"], 100 * d["d0"]
    outer = _blend(c, t["surface"], t["band"][0])
    inner = _blend(c, t["surface"], 1 - (1 - t["band"][0]) * (1 - t["band"][1]))
    labels, probs, lo, hi = [], [], np.inf, -np.inf
    for ax, (name, fan) in zip(axes, d["fans"].items()):
        p = 100 * fan["percentiles"]
        x = np.r_[start, p.index.to_numpy()]

        def path(col):
            return np.r_[d0, p[col].to_numpy()]

        ax.fill_between(x, path("p5"), path("p95"), color=outer, lw=0, zorder=1)
        ax.fill_between(x, path("p25"), path("p75"), color=inner, lw=0, zorder=2)
        ax.axhline(d0, color=t["ink2"], lw=1.0, ls=(0, (1, 2.5)), zorder=3)
        ax.plot(x, path("p50"), color=c, lw=2.4, zorder=4)
        probs.append(float(fan["prob_higher_than_start"].iloc[-1]))
        ax.set_title(name, loc="left", fontsize=10.5, fontweight="bold", color=t["ink"], pad=21)
        ax.annotate(f"{probs[-1]:.0%} of paths end above the {start} level", (0, 1), xycoords="axes fraction",
                    xytext=(0, 6), textcoords="offset points", ha="left", va="bottom", fontsize=9.5, color=t["ink2"])
        ax.set_xlim(start - 0.3, x[-1] + 0.3)
        ax.set_xticks(range(start + 1, int(x[-1]) + 1, 2))
        lo, hi = min(lo, path("p5").min()), max(hi, path("p95").max())
        labels.append((ax, [(x[-1], path("p50")[-1], f"Median {path('p50')[-1]:.0f}%", c)]))
    for ax in axes:
        ax.set_ylim(np.floor((lo - 5) / 10) * 10, np.ceil((hi + 5) / 10) * 10)
        _percent(ax)
    axes[1].tick_params(labelleft=False)
    key = [Line2D([], [], color=c, lw=2.4, label="Median"),
           Patch(facecolor=inner, edgecolor="none", label="Half of the paths"),
           Patch(facecolor=outer, edgecolor="none", label="90% of the paths"),
           Line2D([], [], color=t["ink2"], lw=1.0, ls=(0, (1, 2.5)), label=f"Debt in {start}")]
    end = int(d["fans"][next(iter(d["fans"]))]["percentiles"].index.max())
    compose(fig, axes, t, f"Gradual fiscal adjustment cuts the risk of higher debt in {end} from {probs[0]:.0%} to {probs[1]:.0%}",
            f"Simulated general government debt, % of GDP: {d['n_paths']:,} paths with VAR(1) shocks to growth, "
            "inflation and interest rates",
            d["source"].format(datasets="gov_10dd_edpt1, nama_10_gdp, irt_lt_mcby_a") + "; model in notebook 4, seed 20250101",
            key=key, gutter=_gutter(fig, [s for _, items in labels for *_, s, _ in items]), wspace=0.4, panel_lines=2)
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
            "source": source}


def spread_fundamentals(t, d):
    f = d["spread"].loc[2005:]
    fig, ax = _figure(5.4)
    c_spread, c_res = t["series"][0], t["series"][1]
    first, last = int(f.index.min()), int(f.index.max())
    ax.bar(f.index, f["residual"], 0.62, color=c_res, zorder=2)
    ax.axhline(0, color=t["axis"], lw=1, zorder=1)
    ax.plot(f.index, f["fundamental"], color=t["ink2"], lw=1.7, ls=(0, (4, 2)), zorder=3)
    ax.plot(f.index, f["actual"], color=c_spread, lw=2.6, zorder=4)
    for year, text in ((2012, "Euro-area crisis"), (2018, "Budget dispute")):
        if year in f.index:
            top = max(f.loc[year, "actual"], f.loc[year, "fundamental"])
            ax.annotate(text, (year, top), xytext=(0, 9), textcoords="offset points", ha="center", va="bottom",
                        fontsize=9, color=t["ink2"])
    ax.set_xlim(first - 0.7, last + 0.7)
    ax.set_xticks(range(first + (-first) % 5, last + 1, 5))
    ax.set_ylim(min(-0.6, 1.4 * f["residual"].min()), 1.18 * max(f["actual"].max(), f["fundamental"].max()))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}".replace("-", MINUS)))
    key = [Line2D([], [], color=c_spread, lw=2.6, label=f"BTP{DASH}Bund spread"),
           Line2D([], [], color=t["ink2"], lw=1.7, ls=(0, (4, 2)), label="Explained by fundamentals"),
           Patch(facecolor=c_res, edgecolor="none", label="Not explained by fundamentals")]
    items = [(last, float(f.loc[last, "actual"]), f"Spread {f.loc[last, 'actual']:.1f}", c_spread),
             (last, float(f.loc[last, "fundamental"]), f"Explained {f.loc[last, 'fundamental']:.1f}", t["ink2"])]
    compose(fig, ax, t, "Markets priced Italian debt above fundamentals in 2012 and 2018, below them now",
            f"10-year BTP{DASH}Bund spread, annual average, percentage points, and the part explained by fundamentals\n"
            f"(debt, primary balance, growth, common euro-area shocks); since 2009, 100 points of debt add "
            f"{d['slope']['estimate']:.1f} points of spread",
            d["source"], key=key, gutter=_gutter(fig, [s for *_, s, _ in items]))
    direct_labels(ax, t, items)
    return fig


FIGURES = {"debt_ratio": (debt_ratio, "main"), "debt_decomposition": (decomposition, "main"),
           "spending_gap": (spending_gap, "main"), "debt_fan_chart": (fan_chart, "main"),
           "spread_fundamentals": (spread_fundamentals, "spreads")}
LOADERS = {"main": load, "spreads": load_spreads}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw the README figures (light and dark variants).")
    parser.add_argument("--out", default=str(data.repository_root() / "docs" / "figures"))
    parser.add_argument("--synthetic", action="store_true", help="use offline placeholder data")
    parser.add_argument("--paths", type=int, default=100_000)
    parser.add_argument("--only", nargs="*", choices=list(FIGURES), help="draw only these figures")
    args = parser.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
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
