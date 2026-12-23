"""Eurostat: government finance statistics, national accounts, yields and labour market.

Dissemination API, JSON-stat format:
https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<dataset>

- `gov_10dd_edpt1`: debt (GD), net lending (B9) and interest (D41PAY) of general government, % of
  GDP, from 1995.
- `nama_10_gdp`: GDP at current prices and real growth.
- `gov_10a_main` and `gov_10a_exp`: revenue and expenditure by ESA 2010 item, expenditure by
  function (COFOG).
- `irt_lt_mcby_a`: 10-year government bond yields (Maastricht criterion).
- `nama_10_pe`, `nama_10_a10_e`, `demo_pjanind`: population, employment, hours worked and age
  structure.
- `lfsi_emp_a`, `rd_e_gerdtot`: employment rates, expenditure on research and development.
- `nasa_10_f_tr`: financial transactions of general government by instrument, EUR million, from
  1995.

Codes are selected after the download, and a missing code raises an error that lists the available
ones, so that changes in the source are easy to follow. Fiscal ratios are returned as fractions of
GDP (0.05 = 5%) and rates as decimals.
"""

from __future__ import annotations

import json
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd

from .cache import cache_dir, download

EUROSTAT_URL = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}?{query}"
)
PEERS = ("IT", "DE", "FR", "ES", "EU27_2020")
NAMES = {"IT": "Italy", "DE": "Germany", "FR": "France", "ES": "Spain", "EU27_2020": "EU27"}
ITEMS = {  # ESA 2010 codes of revenue and expenditure used in notebook 2
    "TR": "total revenue",
    "TE": "total expenditure",
    "D41PAY": "interest",
    "D1PAY": "compensation of employees",
    "P2": "intermediate consumption",
    "D62PAY": "social benefits in cash (mainly pensions)",
    "D632PAY": "social transfers in kind via market producers",
    "D3PAY": "subsidies",
    "P51G": "gross fixed capital formation (public investment)",
    "D2REC": "taxes on production and imports (VAT, excise...)",
    "D5REC": "current taxes on income and wealth",
    "D61REC": "net social contributions",
    "D91REC": "capital taxes",
}
COFOG = {  # functions of government, with the groups of interest and social protection
    "GF01": "general public services",
    "GF0107": "public debt interest",
    "GF02": "defence",
    "GF03": "public order and safety",
    "GF04": "economic affairs",
    "GF05": "environmental protection",
    "GF06": "housing and community",
    "GF07": "health",
    "GF08": "recreation, culture, religion",
    "GF09": "education",
    "GF10": "social protection",
    "GF1001": "sickness and disability",
    "GF1002": "old-age pensions",
    "GF1003": "survivors",
    "GF1004": "family and children",
    "GF1005": "unemployment",
}


# --------------------------------------------------------------------------- downloads


def parse_jsonstat(obj: dict) -> pd.DataFrame:
    """Convert a JSON-stat 2.0 dataset into a long table (one column per dimension + value)."""
    dims, sizes = obj["id"], obj["size"]
    codes = []
    for dim in dims:
        index = obj["dimension"][dim]["category"]["index"]
        if isinstance(index, list):
            codes.append(index)
        else:
            ordered = [None] * len(index)
            for code, pos in index.items():
                ordered[pos] = code
            codes.append(ordered)
    values = obj["value"]
    pairs = (
        [(int(k), v) for k, v in values.items() if v is not None]
        if isinstance(values, dict)
        else [(i, v) for i, v in enumerate(values) if v is not None]
    )
    flat = np.array([i for i, _ in pairs], dtype=np.int64)
    strides = np.cumprod([1] + sizes[::-1])[:-1][::-1]
    table = {
        dim: np.asarray(labels, dtype=object)[(flat // stride) % size]
        for dim, stride, size, labels in zip(dims, strides, sizes, codes)
    }
    table["value"] = np.array([v for _, v in pairs], dtype=float)
    return pd.DataFrame(table)


def eurostat_cache_path(dataset: str, **filters) -> Path:
    """File of a dataset and of the filters used to download it."""
    tag = "_".join(
        f"{k}-{'+'.join(v) if isinstance(v, (list, tuple)) else v}"
        for k, v in sorted(filters.items())
    )
    return cache_dir("eurostat") / f"{dataset}_{tag}.json"


def eurostat(dataset: str, refresh=False, **filters) -> pd.DataFrame:
    """Download, or read from the cache, a dataset; list-valued filters select several codes."""
    params = [("format", "JSON"), ("lang", "EN")]
    for key, value in sorted(filters.items()):
        for v in value if isinstance(value, (list, tuple)) else [value]:
            params.append((key, v))
    path = eurostat_cache_path(dataset, **filters)
    if refresh or not path.exists():
        download(EUROSTAT_URL.format(dataset=dataset, query=urllib.parse.urlencode(params)), path)
    frame = parse_jsonstat(json.loads(path.read_text(encoding="utf-8")))
    frame["year"] = pd.to_numeric(frame["time"].str[:4], errors="coerce").astype("Int64")
    frame.attrs["source"] = f"Eurostat, {dataset}"
    return frame


def select(frame: pd.DataFrame, **codes) -> pd.DataFrame:
    """Rows matching dimension codes; a missing code raises an error listing the available ones."""
    out = frame
    for dim, code in codes.items():
        wanted = code if isinstance(code, (list, tuple)) else [code]
        available = sorted(out[dim].dropna().unique())
        missing = [c for c in wanted if c not in available]
        if missing:
            raise KeyError(
                f"{dim}={missing} not found in {frame.attrs.get('source', 'dataset')}; available: "
                f"{available[:60]}"
            )
        out = out[out[dim].isin(wanted)]
    return out


def _series(frame, **codes) -> pd.Series:
    return select(frame, **codes).set_index("year")["value"].sort_index().astype(float)


# --------------------------------------------------------------------------- government accounts


def fiscal_dataset(geo="IT", refresh=False) -> pd.DataFrame:
    """Annual debt, balance, interest, growth and inflation of one country, decimals.

    Columns: debt, balance, interest, primary_balance (= balance + interest), real_growth,
    nominal_growth, inflation (GDP deflator), nominal_gdp (million units of national currency:
    EUR for euro-area members, converted at the irrevocable rate before 1999), effective_rate
    (interest paid over the previous year's debt).

    Nominal growth is computed in national currency (CP_MNAC). The euro series CP_MEUR converts
    the former currencies at each year's ECU market rate before 1999, which adds exchange-rate
    movements to growth: for Italy it shows nominal GDP up 15.0% in 1996 instead of 5.8%. The
    euro series is used only where the national-currency series is missing.
    """
    edp = eurostat("gov_10dd_edpt1", refresh, geo=geo, unit="PC_GDP", sector="S13")
    gdp = eurostat("nama_10_gdp", refresh, geo=geo, na_item="B1GQ")
    out = pd.DataFrame({
        "debt": _series(edp, na_item="GD") / 100,
        "balance": _series(edp, na_item="B9") / 100,
        "interest": _series(edp, na_item="D41PAY") / 100,
    })
    nominal = _series(gdp, unit="CP_MNAC" if "CP_MNAC" in set(gdp["unit"]) else "CP_MEUR")
    real_growth = _series(gdp, unit="CLV_PCH_PRE") / 100
    out["nominal_gdp"] = nominal
    out["nominal_growth"] = nominal.pct_change()
    out["real_growth"] = real_growth
    out["inflation"] = (1 + out["nominal_growth"]) / (1 + out["real_growth"]) - 1
    out["primary_balance"] = out["balance"] + out["interest"]
    out["effective_rate"] = out["interest"] * (1 + out["nominal_growth"]) / out["debt"].shift(1)
    out = out.dropna(subset=["debt"]).sort_index()
    out.index = out.index.astype(int).rename("year")
    out.attrs["source"] = f"Eurostat gov_10dd_edpt1 and nama_10_gdp, geo={geo}"
    return out


def government_accounts(geos=PEERS, refresh=False) -> pd.DataFrame:
    """Revenue and expenditure items of general government, % of GDP.

    Long format: geo, item, year, value.
    """
    frame = eurostat("gov_10a_main", refresh, geo=list(geos), unit="PC_GDP", sector="S13")
    out = frame.rename(columns={"na_item": "item"})[["geo", "item", "year", "value"]].dropna()
    out.attrs["source"] = "Eurostat gov_10a_main"
    return out


def cofog_expenditure(geos=PEERS, refresh=False) -> pd.DataFrame:
    """Total expenditure by COFOG function, % of GDP.

    Long format: geo, cofog, year, value.
    """
    frame = eurostat(
        "gov_10a_exp", refresh, geo=list(geos), unit="PC_GDP", sector="S13", na_item="TE"
    )
    out = frame.rename(columns={"cofog99": "cofog"})[["geo", "cofog", "year", "value"]].dropna()
    out.attrs["source"] = "Eurostat gov_10a_exp"
    return out


def government_financial_transactions(geo="IT", refresh=False) -> pd.DataFrame:
    """Financial transactions of general government (consolidated), EUR million, long format.

    Columns: item (ESA 2010 instrument, e.g. F4 loans, F5 equity, F7 financial derivatives, F8 other
    accounts), side (ASS = net acquisition of assets, LIAB = net incurrence of liabilities), year,
    value.
    """
    frame = eurostat("nasa_10_f_tr", refresh, geo=geo, sector="S13", unit="MIO_EUR", co_nco="CO")
    out = frame.rename(columns={"na_item": "item", "finpos": "side"})[
        ["item", "side", "year", "value"]
    ].dropna()
    out["year"] = out["year"].astype(int)
    out.attrs["source"] = f"Eurostat nasa_10_f_tr, S13 consolidated, geo={geo}"
    return out.reset_index(drop=True)


def bond_yields(geos=PEERS, refresh=False) -> pd.DataFrame:
    """Annual 10-year government bond yields (Maastricht criterion), percent, years x countries."""
    frame = eurostat("irt_lt_mcby_a", refresh, geo=[g for g in geos if not g.startswith("EU")])
    out = frame.pivot_table(index="year", columns="geo", values="value", aggfunc="last")
    out.index = out.index.astype(int)
    out.attrs["source"] = "Eurostat irt_lt_mcby_a"
    return out


def panel_dataset(geos, refresh=False) -> pd.DataFrame:
    """Debt, balances, interest, growth, nominal GDP and 10-year yield of several countries.

    Long format: geo, year and one column for each variable.
    """
    geos = list(geos)
    edp = eurostat(
        "gov_10dd_edpt1",
        refresh,
        geo=geos,
        unit="PC_GDP",
        sector="S13",
        na_item=["GD", "B9", "D41PAY"],
    )
    # In national currency, like `fiscal_dataset`.
    gdp = eurostat(
        "nama_10_gdp", refresh, geo=geos, na_item="B1GQ", unit=["CLV_PCH_PRE", "CP_MNAC"]
    )
    yld = eurostat("irt_lt_mcby_a", refresh, geo=geos)
    fiscal = edp.pivot_table(index=["geo", "year"], columns="na_item", values="value") / 100
    macro = gdp.pivot_table(index=["geo", "year"], columns="unit", values="value")
    yields = yld.set_index(["geo", "year"])["value"].groupby(level=[0, 1]).last()
    panel = pd.DataFrame({
        "debt": fiscal["GD"],
        "balance": fiscal["B9"],
        "interest": fiscal["D41PAY"],
    })
    panel["primary_balance"] = panel["balance"] + panel["interest"]
    panel = panel.join(
        pd.DataFrame({"real_growth": macro["CLV_PCH_PRE"] / 100, "nominal_gdp": macro["CP_MNAC"]}),
        how="left",
    )
    panel["yield"] = yields.reindex(panel.index)
    panel = (
        panel
        .reset_index()
        .astype({"year": int})
        .sort_values(["geo", "year"])
        .reset_index(drop=True)
    )
    panel.attrs["source"] = "Eurostat gov_10dd_edpt1, nama_10_gdp, irt_lt_mcby_a"
    return panel


# --------------------------------------------------------------------------- growth and labour


def real_growth(geos=PEERS, refresh=False) -> pd.DataFrame:
    """Real GDP growth by year and country (decimals), over the whole span of the national accounts.

    `fiscal_dataset` starts with the debt series, which for the EU27 is four years later than its
    growth series.
    """
    out = pd.DataFrame({
        geo: _series(eurostat("nama_10_gdp", refresh, geo=geo, na_item="B1GQ"), unit="CLV_PCH_PRE")
        / 100
        for geo in geos
    })
    out.index = out.index.astype(int).rename("year")
    out.attrs["source"] = "Eurostat nama_10_gdp"
    return out


def labour_and_population(geo="IT", refresh=False) -> pd.DataFrame:
    """Population, employment, hours, working-age share and real GDP index of one country."""
    pe = eurostat("nama_10_pe", refresh, geo=geo)
    hw = eurostat(
        "nama_10_a10_e", refresh, geo=geo, nace_r2="TOTAL", na_item="EMP_DC", unit="THS_HW"
    )
    ind = eurostat("demo_pjanind", refresh, geo=geo)
    gdp = eurostat("nama_10_gdp", refresh, geo=geo, na_item="B1GQ")
    out = pd.DataFrame({
        "population": _series(pe, na_item="POP_NC", unit="THS_PER"),
        "employment": _series(pe, na_item="EMP_DC", unit="THS_PER"),
        "hours": _series(hw, na_item="EMP_DC", unit="THS_HW"),
        # share of the population aged 15-64 (the dataset publishes the 0-14 and 65+ shares)
        "working_age_share": 1
        - (_series(ind, indic_de="PC_Y0_14") + _series(ind, indic_de="PC_Y65_MAX")) / 100,
    })
    growth = _series(gdp, unit="CLV_PCH_PRE") / 100
    out["real_gdp_index"] = (1 + growth.reindex(out.index).fillna(0)).cumprod()
    out = out.dropna()
    out.index = out.index.astype(int)
    out.attrs["source"] = (
        f"Eurostat nama_10_pe, nama_10_a10_e, demo_pjanind, nama_10_gdp, geo={geo}"
    )
    return out


def structural_indicators(geos=PEERS, refresh=False) -> dict:
    """Employment rates 20-64, old-age dependency ratio and R&D intensity, percent.

    Returns years x countries tables; the employment rate is given in total and for women.
    """
    emp = eurostat(
        "lfsi_emp_a", refresh, geo=list(geos), indic_em="EMP_LFS", age="Y20-64", unit="PC_POP"
    )
    dep = eurostat("demo_pjanind", refresh, geo=list(geos), indic_de="OLDDEP1")
    rd = eurostat("rd_e_gerdtot", refresh, geo=list(geos), sectperf="TOTAL", unit="PC_GDP")

    def wide(frame, **codes):
        f = select(frame, **codes) if codes else frame
        w = f.pivot_table(index="year", columns="geo", values="value", aggfunc="last")
        w.index = w.index.astype(int)
        return w

    return {
        "employment_rate": wide(emp, sex="T"),
        "female_employment_rate": wide(emp, sex="F"),
        "old_age_dependency": wide(dep),
        "rd_intensity": wide(rd),
    }
