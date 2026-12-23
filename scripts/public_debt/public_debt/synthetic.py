"""Synthetic stand-ins for the official data, used by the tests and by the notebooks'
offline mode (PUBLIC_DEBT_DATA_MODE=synthetic).

The series have plausible orders of magnitude but are randomly generated: they are
not statistics about Italy or any other country and must not be interpreted as such.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import PEERS

LABEL = "synthetic data (random, for offline testing only; not official statistics)"
MAIN_ITEMS = {  # item: typical level in % of GDP for the synthetic generator
    "TE": 50.0, "TR": 46.0, "D41PAY": 4.0, "P51G": 2.8, "D1PAY": 10.0, "P2": 5.5, "D62PAY": 20.0, "D632PAY": 2.5,
    "D3PAY": 1.5, "D2REC": 14.5, "D5REC": 14.0, "D61REC": 13.0, "D91REC": 0.2,
}
COFOG = {"GF01": 8.0, "GF02": 1.2, "GF03": 1.9, "GF04": 4.0, "GF05": 0.9, "GF06": 0.6, "GF07": 7.0, "GF08": 0.8,
         "GF09": 4.0, "GF10": 21.0, "GF1001": 1.8, "GF1002": 13.5, "GF1003": 2.5, "GF1004": 1.2, "GF1005": 1.0}


def fiscal_dataset(first=1995, last=2024, seed=5) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    years = np.arange(first, last + 1)
    n = years.size
    g = 0.01 + 0.015 * rng.standard_normal(n)
    pi = 0.02 + 0.008 * rng.standard_normal(n)
    pb = 0.01 + 0.015 * rng.standard_normal(n)
    sfa = 0.003 * rng.standard_normal(n)
    rate = np.clip(0.06 - 0.0015 * np.arange(n) + 0.004 * rng.standard_normal(n), 0.015, None)
    d, i = [1.1], 0.08
    interest, eff = [], []
    for t in range(n):
        i = 0.85 * i + 0.15 * rate[t]
        gamma = (1 + g[t]) * (1 + pi[t]) - 1
        interest.append(d[-1] * i / (1 + gamma))
        eff.append(i)
        d.append(d[-1] * (1 + i) / (1 + gamma) - pb[t] + sfa[t])
    f = pd.DataFrame({"debt": d[1:], "interest": interest, "primary_balance": pb, "real_growth": g, "inflation": pi},
                     index=pd.Index(years, name="year"))
    f["balance"] = f["primary_balance"] - f["interest"]
    f["nominal_growth"] = (1 + g) * (1 + pi) - 1
    f["nominal_gdp"] = 1.0e6 * np.cumprod(1 + f["nominal_growth"])
    f["effective_rate"] = eff
    f.attrs["source"] = LABEL
    return f


def government_accounts(geos=PEERS, first=1995, last=2024, seed=6) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    years = range(first, last + 1)
    for geo in geos:
        shift = rng.normal(0, 2.0)
        values = {}
        for item, level in MAIN_ITEMS.items():
            base = level * (1 + 0.08 * rng.standard_normal()) + 0.3 * rng.standard_normal(len(years))
            values[item] = np.maximum(base + (shift if item in ("TE", "TR") else 0.0), 0.0)
        values["B9"] = values["TR"] - values["TE"]
        rows += [(geo, item, year, value) for item, series in values.items() for year, value in zip(years, series)]
    out = pd.DataFrame(rows, columns=["geo", "item", "year", "value"])
    out.attrs["source"] = LABEL
    return out


def cofog_expenditure(geos=PEERS, first=2001, last=2023, seed=7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = [(geo, code, year, max(level * (1 + 0.15 * rng.standard_normal()), 0.05))
            for geo in geos for code, level in COFOG.items() for year in range(first, last + 1)]
    out = pd.DataFrame(rows, columns=["geo", "cofog", "year", "value"])
    out.attrs["source"] = LABEL
    return out


def bond_yields(geos=("IT", "DE", "FR", "ES"), first=1995, last=2024, seed=8) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    years = np.arange(first, last + 1)
    base = np.clip(7.0 - 0.25 * (years - first) + 0.5 * rng.standard_normal(years.size), 0.0, None)
    out = pd.DataFrame({g: base + (0.0 if g == "DE" else abs(rng.normal(1.0, 0.6))) + 0.2 * rng.standard_normal(years.size)
                        for g in geos}, index=pd.Index(years, name="year"))
    out.attrs["source"] = LABEL
    return out


def labour_and_population(first=1995, last=2024, seed=9) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    years = np.arange(first, last + 1)
    n = years.size
    pop = 57_000 * np.cumprod(1 + 0.002 + 0.001 * rng.standard_normal(n))
    emp = 22_000 * np.cumprod(1 + 0.004 + 0.01 * rng.standard_normal(n))
    hours = emp * 1.75 * np.cumprod(1 - 0.002 + 0.003 * rng.standard_normal(n))
    share = 0.67 - 0.002 * np.arange(n)
    gdp = np.cumprod(1 + 0.007 + 0.015 * rng.standard_normal(n))
    out = pd.DataFrame({"population": pop, "employment": emp, "hours": hours, "working_age_share": share,
                        "real_gdp_index": gdp}, index=pd.Index(years, name="year"))
    out.attrs["source"] = LABEL
    return out


def structural_indicators(geos=PEERS, first=2000, last=2024, seed=10) -> dict:
    rng = np.random.default_rng(seed)
    years = pd.Index(np.arange(first, last + 1), name="year")

    def panel(level, spread, trend):
        return pd.DataFrame({g: level + rng.normal(0, spread) + trend * np.arange(years.size) + rng.normal(0, 0.3, years.size)
                             for g in geos}, index=years)

    return {"employment_rate": panel(68, 4, 0.2), "female_employment_rate": panel(60, 6, 0.3),
            "old_age_dependency": panel(30, 3, 0.4), "rd_intensity": panel(1.8, 0.6, 0.01)}


def public_finances_in_modern_history(first=1861, last=2024, seed=11, break_year=1968) -> pd.DataFrame:
    """Long-run series shaped like data.public_finances_in_modern_history (percent), with a change of
    perimeter in `break_year` (revenue and primary expenditure jump together), as in the official data."""
    rng = np.random.default_rng(seed)
    years = np.arange(first, last + 1)
    n = years.size
    trend = 10 + 25 * np.arange(n) / n
    jump = np.where(years >= break_year, 12.0, 0.0)
    rev = trend + jump + 0.8 * rng.standard_normal(n)
    prim_exp = trend + jump + 1.0 + 2.0 * rng.standard_normal(n)
    ie = np.clip(3 + 1.5 * rng.standard_normal(n), 0.5, None)
    rgc = 2 + 3 * rng.standard_normal(n)
    debt = [60.0]
    for t in range(1, n):
        debt.append(max(10.0, debt[-1] * (1 - 0.04) + (prim_exp[t] - rev[t]) + ie[t] + rng.normal(0, 1)))
    out = pd.DataFrame({"d": debt, "pb": rev - prim_exp, "ie": ie, "rev": rev, "prim_exp": prim_exp, "rgc": rgc,
                        "rltir": 2 + 3 * rng.standard_normal(n)}, index=pd.Index(years, name="year"))
    out.iloc[0, 1:] = np.nan            # flows start one year after the debt, as for Italy
    out.attrs["source"] = LABEL
    return out


def historical_series(first=1861, last=2024, seed=23) -> pd.DataFrame:
    """Series shaped like data.historical_series: two wars, the inflation after them and the deficits of 1965-1994 move the
    debt ratio by tens of points, to about the level at which `fiscal_dataset` starts."""
    rng = np.random.default_rng(seed)
    years = pd.Index(np.arange(first, last + 1), name="year")
    n = years.size
    war, after = years.isin([*range(1915, 1919), *range(1940, 1945)]), years.isin([*range(1920, 1924), *range(1945, 1949)])
    g = 0.022 + 0.025 * rng.standard_normal(n) - 0.03 * war
    pi = 0.015 + 0.02 * rng.standard_normal(n) + 0.25 * after
    pb = 0.012 + 0.012 * rng.standard_normal(n) - 0.17 * war - 0.042 * ((years >= 1965) & (years <= 1994))
    sfa, rate = 0.012 * rng.standard_normal(n), 0.045 + 0.008 * rng.standard_normal(n)
    gamma = (1 + g) * (1 + pi) - 1
    debt = [0.6]
    for t in range(1, n):
        debt.append(max(0.1, debt[-1] * (1 + rate[t]) / (1 + gamma[t]) - pb[t] + sfa[t]))
    out = pd.DataFrame({"debt": debt, "primary_balance": pb}, index=years)
    out["interest"] = out["debt"].shift(1) * rate / (1 + gamma)
    out["balance"] = out["primary_balance"] - out["interest"]
    out["real_growth"], out["nominal_growth"], out["inflation"], out["effective_rate"] = g, gamma, pi, rate
    out.iloc[0, 1:] = np.nan            # the flows start one year after the debt
    out["foreign_debt"] = out["debt"] * np.clip(0.15 + 0.05 * rng.standard_normal(n), 0, 1)
    out["real_gdp"] = 6.0e4 * np.cumprod(1 + np.where(years > first, g, 0.0))
    out["population"] = 26000 * 1.005 ** np.arange(n)
    out.attrs["source"] = LABEL
    return out


def ameco(first=1960, last=2028, seed=12) -> pd.DataFrame:
    """Series shaped like data.ameco(data.AMECO_LONG_RUN): debt (percent), real_gdp and deflator levels."""
    rng = np.random.default_rng(seed)
    years = np.arange(first, last + 1)
    n = years.size
    out = pd.DataFrame({"debt": 40 + np.cumsum(1.5 + 2 * rng.standard_normal(n)),
                        "real_gdp": 1e5 * np.cumprod(1 + 0.02 + 0.02 * rng.standard_normal(n)),
                        "deflator": 10 * np.cumprod(1 + np.clip(0.05 + 0.03 * rng.standard_normal(n), -0.01, None))},
                       index=pd.Index(years, name="year"))
    out.attrs["source"] = LABEL
    return out


def imf_panel(indicator, countries, first=1950, last=2024, seed=13) -> pd.DataFrame:
    """Years x countries panel shaped like data.imf_panel (percent of GDP)."""
    rng = np.random.default_rng([seed, *map(ord, indicator)])
    years = pd.Index(np.arange(first, last + 1), name="year")
    level, spread = {"pb": (0.0, 2.5), "d": (60.0, 20.0)}.get(indicator, (40.0, 5.0))
    out = pd.DataFrame({c: level + rng.normal(0, spread) + rng.normal(0, spread / 3, years.size) for c in countries},
                       index=years)
    out.attrs["source"] = LABEL
    return out


def government_financial_transactions(first=1995, last=2025, seed=14) -> pd.DataFrame:
    """Long table shaped like data.government_financial_transactions (EUR million)."""
    rng = np.random.default_rng(seed)
    rows = [(item, side, year, rng.normal(0, 4000 if item in ("F7", "F5") else 12000))
            for item in ("F2", "F3", "F4", "F5", "F7", "F8") for side in ("ASS", "LIAB") for year in range(first, last + 1)]
    out = pd.DataFrame(rows, columns=["item", "side", "year", "value"])
    out.attrs["source"] = LABEL
    return out
