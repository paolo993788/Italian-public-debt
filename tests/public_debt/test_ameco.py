"""AMECO series, from a small archive with the format of the official one."""

import zipfile

import numpy as np
import pytest

from public_debt.data import ameco, cache

DEBT, DEFLATOR = ameco.AMECO_LONG_RUN["debt"], ameco.AMECO_LONG_RUN["deflator"]
HEADER = "CODE;COUNTRY;SUB-CHAPTER;TITLE;UNIT;1960;1961;1962;\n"


def test_series_are_found_by_their_whole_code(tmp_path, monkeypatch):
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))
    prices = (
        f"ITA.{DEFLATOR};Italy;x;Price deflator GDP;(2015 = 100);10.0;NA      ;12.1;\n"
        f"FRA.{DEFLATOR};France;x;Price deflator GDP;(2015 = 100);20.0;21.0;22.0;\n"
        f"ITA.{DEFLATOR}2;Italy;x;A series whose code starts in the same way;-;1.0;2.0;3.0;\n"
    )
    debt = f"ITA.{DEBT};Italy;x;Debt;% of GDP;30.5;31.0;NA;\n"
    with zipfile.ZipFile(cache.cache_dir("ameco") / "ameco0.zip", "w") as archive:
        archive.writestr("AMECO6.TXT", (HEADER + prices).encode("latin-1"))
        archive.writestr("AMECO18.TXT", (HEADER + debt).encode("latin-1"))
    table = ameco.ameco({"deflator": DEFLATOR, "debt": DEBT})
    assert list(table) == ["deflator", "debt"] and list(table.index) == [1960, 1961, 1962]
    np.testing.assert_array_equal(table["deflator"], [10.0, np.nan, 12.1])
    np.testing.assert_array_equal(table["debt"], [30.5, 31.0, np.nan])
    with pytest.raises(KeyError, match="OVGD"):  # real GDP is not in this archive
        ameco.ameco_long_run()
