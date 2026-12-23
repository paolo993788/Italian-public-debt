"""AMECO, the annual macroeconomic database of the European Commission (DG ECFIN).

General government gross debt (excessive deficit procedure), real GDP and GDP deflator from 1960, on
the current basis of the national accounts. The last years of each vintage are forecasts of the
Commission.
"""

from __future__ import annotations

import zipfile

import pandas as pd

from .cache import cache_dir, download

AMECO_URL = "https://ec.europa.eu/economy_finance/db_indicators/ameco/documents/ameco0.zip"
# AMECO codes without the country prefix: general government gross debt (EDP, % of GDP),
# GDP at constant prices and the GDP price deflator.
AMECO_LONG_RUN = {"debt": "1.0.319.0.UDGG", "real_gdp": "1.1.0.0.OVGD", "deflator": "3.1.0.0.PVGD"}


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
                if row.startswith(prefixes):  # splits only the few lines that are needed
                    fields = _ameco_fields(row)
                    if fields[0] in wanted:
                        found[wanted[fields[0]]] = _ameco_values(_ameco_fields(header), fields)
    missing = [f"{country}.{codes[name]}" for name in codes if name not in found]
    if missing:
        raise KeyError(f"AMECO codes not found: {missing}")
    out = pd.DataFrame(found)[list(codes)].sort_index()
    out.index = out.index.astype(int).rename("year")
    out.attrs["source"] = "European Commission, AMECO"
    return out


def ameco_long_run(country="ITA", refresh=False) -> pd.DataFrame:
    """Debt (% of GDP), real GDP and GDP deflator from 1960: the series of `AMECO_LONG_RUN`."""
    return ameco(AMECO_LONG_RUN, country, refresh)
