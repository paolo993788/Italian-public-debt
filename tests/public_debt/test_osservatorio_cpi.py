"""Series since 1861 of the Osservatorio CPI, from a small workbook like the official one."""

import zipfile

import numpy as np
import pytest

from public_debt.data import cache, osservatorio_cpi, synthetic

SCHEMAS = "http://schemas.openxmlformats.org"
SERIES = [
    ["ID", "SERIE", "UNITA", 1861, 1862, 1863],
    ["POP", "Popolazione", "migliaia", 26000.0, 26100.0, 26200.0],
    ["A", "Pil reale", "milioni", 60000.0, 61200.0, 61200.0],
    ["A bis", "Pil reale pro capite", "euro", 2300.0, 2340.0, 2330.0],
    ["B", "Pil nominale", "milioni", 4.0, 4.488, 4.488],
    ["C", "Debito", "milioni", 2.0, 2.244, 2.6928],
    ["G", "Saldo primario", "% Pil", None, -2.0, 1.0],
    ["I", "Interessi", "% Pil", None, 2.5, 3.0],
    ["W", "Debito in valuta estera", "milioni", 0.4, 0.4488, 0.0],
]


def write_workbook(path, rows, sheet="serie storiche"):
    """An .xlsx file with an empty sheet and `rows` in the second one.

    As in the files of Excel, the texts are in a table of their own, here in two parts each, and the
    cells have their numbers.
    """
    main = f"{SCHEMAS}/spreadsheetml/2006/main"
    link = f"{SCHEMAS}/officeDocument/2006/relationships"
    texts = [value for row in rows for value in row if isinstance(value, str)]

    def cell(name, value):
        if value is None:
            return f'<c r="{name}"/>'
        if isinstance(value, str):
            return f'<c r="{name}" t="s"><v>{texts.index(value)}</v></c>'
        return f'<c r="{name}"><v>{value!r}</v></c>'

    lines = [
        f'<row r="{r}">{"".join(cell(f"{chr(65 + c)}{r}", v) for c, v in enumerate(row))}</row>'
        for r, row in enumerate(rows, start=2)
    ]
    shared = [f"<si><r><t>{t[:2]}</t></r><r><t>{t[2:]}</t></r></si>" for t in texts]
    members = {
        "xl/workbook.xml": f'<workbook xmlns="{main}" xmlns:r="{link}"><sheets>'
        f'<sheet name="notes" r:id="rId1"/><sheet name="{sheet}" r:id="rId2"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": "<Relationships>"
        '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Target="/xl/worksheets/sheet2.xml"/></Relationships>',
        "xl/sharedStrings.xml": f'<sst xmlns="{main}">{"".join(shared)}</sst>',
        "xl/worksheets/sheet1.xml": f'<worksheet xmlns="{main}"/>',
        "xl/worksheets/sheet2.xml": f'<worksheet xmlns="{main}">'
        f"<sheetData>{''.join(lines)}</sheetData></worksheet>",
    }
    with zipfile.ZipFile(path, "w") as book:
        for name, content in members.items():
            book.writestr(name, content)


def test_series_from_the_cached_workbook(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    path = cache.cache_dir("ocpi") / "serie_storiche.xlsx"
    write_workbook(path, SERIES)
    table = osservatorio_cpi.historical_series()
    assert list(table.index) == [1861, 1862, 1863]
    assert list(table) == list(synthetic.historical_series())
    np.testing.assert_allclose(table["debt"], [0.5, 0.5, 0.6])
    np.testing.assert_allclose(table["foreign_debt"], [0.1, 0.1, 0.0], atol=1e-15)
    levels = ["debt", "foreign_debt", "real_gdp", "population"]
    assert table.loc[1861].drop(levels).isna().all()  # the flows start in 1862
    year = table.loc[1862]
    assert year["real_growth"] == pytest.approx(0.02) and year["inflation"] == pytest.approx(0.10)
    assert year["balance"] == pytest.approx(-0.045)
    interest = np.array([0.025, 0.03]) * 4.488
    np.testing.assert_allclose(table["effective_rate"].loc[1862:], interest / [2.0, 2.244])


def test_a_missing_series_or_sheet_is_reported(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    path = cache.cache_dir("ocpi") / "serie_storiche.xlsx"
    write_workbook(path, SERIES[:-1])
    with pytest.raises(KeyError, match="not found in the workbook.*foreign_debt"):
        osservatorio_cpi.historical_series()
    write_workbook(path, SERIES, sheet="altro")
    with pytest.raises(KeyError, match="serie storiche"):
        osservatorio_cpi.historical_series()


def test_the_current_workbook_is_found_on_the_page(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    page = '<a href="/dam/note.pdf">note</a> <a href="/dam/ocpi-A &amp; B marzo 2026.xlsx">file</a>'
    asked = []

    def download(url, destination, timeout=120.0):
        asked.append(url)
        if url == osservatorio_cpi.OCPI_PAGE:
            destination.write_text(page, encoding="utf-8")
        else:
            write_workbook(destination, SERIES)
        return destination

    monkeypatch.setattr(osservatorio_cpi, "download", download)
    osservatorio_cpi.historical_series()
    osservatorio_cpi.historical_series()  # the second call reads the cache
    folder = "https://osservatoriocpi.unicatt.it/dam/"
    assert asked == [osservatorio_cpi.OCPI_PAGE, f"{folder}ocpi-A%20%26%20B%20marzo%202026.xlsx"]
    page = "no file"
    with pytest.raises(ValueError, match="no workbook"):
        osservatorio_cpi.historical_series(refresh=True)
