"""Official data on public finances and the macroeconomy.

Sources (free reuse with acknowledgement of the source):

* **Eurostat** dissemination API, JSON-stat format
  (https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<dataset>):
  - ``gov_10dd_edpt1``  government deficit and debt notified under the excessive
    deficit procedure (EDP): gross debt (GD), net lending/borrowing (B9),
    interest (D41PAY), % of GDP, general government (S13), from 1995;
  - ``nama_10_gdp``     GDP at current prices and real growth;
  - ``gov_10a_main``    revenue and expenditure of general government by ESA 2010 item;
  - ``gov_10a_exp``     expenditure by function (COFOG);
  - ``irt_lt_mcby_a``   10-year government bond yields (Maastricht criterion);
  - ``nama_10_pe``      population and employment (national accounts);
  - ``nama_10_a10_e``   hours worked by employed persons (all industries);
  - ``demo_pjanind``    population structure indicators (old-age dependency, share aged 15-64);
  - ``lfsi_emp_a``      employment rates;  ``rd_e_gerdtot`` R&D expenditure;
  - ``nasa_10_f_tr``    financial transactions of general government by instrument and
    side (assets, liabilities), EUR million, from 1995: the items below the line.
* **IMF DataMapper** API (https://www.imf.org/external/datamapper/api/v1/<indicator>/<country>),
  World Economic Outlook series such as GGXWDG_NGDP (gross debt, % of GDP; for Italy from 1988)
  and the *Public Finances in Modern History* dataset (Mauro, Romeu, Binder and Zaman, 2015):
  debt, primary balance, interest, revenue and primary expenditure in % of GDP, real growth and
  real long-term interest rate, for Italy from 1861-1862 (the API returns every country).
* **AMECO**, the annual macroeconomic database of the European Commission (DG ECFIN), bulk
  download (https://ec.europa.eu/economy_finance/db_indicators/ameco/documents/ameco0.zip):
  general government gross debt (EDP), real GDP and GDP deflator from 1960, on the current
  national-accounts basis; the last years of each vintage are Commission forecasts.
* **Osservatorio CPI** (Università Cattolica), historical series of Italy's public finances since 1861,
  workbook linked in https://osservatoriocpi.unicatt.it/risorse/serie-storiche.html: GDP and debt from the Bank
  of Italy, AMECO and Istat, budget balances from the IMF until 1979, the Bank of Italy and Istat.

Downloads are cached in ``data/raw/`` (ignored by Git); ``PUBLIC_DEBT_DATA_DIR`` changes
the base folder. Dataset and item codes are selected after download, and a missing code
raises an error that lists the available ones, so that changes in the source are easy to fix.

Units: fiscal ratios are returned as fractions of GDP (0.05 = 5%) and rates as decimals.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd

EUROSTAT_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}?{query}"
IMF_URL = "https://www.imf.org/external/datamapper/api/v1/{indicator}/{countries}"
AMECO_URL = "https://ec.europa.eu/economy_finance/db_indicators/ameco/documents/ameco0.zip"
OCPI_PAGE = "https://osservatoriocpi.unicatt.it/risorse/serie-storiche.html"
# Workbook of the Osservatorio CPI: identifier of a series -> name. Levels in EUR million (GDP at 2020 prices in
# real_gdp), balances in percent of GDP, residents on 1 January in thousands.
OCPI_SERIES = {"POP": "population", "A": "real_gdp", "B": "gdp", "C": "debt", "G": "primary_balance", "I": "interest",
               "W": "foreign_debt"}
# IMF Public Finances in Modern History: indicator code -> description (percent of GDP unless stated).
FPP_INDICATORS = {"d": "gross debt", "pb": "primary balance", "ie": "interest expenditure", "rev": "revenue",
                  "prim_exp": "primary expenditure", "rgc": "real GDP growth (percent)",
                  "rltir": "real long-term interest rate (percent)"}
# AMECO codes without the country prefix: general government gross debt (EDP, % of GDP),
# GDP at constant prices and the GDP price deflator.
AMECO_LONG_RUN = {"debt": "1.0.319.0.UDGG", "real_gdp": "1.1.0.0.OVGD", "deflator": "3.1.0.0.PVGD"}
USER_AGENT = "public-debt/0.1 (research scripts; https://github.com/paolo993788/Italian-public-debt)"
PEERS = ("IT", "DE", "FR", "ES", "EU27_2020")


def repository_root() -> Path:
    for base in (Path.cwd(), *Path.cwd().parents):
        if (base / "scripts" / "public_debt").is_dir():
            return base
    return Path(__file__).resolve().parents[3]


def cache_dir(source: str) -> Path:
    env = os.environ.get("PUBLIC_DEBT_DATA_DIR")
    path = (Path(env) if env else repository_root() / "data" / "raw") / source
    path.mkdir(parents=True, exist_ok=True)
    return path


def download(url: str, destination: Path, timeout: float = 120.0) -> Path:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = response.read()
    tmp = destination.with_suffix(destination.suffix + ".part")
    tmp.write_bytes(payload)
    tmp.replace(destination)
    return destination


# --------------------------------------------------------------------------- Eurostat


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
    pairs = ([(int(k), v) for k, v in values.items() if v is not None] if isinstance(values, dict)
             else [(i, v) for i, v in enumerate(values) if v is not None])
    flat = np.array([i for i, _ in pairs], dtype=np.int64)
    strides = np.cumprod([1] + sizes[::-1])[:-1][::-1]
    table = {dim: np.asarray(labels, dtype=object)[(flat // stride) % size]
             for dim, stride, size, labels in zip(dims, strides, sizes, codes)}
    table["value"] = np.array([v for _, v in pairs], dtype=float)
    return pd.DataFrame(table)


def eurostat_cache_path(dataset: str, **filters) -> Path:
    tag = "_".join(f"{k}-{'+'.join(v) if isinstance(v, (list, tuple)) else v}" for k, v in sorted(filters.items()))
    return cache_dir("eurostat") / f"{dataset}_{tag}.json"


def eurostat(dataset: str, refresh=False, **filters) -> pd.DataFrame:
    """Download (or read from cache) a Eurostat dataset; list-valued filters select several codes."""
    params = [("format", "JSON"), ("lang", "EN")]
    for key, value in sorted(filters.items()):
        for v in (value if isinstance(value, (list, tuple)) else [value]):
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
            raise KeyError(f"{dim}={missing} not found in {frame.attrs.get('source', 'dataset')}; "
                           f"available: {available[:60]}")
        out = out[out[dim].isin(wanted)]
    return out


def _series(frame, **codes) -> pd.Series:
    return select(frame, **codes).set_index("year")["value"].sort_index().astype(float)


def fiscal_dataset(geo="IT", refresh=False) -> pd.DataFrame:
    """Annual debt, balance, interest, growth and inflation for one country (fractions and decimals).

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
    out.index = out.index.astype(int)
    out.index.name = "year"
    out.attrs["source"] = f"Eurostat gov_10dd_edpt1 and nama_10_gdp, geo={geo}"
    return out


def real_growth(geos=PEERS, refresh=False) -> pd.DataFrame:
    """Real GDP growth by year and country (decimals), over the whole span of the national accounts.

    `fiscal_dataset` starts with the debt series, which for the EU27 is four years later than its growth series.
    """
    out = pd.DataFrame({geo: _series(eurostat("nama_10_gdp", refresh, geo=geo, na_item="B1GQ"), unit="CLV_PCH_PRE") / 100
                        for geo in geos})
    out.index = out.index.astype(int)
    out.index.name = "year"
    out.attrs["source"] = "Eurostat nama_10_gdp"
    return out


def government_accounts(geos=PEERS, refresh=False) -> pd.DataFrame:
    """Revenue and expenditure items of general government, % of GDP (long format: geo, item, year, value)."""
    frame = eurostat("gov_10a_main", refresh, geo=list(geos), unit="PC_GDP", sector="S13")
    out = frame.rename(columns={"na_item": "item"})[["geo", "item", "year", "value"]].dropna()
    out.attrs["source"] = "Eurostat gov_10a_main"
    return out


def cofog_expenditure(geos=PEERS, refresh=False) -> pd.DataFrame:
    """Total expenditure by COFOG function, % of GDP (long format: geo, cofog, year, value)."""
    frame = eurostat("gov_10a_exp", refresh, geo=list(geos), unit="PC_GDP", sector="S13", na_item="TE")
    out = frame.rename(columns={"cofog99": "cofog"})[["geo", "cofog", "year", "value"]].dropna()
    out.attrs["source"] = "Eurostat gov_10a_exp"
    return out


def bond_yields(geos=PEERS, refresh=False) -> pd.DataFrame:
    """Annual 10-year government bond yields (Maastricht criterion), percent, years x countries."""
    frame = eurostat("irt_lt_mcby_a", refresh, geo=[g for g in geos if not g.startswith("EU")])
    out = frame.pivot_table(index="year", columns="geo", values="value", aggfunc="last")
    out.index = out.index.astype(int)
    out.attrs["source"] = "Eurostat irt_lt_mcby_a"
    return out


def labour_and_population(geo="IT", refresh=False) -> pd.DataFrame:
    """Population, employment, hours worked, working-age share and real GDP index for growth accounting."""
    pe = eurostat("nama_10_pe", refresh, geo=geo)
    hw = eurostat("nama_10_a10_e", refresh, geo=geo, nace_r2="TOTAL", na_item="EMP_DC", unit="THS_HW")
    ind = eurostat("demo_pjanind", refresh, geo=geo)
    gdp = eurostat("nama_10_gdp", refresh, geo=geo, na_item="B1GQ")
    out = pd.DataFrame({
        "population": _series(pe, na_item="POP_NC", unit="THS_PER"),
        "employment": _series(pe, na_item="EMP_DC", unit="THS_PER"),
        "hours": _series(hw, na_item="EMP_DC", unit="THS_HW"),
        # share of the population aged 15-64 (the dataset publishes the 0-14 and 65+ shares)
        "working_age_share": 1 - (_series(ind, indic_de="PC_Y0_14") + _series(ind, indic_de="PC_Y65_MAX")) / 100,
    })
    growth = _series(gdp, unit="CLV_PCH_PRE") / 100
    out["real_gdp_index"] = (1 + growth.reindex(out.index).fillna(0)).cumprod()
    out = out.dropna()
    out.index = out.index.astype(int)
    out.attrs["source"] = f"Eurostat nama_10_pe, nama_10_a10_e, demo_pjanind, nama_10_gdp, geo={geo}"
    return out


def structural_indicators(geos=PEERS, refresh=False) -> dict:
    """Employment rate 20-64 (total and women), old-age dependency ratio and R&D intensity (percent)."""
    emp = eurostat("lfsi_emp_a", refresh, geo=list(geos), indic_em="EMP_LFS", age="Y20-64", unit="PC_POP")
    dep = eurostat("demo_pjanind", refresh, geo=list(geos), indic_de="OLDDEP1")
    rd = eurostat("rd_e_gerdtot", refresh, geo=list(geos), sectperf="TOTAL", unit="PC_GDP")

    def wide(frame, **codes):
        f = select(frame, **codes) if codes else frame
        w = f.pivot_table(index="year", columns="geo", values="value", aggfunc="last")
        w.index = w.index.astype(int)
        return w

    return {"employment_rate": wide(emp, sex="T"), "female_employment_rate": wide(emp, sex="F"),
            "old_age_dependency": wide(dep), "rd_intensity": wide(rd)}


def government_financial_transactions(geo="IT", refresh=False) -> pd.DataFrame:
    """Financial transactions of general government (consolidated), EUR million, long format.

    Columns: item (ESA 2010 instrument, e.g. F4 loans, F5 equity, F7 financial derivatives, F8 other
    accounts), side (ASS = net acquisition of assets, LIAB = net incurrence of liabilities), year, value.
    """
    frame = eurostat("nasa_10_f_tr", refresh, geo=geo, sector="S13", unit="MIO_EUR", co_nco="CO")
    out = frame.rename(columns={"na_item": "item", "finpos": "side"})[["item", "side", "year", "value"]].dropna()
    out["year"] = out["year"].astype(int)
    out.attrs["source"] = f"Eurostat nasa_10_f_tr, S13 consolidated, geo={geo}"
    return out.reset_index(drop=True)


# --------------------------------------------------------------------------- IMF and historical series


def imf_series(indicator: str, country="ITA", refresh=False) -> pd.Series:
    """One IMF DataMapper series (World Economic Outlook and other datasets) by year."""
    path = cache_dir("imf") / f"{indicator}_{country}.json"
    if refresh or not path.exists():
        download(IMF_URL.format(indicator=indicator, countries=country), path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    values = payload.get("values", {}).get(indicator, {}).get(country)
    if not values:
        raise KeyError(f"IMF DataMapper returned no data for {indicator}/{country}")
    s = pd.Series({int(k): float(v) for k, v in values.items() if v is not None}).sort_index()
    s.index.name = "year"
    s.attrs["source"] = f"IMF DataMapper, {indicator}"
    return s


def imf_panel(indicator: str, countries, refresh=False) -> pd.DataFrame:
    """One IMF DataMapper indicator for several countries (ISO-3 codes), years x countries."""
    countries = list(countries)
    path = cache_dir("imf") / f"{indicator}_{'-'.join(countries)}.json"
    if refresh or not path.exists():
        download(IMF_URL.format(indicator=indicator, countries="/".join(countries)), path)
    values = json.loads(path.read_text(encoding="utf-8")).get("values", {}).get(indicator, {})
    missing = [c for c in countries if not values.get(c)]
    if missing:
        raise KeyError(f"IMF DataMapper returned no {indicator} data for {missing}")
    out = pd.DataFrame({c: pd.Series({int(k): float(v) for k, v in values[c].items() if v is not None})
                        for c in countries}).sort_index()
    out.index.name = "year"
    out.attrs["source"] = f"IMF DataMapper, {indicator}"
    return out


def public_finances_in_modern_history(country="ITA", refresh=False) -> pd.DataFrame:
    """IMF Public Finances in Modern History for one country, years x FPP_INDICATORS (percent).

    The dataset splices national sources: for Italy the flows refer to central government until
    1967 and to general government from 1968, and the ratios before 1995 use an older GDP basis
    (see ``history.coverage_breaks`` and ``history.long_run_fiscal``).
    """
    out = pd.DataFrame({k: imf_series(k, country, refresh) for k in FPP_INDICATORS}).sort_index()
    out.index.name = "year"
    out.attrs["source"] = "IMF, Public Finances in Modern History (Mauro et al., 2015)"
    return out


def _ameco_fields(row: bytes) -> list:
    return [x.strip() for x in row.decode("latin-1").split(";")]


def _ameco_values(header: list, fields: list) -> pd.Series:
    years = {i: int(h) for i, h in enumerate(header) if h.isdigit()}
    values = {}
    for i, year in years.items():
        try:
            values[year] = float(fields[i])
        except (IndexError, ValueError):  # "NA" marks a missing value
            continue
    return pd.Series(values, dtype=float)


def ameco(codes: dict, country="ITA", refresh=False) -> pd.DataFrame:
    """Annual AMECO series for one country, years x names.

    ``codes`` maps a column name to an AMECO code without the country prefix, for example
    ``{"deflator": "3.1.0.0.PVGD"}`` (see AMECO_LONG_RUN). The bulk archive (about 7 MB) is
    downloaded once and cached; a code that is not found raises an error.
    """
    path = cache_dir("ameco") / "ameco0.zip"
    if refresh or not path.exists():
        download(AMECO_URL, path, timeout=600)
    wanted = {f"{country}.{code}": name for name, code in codes.items()}
    prefixes = tuple(code.encode("latin-1") for code in wanted)
    found = {}
    with zipfile.ZipFile(path) as archive:
        for member in archive.namelist():
            header, *rows = archive.read(member).splitlines() or [b""]
            for row in rows:
                if row.startswith(prefixes):              # splits only the few lines that are needed
                    fields = _ameco_fields(row)
                    if fields[0] in wanted:
                        found[wanted[fields[0]]] = _ameco_values(_ameco_fields(header), fields)
    missing = [f"{country}.{codes[name]}" for name in codes if name not in found]
    if missing:
        raise KeyError(f"AMECO codes not found: {missing}")
    out = pd.DataFrame(found)[list(codes)].sort_index()
    out.index = out.index.astype(int)
    out.index.name = "year"
    out.attrs["source"] = "European Commission, AMECO"
    return out


def _workbook_rows(path: Path, sheet: str) -> list:
    """Rows of one sheet of an .xlsx workbook, as dictionaries from column letters to values (text)."""
    main = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    link = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    with zipfile.ZipFile(path) as book:
        def parse(member):
            return ElementTree.fromstring(book.read(member))
        targets = {r.get("Id"): r.get("Target") for r in parse("xl/_rels/workbook.xml.rels")}
        sheets = {s.get("name"): targets[s.get(link)] for s in parse("xl/workbook.xml").iter(main + "sheet")}
        if sheet not in sheets:
            raise KeyError(f"sheet {sheet!r} not found; available: {sorted(sheets)}")
        shared = ["".join(t.text or "" for t in item.iter(main + "t")) for item in parse("xl/sharedStrings.xml")]
        content = parse("xl/" + sheets[sheet].removeprefix("/xl/"))
    rows = []
    for row in content.iter(main + "row"):
        cells = {c.get("r").rstrip("0123456789"): (c.get("t"), c.findtext(main + "v")) for c in row.iter(main + "c")}
        rows.append({col: shared[int(v)] if kind == "s" else v for col, (kind, v) in cells.items() if v is not None})
    return rows


def historical_series(refresh=False) -> pd.DataFrame:
    """Italy's public finances and GDP since 1861, from the workbook of the Osservatorio CPI.

    The columns and units of `fiscal_dataset`, so that the functions of `accounting` apply unchanged, plus
    ``foreign_debt`` (debt in foreign currency, fraction of GDP), ``real_gdp`` (EUR million at 2020 prices) and
    ``population`` (thousands of residents on 1 January). The flows start in 1862.
    """
    folder = cache_dir("ocpi")
    path = folder / "serie_storiche.xlsx"
    if refresh or not path.exists():                # the name of the file changes with every update: read it from the page
        page = download(OCPI_PAGE, folder / "serie-storiche.html").read_text(encoding="utf-8", errors="replace")
        links = re.findall(r'href="([^"]+\.xlsx)"', page)
        if not links:
            raise ValueError(f"no workbook linked in {OCPI_PAGE}")
        download(urllib.parse.urljoin(OCPI_PAGE, urllib.parse.quote(html.unescape(links[0]), safe="/:%")), path)
    header, *rows = [r for r in _workbook_rows(path, "serie storiche") if r]
    years = {col: int(v) for col, v in header.items() if v.isdigit()}
    found = {OCPI_SERIES[key]: pd.Series({y: float(row[col]) for col, y in years.items() if col in row})
             for row in rows if (key := next(iter(row.values()))) in OCPI_SERIES}
    if missing := set(OCPI_SERIES.values()) - set(found):
        raise KeyError(f"series not found in the workbook: {sorted(missing)}")
    raw = pd.DataFrame(found).sort_index()
    out = pd.DataFrame({"debt": raw["debt"] / raw["gdp"], "primary_balance": raw["primary_balance"] / 100,
                        "interest": raw["interest"] / 100})
    out["balance"] = out["primary_balance"] - out["interest"]
    out["real_growth"], out["nominal_growth"] = raw["real_gdp"].pct_change(), raw["gdp"].pct_change()
    out["inflation"] = (1 + out["nominal_growth"]) / (1 + out["real_growth"]) - 1
    out["effective_rate"] = out["interest"] * (1 + out["nominal_growth"]) / out["debt"].shift(1)
    out["foreign_debt"] = raw["foreign_debt"] / raw["gdp"]
    out[["real_gdp", "population"]] = raw[["real_gdp", "population"]]
    out.index.name = "year"
    out.attrs["source"] = "Osservatorio CPI on Bank of Italy, Istat, IMF and AMECO data"
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="Download the official datasets used by the notebooks.")
    parser.add_argument("--geo", default="IT")
    args = parser.parse_args(argv)
    fiscal = fiscal_dataset(args.geo, refresh=True)
    print(f"Fiscal dataset {args.geo}: {fiscal.index.min()}-{fiscal.index.max()}")
    government_accounts(refresh=True)
    cofog_expenditure(refresh=True)
    bond_yields(refresh=True)
    labour_and_population(args.geo, refresh=True)
    structural_indicators(refresh=True)
    government_financial_transactions(args.geo, refresh=True)
    print(f"Eurostat datasets cached in {cache_dir('eurostat')}")
    long_run = historical_series(refresh=True)
    print(f"Historical series: {long_run.index.min()}-{long_run.index.max()}")


if __name__ == "__main__":
    main()
