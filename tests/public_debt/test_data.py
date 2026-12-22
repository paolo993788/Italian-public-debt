"""Eurostat and IMF parsers and the offline assembly of the fiscal dataset."""

import json

import numpy as np
import pytest

from public_debt import data


def jsonstat(dims, sizes, codes, values):
    return {"version": "2.0", "class": "dataset", "id": dims, "size": sizes,
            "dimension": {d: {"category": {"index": {c: i for i, c in enumerate(cs)}}} for d, cs in zip(dims, codes)},
            "value": {str(k): v for k, v in values.items()}}


def test_parse_and_select():
    doc = jsonstat(["na_item", "time"], [2, 2], [["GD", "B9"], ["2022", "2023"]], {0: 140.0, 1: 135.0, 2: -8.0})
    frame = data.parse_jsonstat(doc)
    assert len(frame) == 3
    with pytest.raises(KeyError, match="available"):
        data.select(frame, na_item="D41PAY")


def test_fiscal_dataset_from_cached_files(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    years = ["2021", "2022", "2023"]
    edp = jsonstat(["unit", "sector", "na_item", "geo", "time"], [1, 1, 3, 1, 3],
                   [["PC_GDP"], ["S13"], ["GD", "B9", "D41PAY"], ["IT"], years],
                   {0: 150.0, 1: 140.0, 2: 135.0, 3: -9.0, 4: -8.0, 5: -7.0, 6: 3.5, 7: 4.2, 8: 3.8})
    gdp = jsonstat(["unit", "na_item", "geo", "time"], [2, 1, 1, 3], [["CP_MEUR", "CLV_PCH_PRE"], ["B1GQ"], ["IT"], years],
                   {0: 1800000.0, 1: 1950000.0, 2: 2100000.0, 3: 8.0, 4: 4.0, 5: 1.0})
    data.eurostat_cache_path("gov_10dd_edpt1", geo="IT", unit="PC_GDP", sector="S13").write_text(json.dumps(edp))
    data.eurostat_cache_path("nama_10_gdp", geo="IT", na_item="B1GQ").write_text(json.dumps(gdp))
    f = data.fiscal_dataset("IT")
    assert f.loc[2023, "primary_balance"] == pytest.approx(-0.07 + 0.038)
    gamma = 2100000.0 / 1950000.0 - 1
    assert f.loc[2023, "nominal_growth"] == pytest.approx(gamma)
    assert f.loc[2023, "inflation"] == pytest.approx((1 + gamma) / 1.01 - 1)
    assert f.loc[2023, "effective_rate"] == pytest.approx(0.038 * (1 + gamma) / 1.40)


def test_fiscal_dataset_measures_growth_in_national_currency(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    years = ["1995", "1996"]
    edp = jsonstat(["unit", "sector", "na_item", "geo", "time"], [1, 1, 3, 1, 2],
                   [["PC_GDP"], ["S13"], ["GD", "B9", "D41PAY"], ["IT"], years],
                   {0: 119.0, 1: 116.0, 2: -7.0, 3: -6.5, 4: 11.0, 5: 11.0})
    # before 1999 the euro series converts lire at the ECU market rate (lira up 8% in 1996)
    gdp = jsonstat(["unit", "na_item", "geo", "time"], [3, 1, 1, 2], [["CP_MEUR", "CP_MNAC", "CLV_PCH_PRE"], ["B1GQ"], ["IT"], years],
                   {0: 500000.0, 1: 575000.0, 2: 1000.0, 3: 1058.0, 4: 2.9, 5: 1.3})
    data.eurostat_cache_path("gov_10dd_edpt1", geo="IT", unit="PC_GDP", sector="S13").write_text(json.dumps(edp))
    data.eurostat_cache_path("nama_10_gdp", geo="IT", na_item="B1GQ").write_text(json.dumps(gdp))
    f = data.fiscal_dataset("IT")
    assert f.loc[1996, "nominal_growth"] == pytest.approx(0.058)
    assert f.loc[1996, "inflation"] == pytest.approx(1.058 / 1.013 - 1)


def test_real_growth_covers_the_years_without_debt_data(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    for geo, years, values in (("IT", ["1996", "1997"], {0: 1.3, 1: 1.9}), ("DE", ["1995", "1996", "1997"], {0: 1.5, 1: 1.0, 2: 1.9})):
        doc = jsonstat(["unit", "na_item", "geo", "time"], [1, 1, 1, len(years)], [["CLV_PCH_PRE"], ["B1GQ"], [geo], years], values)
        data.eurostat_cache_path("nama_10_gdp", geo=geo, na_item="B1GQ").write_text(json.dumps(doc))
    growth = data.real_growth(("IT", "DE"))
    assert list(growth.index) == [1995, 1996, 1997] and list(growth.columns) == ["IT", "DE"]
    assert np.isnan(growth.loc[1995, "IT"]) and growth.loc[1995, "DE"] == pytest.approx(0.015)
    assert growth.loc[1997, "IT"] == pytest.approx(0.019)


def test_imf_series_from_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    payload = {"values": {"GGXWDG_NGDP": {"ITA": {"1980": 55.0, "1981": 58.5}}}, "api": {"version": "1"}}
    (data.cache_dir("imf") / "GGXWDG_NGDP_ITA.json").write_text(json.dumps(payload))
    s = data.imf_series("GGXWDG_NGDP")
    assert list(s.index) == [1980, 1981] and s.loc[1981] == pytest.approx(58.5)


def test_imf_panel_from_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    payload = {"values": {"pb": {"ITA": {"1980": -3.0, "1981": -4.5}, "BEL": {"1980": -1.0}, "USA": {"1980": 0.5}}}}
    (data.cache_dir("imf") / "pb_ITA-BEL.json").write_text(json.dumps(payload))
    panel = data.imf_panel("pb", ["ITA", "BEL"])
    assert list(panel.columns) == ["ITA", "BEL"] and panel.loc[1981, "ITA"] == pytest.approx(-4.5)
    assert panel["BEL"].isna().loc[1981]
    (data.cache_dir("imf") / "pb_ITA-FRA.json").write_text(json.dumps(payload))
    with pytest.raises(KeyError, match="FRA"):
        data.imf_panel("pb", ["ITA", "FRA"])


def test_public_finances_in_modern_history_from_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    for k in data.FPP_INDICATORS:
        payload = {"values": {k: {"ITA": {"1967": 1.0, "1968": 2.0}}}}
        (data.cache_dir("imf") / f"{k}_ITA.json").write_text(json.dumps(payload))
    frame = data.public_finances_in_modern_history("ITA")
    assert list(frame.columns) == list(data.FPP_INDICATORS) and frame.loc[1968, "pb"] == pytest.approx(2.0)


def test_ameco_from_cached_archive(tmp_path, monkeypatch):
    import zipfile

    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    deflator, debt = "3.1.0.0.PVGD", "1.0.319.0.UDGG"
    text = ("CODE;COUNTRY;SUB-CHAPTER;TITLE;UNIT;1960;1961;1962;\n"
            f"ITA.{deflator};Italy;x;Price deflator GDP;(2015 = 100);10.0;NA      ;12.1;\n"
            f"FRA.{deflator};France;x;Price deflator GDP;(2015 = 100);20.0;21.0;22.0;\n"
            f"ITA.{deflator}2;Italy;x;Another series whose code has the same beginning;-;1.0;2.0;3.0;\n")
    other = f"CODE;COUNTRY;SUB-CHAPTER;TITLE;UNIT;1960;1961;1962;\nITA.{debt};Italy;x;Debt;% of GDP;30.5;31.0;NA;\n"
    with zipfile.ZipFile(data.cache_dir("ameco") / "ameco0.zip", "w") as archive:
        archive.writestr("AMECO6.TXT", text.encode("latin-1"))
        archive.writestr("AMECO18.TXT", other.encode("latin-1"))
    frame = data.ameco({"deflator": deflator, "debt": debt})
    assert list(frame.columns) == ["deflator", "debt"]
    assert frame.loc[1962, "deflator"] == pytest.approx(12.1) and np.isnan(frame.loc[1961, "deflator"])
    assert frame.loc[1960, "debt"] == pytest.approx(30.5)
    with pytest.raises(KeyError, match="OVGD"):
        data.ameco({"real_gdp": "1.1.0.0.OVGD"})


def test_government_financial_transactions_from_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    dims = ["freq", "unit", "co_nco", "sector", "finpos", "na_item", "geo", "time"]
    doc = jsonstat(dims, [1, 1, 1, 1, 2, 2, 1, 2],
                   [["A"], ["MIO_EUR"], ["CO"], ["S13"], ["ASS", "LIAB"], ["F7", "F8"], ["IT"], ["2022", "2023"]],
                   {0: 100.0, 1: 200.0, 2: 10.0, 5: -50.0, 6: 86700.0, 7: 50700.0})
    data.eurostat_cache_path("nasa_10_f_tr", geo="IT", sector="S13", unit="MIO_EUR", co_nco="CO").write_text(json.dumps(doc))
    t = data.government_financial_transactions("IT")
    assert list(t.columns) == ["item", "side", "year", "value"]
    row = t[(t["item"] == "F8") & (t["side"] == "LIAB") & (t["year"] == 2022)]
    assert row["value"].iloc[0] == pytest.approx(86700.0)
