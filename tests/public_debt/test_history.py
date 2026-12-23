"""Long-run accounts: changes of perimeter, join of the sources, replays, rankings, rises and
falls."""

import numpy as np
import pandas as pd
import pytest

from public_debt import accounting, history
from public_debt.data import synthetic


def long_run(rescale=True):
    fpp = synthetic.public_finances_in_modern_history(seed=11)
    macro = synthetic.ameco_long_run(seed=12)
    recent = synthetic.fiscal_dataset(first=1995, last=2024, seed=5)
    return fpp, macro, recent, history.long_run_fiscal(fpp, macro, recent, rescale=rescale)


def test_coverage_breaks_find_the_change_of_perimeter_only():
    fpp = synthetic.public_finances_in_modern_history(seed=11, break_year=1968)
    assert history.coverage_breaks(fpp["rev"], fpp["prim_exp"]) == [1968]
    # opposite jumps (revenue up, expenditure down) are policy, not perimeter
    years = pd.RangeIndex(2000, 2004)
    rev, exp = (
        pd.Series([40.0, 50.0, 50.0, 50.0], years),
        pd.Series([45.0, 35.0, 35.0, 35.0], years),
    )
    assert history.coverage_breaks(rev, exp) == []


def test_long_run_join_starts_at_the_break_and_keeps_eurostat_from_1995():
    fpp, macro, recent, f = long_run()
    assert f.index.min() == 1967 and f.index.max() == 2024
    assert np.isnan(f.loc[1967, "primary_balance"]) and not np.isnan(f.loc[1967, "debt"])
    k = macro["debt"] / fpp["d"]
    assert f.loc[1980, "primary_balance"] == pytest.approx(
        fpp.loc[1980, "pb"] * k.loc[1980] / 100, rel=1e-12
    )
    assert f.loc[1994, "debt"] == pytest.approx(macro.loc[1994, "debt"] / 100, rel=1e-12)
    for column in ("debt", "primary_balance", "interest"):
        pd.testing.assert_series_equal(
            f.loc[1995:, column], recent[column], check_names=False, check_exact=True
        )
    assert set(f["source"]) == {"AMECO and IMF FPP", "Eurostat"}
    # growth rates missing from the first Eurostat year (GDP levels start that year) come from AMECO
    gap = recent.copy()
    gap.loc[1995, ["inflation", "nominal_growth", "effective_rate"]] = np.nan
    g = history.long_run_fiscal(fpp, macro, gap)
    assert g.loc[1995, "inflation"] == pytest.approx(
        macro["deflator"].pct_change().loc[1995], rel=1e-12
    )
    assert np.isfinite(g.loc[1995, "effective_rate"])


def test_long_run_identity_closes_and_replay_reproduces_the_observed_path():
    *_, f = long_run()
    dec = accounting.debt_decomposition(f)
    assert dec.index.min() == 1968
    parts = dec["primary deficit"] + dec["snowball"] + dec["stock-flow adjustment"]
    np.testing.assert_allclose(parts, dec["change in debt"], atol=1e-12)
    # interest equals d(t-1) i / (1 + gamma), so the snowball split is exact
    np.testing.assert_allclose(
        dec["interest"],
        f["debt"].shift(1).loc[dec.index]
        * f.loc[dec.index, "effective_rate"]
        / (1 + f.loc[dec.index, "nominal_growth"]),
        rtol=1e-12,
    )
    path = accounting.counterfactual(f, 1967)
    np.testing.assert_allclose(path, f.loc[1968:, "debt"], rtol=1e-10)
    eras = history.era_contributions(f, history.eras(2024))
    total = 100 * (f.loc[2024, "debt"] - f.loc[1967, "debt"])
    assert eras["change in debt"].sum() == pytest.approx(total, abs=1e-9)


def test_rescaling_is_neutral_when_the_sources_agree():
    fpp = synthetic.public_finances_in_modern_history(seed=11)
    macro = synthetic.ameco_long_run(seed=12)
    macro["debt"] = fpp["d"].reindex(macro.index)  # same debt ratio: k = 1
    recent = synthetic.fiscal_dataset(first=1995, last=2024, seed=5)
    a = history.long_run_fiscal(fpp, macro, recent, rescale=True)
    b = history.long_run_fiscal(fpp, macro, recent, rescale=False)
    pd.testing.assert_frame_equal(
        a.drop(columns="basis_factor"), b.drop(columns="basis_factor"), check_exact=True
    )


def test_counterfactual_limiting_case_and_partial_overrides():
    *_, f = long_run()
    gamma = f["nominal_growth"]
    # i = gamma, no primary balance and no stock-flow adjustment: the debt ratio stays where it was
    flat = accounting.counterfactual(
        f, 1967, effective_rate=gamma, primary_balance=0.0, stock_flow_adjustment=0.0
    )
    np.testing.assert_allclose(flat, f.loc[1967, "debt"], rtol=1e-12)
    # a Series covering some years changes those years only
    partial = f.loc[1970:1975, "primary_balance"] + 0.01
    full = f["primary_balance"].copy()
    full.loc[1970:1975] += 0.01
    pd.testing.assert_series_equal(
        accounting.counterfactual(f, 1967, primary_balance=partial),
        accounting.counterfactual(f, 1967, primary_balance=full),
        check_exact=True,
    )
    # a missing value inside the override is not replaced by the observed one: the gap shows in the
    # path
    gap = partial.copy()
    gap.loc[1972] = np.nan
    path = accounting.counterfactual(f, 1967, primary_balance=gap)
    assert path.loc[:1971].notna().all() and path.loc[1972:].isna().all()
    with pytest.raises(KeyError):
        accounting.counterfactual(f, 1967, deficit=0.0)


def test_interest_growth_differential_and_real_rate_limiting_cases():
    f = pd.DataFrame({
        "effective_rate": [0.05, 0.08],
        "real_growth": [0.0, 0.02],
        "inflation": [0.05, 0.08],
    })
    assert history.interest_growth_differential(f).iloc[0] == pytest.approx(0.0)
    assert history.real_effective_rate(f).iloc[1] == pytest.approx(0.0)


def test_cumulative_primary_balance_ranks_and_flags_coverage_changes():
    years = pd.RangeIndex(1971, 1975, name="year")
    panel = pd.DataFrame(
        {"A": [-2.0, -2.0, -2.0, -2.0], "B": [1.0, 1.0, np.nan, 1.0], "C": [0.5] * 4}, index=years
    )
    out = history.cumulative_primary_balance(panel, 1971, 1974, breaks={"B": [1973], "C": [1971]})
    assert list(out.index) == ["A", "C", "B"]
    assert out.loc["A", "cumulative primary balance"] == pytest.approx(-8.0)
    assert out.loc["B", "years"] == 3 and bool(out.loc["B", "coverage change"])
    assert not bool(
        out.loc["C", "coverage change"]
    )  # a break in the first year: the whole window is comparable


def test_comparable_median_uses_the_same_rule_as_the_ranking():
    years = pd.RangeIndex(1970, 1976, name="year")
    panel = pd.DataFrame(
        {
            "A": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            "B": [3.0] * 6,
            "C": [50.0] * 6,
            "D": [100.0] * 6,
            "E": [-100.0] * 6,
        },
        index=years,
    )
    breaks = {
        "A": [1960],
        "D": [1973],
        "E": [1971],
    }  # D changes perimeter inside the window, E in its first year
    med = history.comparable_median(panel, breaks, 1971, 1974, exclude=("C",))
    assert med.attrs["countries"] == ["A", "B", "E"]
    assert list(med.index) == [1971, 1972, 1973, 1974]
    np.testing.assert_array_equal(med.to_numpy(), [2.0, 3.0, 3.0, 3.0])
    ranking = history.cumulative_primary_balance(panel, 1971, 1974, breaks=breaks)
    assert set(ranking.index[~ranking["coverage change"]]) - {"C"} == set(med.attrs["countries"])


def test_below_the_line_signs_and_debt_instruments():
    rows = [
        ("F7", "ASS", 2020, 1000.0),
        ("F7", "LIAB", 2020, -500.0),  # derivative payments raise debt
        ("F4", "ASS", 2020, 2000.0),
        ("F4", "LIAB", 2020, 3000.0),  # loans received are debt, not below the line
        ("F8", "ASS", 2020, 0.0),
        ("F8", "LIAB", 2020, 4000.0),  # tax credits granted, not yet used
        ("F5", "ASS", 2020, -7000.0),
    ]  # privatisation receipts
    t = pd.DataFrame(rows, columns=["item", "side", "year", "value"])
    out = history.below_the_line(t)
    assert out.loc[2020, "Financial derivatives"] == pytest.approx(1.5)
    assert out.loc[2020, "Loans granted"] == pytest.approx(2.0)
    assert out.loc[2020, "Other accounts (incl. tax credits)"] == pytest.approx(-4.0)
    assert out.loc[2020, "Equity and investment fund shares"] == pytest.approx(-7.0)


def test_averages_and_growth_by_period():
    rates = pd.DataFrame({"growth": [0.10, 0.21, -0.5]}, index=[2000, 2001, 2002])
    periods = {"2000-2001": (2000, 2001), "2002": (2002, 2002)}
    assert history.averages(rates, periods)["growth"].tolist() == pytest.approx([0.155, -0.5])
    compound = history.average_growth(rates, periods)["growth"]
    assert compound.tolist() == pytest.approx([(1.1 * 1.21) ** 0.5 - 1, -0.5])


def test_runs_of_years_from_the_longest():
    years = pd.Series([True, True, False, True, True, True, False, True], range(2000, 2008))
    table = history.runs(years)
    assert table.to_numpy().tolist() == [[2003, 2005, 3], [2000, 2001, 2], [2007, 2007, 1]]
    assert history.runs(~years | years)["years"].tolist() == [8]


def since_1861():
    workbook, recent = (
        synthetic.historical_series(),
        synthetic.fiscal_dataset(first=1995, last=2024, seed=5),
    )
    return workbook, recent, history.since_unification(workbook, recent)


def test_since_unification_joins_the_two_sources_in_1995():
    workbook, recent, f = since_1861()
    assert (f.index[0], f.index[-1], len(f)) == (1861, 2024, 164)
    for column in ("debt", "primary_balance", "interest", "real_growth", "inflation"):
        pd.testing.assert_series_equal(
            f.loc[:1994, column], workbook.loc[:1994, column], check_exact=True
        )
        pd.testing.assert_series_equal(f.loc[1995:, column], recent[column], check_exact=True)
    # Eurostat's growth rates start in 1996: those of 1995 come from the workbook
    late = recent.copy()
    late.loc[1995, ["real_growth", "nominal_growth", "inflation", "effective_rate"]] = np.nan
    g = history.since_unification(workbook, late)
    assert g.loc[1995, "real_growth"] == workbook.loc[1995, "real_growth"] and g.loc[1996:].equals(
        f.loc[1996:].assign(gdp_per_head=g.loc[1996:, "gdp_per_head"])
    )
    assert not g.loc[1862:].isna().any().any()
    # GDP per head follows the joined growth rates from the level of the first year
    start = workbook["real_gdp"].iloc[0]
    level = 1000 * start * (1 + f["real_growth"].iloc[1:]).prod() / workbook["population"].iloc[-1]
    assert f["gdp_per_head"].iloc[-1] == pytest.approx(level, rel=1e-12)
    assert f["gdp_per_head"].iloc[0] == pytest.approx(1000 * start / workbook["population"].iloc[0])


def test_turning_points_alternate_and_ignore_small_moves():
    s = pd.Series([1.0, 1.5, 1.4, 2.0, 1.0, 1.1, 0.8, 1.7, 1.6], range(2000, 2009))
    assert history.turning_points(s, 0.5) == [2000, 2003, 2006, 2007]
    assert history.turning_points(s, 0.05) == [2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008]
    assert history.turning_points(s, 5.0) == []  # no move of that size
    assert history.turning_points(-s, 0.5) == [2000, 2003, 2006, 2007]  # peaks and troughs swap
    flat = pd.Series([1.0, 2.0, 2.0, 1.0], range(2000, 2004))
    assert history.turning_points(flat, 0.5) == [2000, 2002, 2003]  # last year of a flat peak
    rng = np.random.default_rng(1)
    for _ in range(50):
        walk = pd.Series(np.cumsum(rng.standard_normal(80)), range(80))
        points = history.turning_points(walk, 3.0)
        moves = np.diff(walk[points])
        assert (np.abs(moves[:-1]) >= 3.0).all() and (
            np.sign(moves[1:]) == -np.sign(moves[:-1])
        ).all()
        for a, b in zip(points, points[1:]):  # nothing beyond the extremes
            assert walk.loc[a:b].between(*sorted((walk[a], walk[b]))).all()


def test_phases_cover_the_series_and_their_contributions_add_up():
    *_, f = since_1861()
    table = history.phases(f["debt"])
    assert (table["from"].to_numpy()[1:] == table["to"].to_numpy()[:-1]).all() and (
        table["change"].abs() >= 0.15
    ).all()
    assert list(table.index) == [f"{a}-{b}" for a, b in zip(table["from"], table["to"])]
    np.testing.assert_allclose(
        table["change per year"] * (table["to"] - table["from"]), table["change"]
    )
    parts = history.phase_contributions(f, table)
    np.testing.assert_allclose(parts["change in debt"], 100 * table["change"], atol=1e-10)
    np.testing.assert_allclose(
        parts[["primary deficit", "snowball", "stock-flow adjustment"]].sum(axis=1),
        parts["change in debt"],
        atol=1e-10,
    )
    drivers = history.fall_drivers(parts[table["change"] < 0])
    for label, driver in drivers.items():
        assert (
            parts.loc[label, driver] < 0
            and parts.loc[label, driver]
            == parts.loc[label, ["primary deficit", "snowball", "stock-flow adjustment"]].min()
        )
