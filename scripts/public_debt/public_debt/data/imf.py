"""International Monetary Fund: series of the DataMapper API, by indicator and country.

https://www.imf.org/external/datamapper/api/v1/<indicator>/<country>

- World Economic Outlook, such as GGXWDG_NGDP: gross debt, % of GDP, for Italy from 1988.
- *Public Finances in Modern History* (Mauro, Romeu, Binder and Zaman, 2015): debt, primary balance,
  interest, revenue and primary expenditure, % of GDP, real growth and real long-term interest rate,
  for Italy from 1861-1862.
"""

from __future__ import annotations

import json
import warnings

import pandas as pd

from .cache import cache_dir, download

IMF_URL = "https://www.imf.org/external/datamapper/api/v1/{indicator}/{countries}"
# IMF Public Finances in Modern History: indicator code -> description (percent of GDP unless
# stated).
FPP_INDICATORS = {
    "d": "gross debt",
    "pb": "primary balance",
    "ie": "interest expenditure",
    "rev": "revenue",
    "prim_exp": "primary expenditure",
    "rgc": "real GDP growth (percent)",
    "rltir": "real long-term interest rate (percent)",
}
COUNTRIES = {  # advanced economies compared in notebook 6, ISO-3 codes
    "ITA": "Italy",
    "GRC": "Greece",
    "PRT": "Portugal",
    "ESP": "Spain",
    "IRL": "Ireland",
    "BEL": "Belgium",
    "NLD": "Netherlands",
    "DEU": "Germany",
    "FRA": "France",
    "AUT": "Austria",
    "DNK": "Denmark",
    "SWE": "Sweden",
    "FIN": "Finland",
    "GBR": "United Kingdom",
    "USA": "United States",
    "CAN": "Canada",
    "JPN": "Japan",
}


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
    out = pd.DataFrame({
        c: pd.Series({int(k): float(v) for k, v in values[c].items() if v is not None})
        for c in countries
    }).sort_index()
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


def debt_projection(first: int, country="ITA") -> pd.Series:
    """Gross debt from a year on in the World Economic Outlook, % of GDP.

    It is empty if the IMF does not answer.

    The projection completes the charts of the observed debt, which do not depend on it.
    """
    try:
        return imf_series("GGXWDG_NGDP", country).loc[first:]
    except (OSError, KeyError, ValueError) as error:
        warnings.warn(f"IMF projection not available: {error}", RuntimeWarning, stacklevel=2)
        return pd.Series(dtype=float)
