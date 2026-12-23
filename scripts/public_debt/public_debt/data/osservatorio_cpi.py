"""Osservatorio CPI (Università Cattolica): Italy's public finances and GDP since 1861.

Workbook linked in https://osservatoriocpi.unicatt.it/risorse/serie-storiche.html. GDP and debt come
from the Bank of Italy, AMECO and Istat, budget balances from the IMF until 1979, then from the Bank
of Italy and Istat.
"""

from __future__ import annotations

import html
import re
import urllib.parse
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd

from .cache import cache_dir, download

OCPI_PAGE = "https://osservatoriocpi.unicatt.it/risorse/serie-storiche.html"
# Workbook of the Osservatorio CPI: identifier of a series -> name. Levels in EUR million (GDP at
# 2020 prices in real_gdp), balances in percent of GDP, residents on 1 January in thousands.
OCPI_SERIES = {
    "POP": "population",
    "A": "real_gdp",
    "B": "gdp",
    "C": "debt",
    "G": "primary_balance",
    "I": "interest",
    "W": "foreign_debt",
}
# Yearly averages by period, points of GDP: Cottarelli and Olmastroni (2025), tables 1 and 2.
PERIOD_AVERAGES = pd.DataFrame(
    {
        "primary deficit": [4.2, 3.0, -1.0, -4.6, -1.8, -1.2, -1.5, 3.7],
        "snowball": [-5.1, -0.4, 4.9, 2.7, 1.0, 4.5, 1.1, -1.8],
        "stock-flow adjustment": [2.7, 1.7, 1.7, 0.0, 0.1, 1.2, 0.2, -1.7],
        "change in debt": [1.8, 4.3, 5.6, -1.9, -0.8, 4.5, -0.2, 0.3],
    },
    index=[
        "1970-1981",
        "1982-1989",
        "1990-1994",
        "1995-2000",
        "2001-2007",
        "2008-2014",
        "2015-2019",
        "2020-2024",
    ],
)


def _workbook_rows(path: Path, sheet: str) -> list:
    """Rows of one sheet of an .xlsx workbook: dictionaries from column letters to texts."""
    main = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    link = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    with zipfile.ZipFile(path) as book:

        def parse(member):
            return ElementTree.fromstring(book.read(member))

        targets = {r.get("Id"): r.get("Target") for r in parse("xl/_rels/workbook.xml.rels")}
        sheets = {
            s.get("name"): targets[s.get(link)]
            for s in parse("xl/workbook.xml").iter(main + "sheet")
        }
        if sheet not in sheets:
            raise KeyError(f"sheet {sheet!r} not found; available: {sorted(sheets)}")
        shared = [
            "".join(t.text or "" for t in item.iter(main + "t"))
            for item in parse("xl/sharedStrings.xml")
        ]
        content = parse("xl/" + sheets[sheet].removeprefix("/xl/"))
    rows = []
    for row in content.iter(main + "row"):
        cells = {
            c.get("r").rstrip("0123456789"): (c.get("t"), c.findtext(main + "v"))
            for c in row.iter(main + "c")
        }
        rows.append({
            col: shared[int(v)] if kind == "s" else v
            for col, (kind, v) in cells.items()
            if v is not None
        })
    return rows


def historical_series(refresh=False) -> pd.DataFrame:
    """Italy's public finances and GDP since 1861, from the workbook of the Osservatorio CPI.

    The columns and units of `fiscal_dataset`, so that the functions of `accounting` apply
    unchanged, plus ``foreign_debt`` (debt in foreign currency, fraction of GDP), ``real_gdp`` (EUR
    million at 2020 prices) and ``population`` (thousands of residents on 1 January). The flows
    start in 1862.
    """
    folder = cache_dir("ocpi")
    path = folder / "serie_storiche.xlsx"
    if (
        refresh or not path.exists()
    ):  # the name of the file changes with every update: read it from the page
        page = download(OCPI_PAGE, folder / "serie-storiche.html").read_text(
            encoding="utf-8", errors="replace"
        )
        links = re.findall(r'href="([^"]+\.xlsx)"', page)
        if not links:
            raise ValueError(f"no workbook linked in {OCPI_PAGE}")
        download(
            urllib.parse.urljoin(
                OCPI_PAGE, urllib.parse.quote(html.unescape(links[0]), safe="/:%")
            ),
            path,
        )
    header, *rows = [r for r in _workbook_rows(path, "serie storiche") if r]
    years = {col: int(v) for col, v in header.items() if v.isdigit()}
    found = {
        OCPI_SERIES[key]: pd.Series({y: float(row[col]) for col, y in years.items() if col in row})
        for row in rows
        if (key := next(iter(row.values()))) in OCPI_SERIES
    }
    if missing := set(OCPI_SERIES.values()) - set(found):
        raise KeyError(f"series not found in the workbook: {sorted(missing)}")
    raw = pd.DataFrame(found).sort_index()
    out = pd.DataFrame({
        "debt": raw["debt"] / raw["gdp"],
        "primary_balance": raw["primary_balance"] / 100,
        "interest": raw["interest"] / 100,
    })
    out["balance"] = out["primary_balance"] - out["interest"]
    out["real_growth"], out["nominal_growth"] = (
        raw["real_gdp"].pct_change(),
        raw["gdp"].pct_change(),
    )
    out["inflation"] = (1 + out["nominal_growth"]) / (1 + out["real_growth"]) - 1
    out["effective_rate"] = out["interest"] * (1 + out["nominal_growth"]) / out["debt"].shift(1)
    out["foreign_debt"] = raw["foreign_debt"] / raw["gdp"]
    out[["real_gdp", "population"]] = raw[["real_gdp", "population"]]
    out.index.name = "year"
    out.attrs["source"] = "Osservatorio CPI on Bank of Italy, Istat, IMF and AMECO data"
    return out
