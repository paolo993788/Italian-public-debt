"""Series of the International Monetary Fund, from cached files."""

import json

import pytest

from public_debt.data import cache, imf


@pytest.fixture
def save(tmp_path, monkeypatch):
    """Use an empty folder for the downloads and return a function that adds an answer to it."""
    monkeypatch.setenv("PUBLIC_DEBT_DATA_DIR", str(tmp_path))

    def add(name, indicator, countries):
        answer = {"values": {indicator: countries}, "api": {"version": "1"}}
        (cache.cache_dir("imf") / f"{name}.json").write_text(json.dumps(answer), encoding="utf-8")

    return add


def test_one_series(save):
    save("GGXWDG_NGDP_ITA", "GGXWDG_NGDP", {"ITA": {"1980": 55.0, "1981": 58.5}})
    assert imf.imf_series("GGXWDG_NGDP").to_dict() == {1980: 55.0, 1981: 58.5}
    save("GGXWDG_NGDP_FRA", "GGXWDG_NGDP", {})
    with pytest.raises(KeyError, match="no data for GGXWDG_NGDP/FRA"):
        imf.imf_series("GGXWDG_NGDP", "FRA")


def test_several_countries(save):
    balances = {"ITA": {"1980": -3.0, "1981": -4.5}, "BEL": {"1980": -1.0}, "USA": {"1980": 0.5}}
    save("pb_ITA-BEL", "pb", balances)
    panel = imf.imf_panel("pb", ["ITA", "BEL"])
    assert list(panel) == ["ITA", "BEL"] and panel.loc[1981, "ITA"] == -4.5
    assert panel["BEL"].isna().tolist() == [False, True]
    save("pb_ITA-FRA", "pb", balances)
    with pytest.raises(KeyError, match="no pb data for .*FRA"):
        imf.imf_panel("pb", ["ITA", "FRA"])


def test_public_finances_in_modern_history_has_one_column_for_each_indicator(save):
    for indicator in imf.FPP_INDICATORS:
        save(f"{indicator}_ITA", indicator, {"ITA": {"1967": 1.0, "1968": 2.0}})
    table = imf.public_finances_in_modern_history("ITA")
    assert list(table) == list(imf.FPP_INDICATORS) and (table.loc[1968] == 2.0).all()


def test_the_projection_is_empty_if_the_imf_does_not_answer(save, monkeypatch):
    save("GGXWDG_NGDP_ITA", "GGXWDG_NGDP", {"ITA": {"2024": 135.0, "2025": 136.5, "2026": 137.0}})
    assert imf.debt_projection(2025).to_dict() == {2025: 136.5, 2026: 137.0}

    def refuse(*_, **__):
        raise OSError("no connection")

    monkeypatch.setattr(imf, "imf_series", refuse)
    with pytest.warns(RuntimeWarning, match="no connection"):
        assert imf.debt_projection(2025).empty
