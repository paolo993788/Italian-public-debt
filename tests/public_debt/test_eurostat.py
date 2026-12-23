"""Eurostat: parser of the JSON-stat format and tables built from cached files."""

import json

import numpy as np
import pytest

from public_debt.data import eurostat, synthetic

IT_GDP = {"geo": "IT", "na_item": "B1GQ"}  # filters of the national accounts of Italy


def document(codes: dict, values) -> dict:
    """A JSON-stat dataset: the codes of each dimension and the values in the same order."""
    index = {name: {code: i for i, code in enumerate(items)} for name, items in codes.items()}
    flat = np.ravel(np.asarray(values, dtype=float))
    return {
        "version": "2.0",
        "class": "dataset",
        "id": list(codes),
        "size": [len(items) for items in codes.values()],
        "dimension": {name: {"category": {"index": i}} for name, i in index.items()},
        "value": {str(i): v for i, v in enumerate(flat) if not np.isnan(v)},
    }


@pytest.fixture
def save(tmp_path, monkeypatch):
    """Use an empty folder for the downloads and return a function that adds a dataset to it."""
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))

    def add(dataset, codes, values, **filters):
        path = eurostat.eurostat_cache_path(dataset, **filters)
        path.write_text(json.dumps(document(codes, values)), encoding="utf-8")

    return add


def save_accounts(save, years, values):
    """Debt, balance and interest of Italy, % of GDP: one row for each."""
    items = {"unit": ["PC_GDP"], "sector": ["S13"], "na_item": ["GD", "B9", "D41PAY"]}
    codes = {**items, "geo": ["IT"], "time": years}
    save("gov_10dd_edpt1", codes, values, geo="IT", unit="PC_GDP", sector="S13")


def test_missing_values_are_left_out_and_missing_codes_are_reported():
    codes = {"na_item": ["GD", "B9"], "time": ["2022", "2023"]}
    doc = document(codes, [[140.0, 135.0], [-8.0, np.nan]])
    frame = eurostat.parse_jsonstat(doc)
    rows = [["GD", "2022", 140.0], ["GD", "2023", 135.0], ["B9", "2022", -8.0]]
    assert frame.to_numpy().tolist() == rows
    # the format also allows lists of codes and of values
    doc["dimension"]["time"]["category"]["index"] = ["2022", "2023"]
    doc["value"] = [140.0, 135.0, -8.0, None]
    assert eurostat.parse_jsonstat(doc).equals(frame)
    with pytest.raises(KeyError, match="available"):
        eurostat.select(frame, na_item="D41PAY")


def test_fiscal_dataset_follows_the_identities_of_the_accounts(save):
    years = ["2021", "2022", "2023"]
    save_accounts(save, years, [[150.0, 140.0, 135.0], [-9.0, -8.0, -7.0], [3.5, 4.2, 3.8]])
    codes = {"unit": ["CP_MEUR", "CLV_PCH_PRE"], "na_item": ["B1GQ"], "geo": ["IT"], "time": years}
    save("nama_10_gdp", codes, [[1_800_000, 1_950_000, 2_100_000], [8.0, 4.0, 1.0]], **IT_GDP)
    table = eurostat.fiscal_dataset("IT")
    assert set(table) == set(synthetic.fiscal_dataset())
    year, growth = table.loc[2023], 2_100_000 / 1_950_000 - 1
    assert year["primary_balance"] == pytest.approx(-0.07 + 0.038)
    assert year["nominal_growth"] == pytest.approx(growth)
    assert year["inflation"] == pytest.approx((1 + growth) / 1.01 - 1)
    assert year["effective_rate"] == pytest.approx(0.038 * (1 + growth) / 1.40)


def test_growth_is_measured_in_national_currency(save):
    # before 1999 the euro series converts lire at the ECU market rate (lira up 8% in 1996)
    years = ["1995", "1996"]
    save_accounts(save, years, [[119.0, 116.0], [-7.0, -6.5], [11.0, 11.0]])
    units = ["CP_MEUR", "CP_MNAC", "CLV_PCH_PRE"]
    codes = {"unit": units, "na_item": ["B1GQ"], "geo": ["IT"], "time": years}
    values = [[500_000, 575_000], [1000.0, 1058.0], [2.9, 1.3]]
    save("nama_10_gdp", codes, values, **IT_GDP)
    year = eurostat.fiscal_dataset("IT").loc[1996]
    assert year["nominal_growth"] == pytest.approx(0.058)
    assert year["inflation"] == pytest.approx(1.058 / 1.013 - 1)


def test_real_growth_covers_the_years_without_debt_data(save):
    growth = {"IT": {"1996": 1.3, "1997": 1.9}, "DE": {"1995": 1.5, "1996": 1.0, "1997": 1.9}}
    for geo, values in growth.items():
        codes = {"unit": ["CLV_PCH_PRE"], "na_item": ["B1GQ"], "geo": [geo], "time": list(values)}
        save("nama_10_gdp", codes, list(values.values()), geo=geo, na_item="B1GQ")
    table = eurostat.real_growth(("IT", "DE"))
    assert list(table.index) == [1995, 1996, 1997] and list(table) == ["IT", "DE"]
    np.testing.assert_allclose(table["IT"], [np.nan, 0.013, 0.019])
    np.testing.assert_allclose(table["DE"], [0.015, 0.010, 0.019])


def test_financial_transactions_by_instrument_and_side(save):
    filters = {"geo": "IT", "sector": "S13", "unit": "MIO_EUR", "co_nco": "CO"}
    codes = {name: [code] for name, code in filters.items()}
    codes |= {"finpos": ["ASS", "LIAB"], "na_item": ["F7", "F8"], "time": ["2022", "2023"]}
    missing = np.nan
    values = [[[100.0, 200.0], [10.0, missing]], [[missing, -50.0], [86700.0, 50700.0]]]
    save("nasa_10_f_tr", codes, values, **filters)
    table = eurostat.government_financial_transactions("IT")
    assert list(table) == ["item", "side", "year", "value"] and len(table) == 6
    credits = table.query("item == 'F8' and side == 'LIAB'").set_index("year")["value"]
    assert credits.to_dict() == {2022: 86700.0, 2023: 50700.0}
