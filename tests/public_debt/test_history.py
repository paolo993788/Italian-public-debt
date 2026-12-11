"""Long-run debt accounting: perimeter breaks, the AMECO-FPP-Eurostat join, counterfactual
replays, cross-country rankings, items below the line and fiscal reaction by regime."""

import numpy as np
import pandas as pd
import pytest

from public_debt import accounting, history, synthetic


def long_run(rescale=True):
    fpp = synthetic.public_finances_in_modern_history(seed=11)
    macro = synthetic.ameco(seed=12)
    recent = synthetic.fiscal_dataset(first=1995, last=2024, seed=5)
    return fpp, macro, recent, history.long_run_fiscal(fpp, macro, recent, rescale=rescale)


def test_coverage_breaks_find_the_change_of_perimeter_only():
    fpp = synthetic.public_finances_in_modern_history(seed=11, break_year=1968)
    assert history.coverage_breaks(fpp["rev"], fpp["prim_exp"]) == [1968]
    # opposite jumps (revenue up, expenditure down) are policy, not perimeter
    years = pd.RangeIndex(2000, 2004)
    rev, exp = pd.Series([40.0, 50.0, 50.0, 50.0], years), pd.Series([45.0, 35.0, 35.0, 35.0], years)
    assert history.coverage_breaks(rev, exp) == []


def test_long_run_join_starts_at_the_break_and_keeps_eurostat_from_1995():
    fpp, macro, recent, f = long_run()
    assert f.index.min() == 1967 and f.index.max() == 2024
    assert np.isnan(f.loc[1967, "primary_balance"]) and not np.isnan(f.loc[1967, "debt"])
    k = macro["debt"] / fpp["d"]
    assert f.loc[1980, "primary_balance"] == pytest.approx(fpp.loc[1980, "pb"] * k.loc[1980] / 100, rel=1e-12)
    assert f.loc[1994, "debt"] == pytest.approx(macro.loc[1994, "debt"] / 100, rel=1e-12)
    for column in ("debt", "primary_balance", "interest"):
        pd.testing.assert_series_equal(f.loc[1995:, column], recent[column], check_names=False, check_exact=True)
    assert set(f["source"]) == {"AMECO and IMF FPP", "Eurostat"}
    # growth rates missing from the first Eurostat year (GDP levels start that year) come from AMECO
    gap = recent.copy()
    gap.loc[1995, ["inflation", "nominal_growth", "effective_rate"]] = np.nan
    g = history.long_run_fiscal(fpp, macro, gap)
    assert g.loc[1995, "inflation"] == pytest.approx(macro["deflator"].pct_change().loc[1995], rel=1e-12)
    assert np.isfinite(g.loc[1995, "effective_rate"])


def test_long_run_identity_closes_and_replay_reproduces_the_observed_path():
    *_, f = long_run()
    dec = accounting.debt_decomposition(f)
    assert dec.index.min() == 1968
    parts = dec["primary deficit"] + dec["snowball"] + dec["stock-flow adjustment"]
    np.testing.assert_allclose(parts, dec["change in debt"], atol=1e-12)
    # interest equals d(t-1) i / (1 + gamma), so the snowball split is exact
    np.testing.assert_allclose(dec["interest"], f["debt"].shift(1).loc[dec.index] * f.loc[dec.index, "effective_rate"]
                               / (1 + f.loc[dec.index, "nominal_growth"]), rtol=1e-12)
    path = accounting.counterfactual(f, 1967)
    np.testing.assert_allclose(path, f.loc[1968:, "debt"], rtol=1e-10)
    eras = history.era_contributions(f, history.eras(2024))
    total = 100 * (f.loc[2024, "debt"] - f.loc[1967, "debt"])
    assert eras["change in debt"].sum() == pytest.approx(total, abs=1e-9)


def test_rescaling_is_neutral_when_the_sources_agree():
    fpp = synthetic.public_finances_in_modern_history(seed=11)
    macro = synthetic.ameco(seed=12)
    macro["debt"] = fpp["d"].reindex(macro.index)        # same debt ratio: k = 1
    recent = synthetic.fiscal_dataset(first=1995, last=2024, seed=5)
    a = history.long_run_fiscal(fpp, macro, recent, rescale=True)
    b = history.long_run_fiscal(fpp, macro, recent, rescale=False)
    pd.testing.assert_frame_equal(a.drop(columns="basis_factor"), b.drop(columns="basis_factor"), check_exact=True)


def test_counterfactual_limiting_case_and_partial_overrides():
    *_, f = long_run()
    gamma = f["nominal_growth"]
    # i = gamma, no primary balance and no stock-flow adjustment: the debt ratio stays where it was
    flat = accounting.counterfactual(f, 1967, effective_rate=gamma, primary_balance=0.0, stock_flow_adjustment=0.0)
    np.testing.assert_allclose(flat, f.loc[1967, "debt"], rtol=1e-12)
    # a Series covering some years changes those years only
    partial = f.loc[1970:1975, "primary_balance"] + 0.01
    full = f["primary_balance"].copy()
    full.loc[1970:1975] += 0.01
    pd.testing.assert_series_equal(accounting.counterfactual(f, 1967, primary_balance=partial),
                                   accounting.counterfactual(f, 1967, primary_balance=full), check_exact=True)
    # a missing value inside the override is not replaced by the observed one: the gap shows in the path
    gap = partial.copy()
    gap.loc[1972] = np.nan
    path = accounting.counterfactual(f, 1967, primary_balance=gap)
    assert path.loc[:1971].notna().all() and path.loc[1972:].isna().all()
    with pytest.raises(KeyError):
        accounting.counterfactual(f, 1967, deficit=0.0)


def test_interest_growth_differential_and_real_rate_limiting_cases():
    f = pd.DataFrame({"effective_rate": [0.05, 0.08], "real_growth": [0.0, 0.02], "inflation": [0.05, 0.08]})
    assert history.interest_growth_differential(f).iloc[0] == pytest.approx(0.0)
    assert history.real_effective_rate(f).iloc[1] == pytest.approx(0.0)


def test_cumulative_primary_balance_ranks_and_flags_coverage_changes():
    years = pd.RangeIndex(1971, 1975, name="year")
    panel = pd.DataFrame({"A": [-2.0, -2.0, -2.0, -2.0], "B": [1.0, 1.0, np.nan, 1.0], "C": [0.5] * 4}, index=years)
    out = history.cumulative_primary_balance(panel, 1971, 1974, breaks={"B": [1973], "C": [1971]})
    assert list(out.index) == ["A", "C", "B"]
    assert out.loc["A", "cumulative primary balance"] == pytest.approx(-8.0)
    assert out.loc["B", "years"] == 3 and bool(out.loc["B", "coverage change"])
    assert not bool(out.loc["C", "coverage change"])     # a break in the first year: the whole window is comparable


def test_comparable_median_uses_the_same_rule_as_the_ranking():
    years = pd.RangeIndex(1970, 1976, name="year")
    panel = pd.DataFrame({"A": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0], "B": [3.0] * 6, "C": [50.0] * 6, "D": [100.0] * 6,
                          "E": [-100.0] * 6}, index=years)
    breaks = {"A": [1960], "D": [1973], "E": [1971]}    # D changes perimeter inside the window, E in its first year
    med = history.comparable_median(panel, breaks, 1971, 1974, exclude=("C",))
    assert med.attrs["countries"] == ["A", "B", "E"]
    assert list(med.index) == [1971, 1972, 1973, 1974]
    np.testing.assert_array_equal(med.to_numpy(), [2.0, 3.0, 3.0, 3.0])
    ranking = history.cumulative_primary_balance(panel, 1971, 1974, breaks=breaks)
    assert set(ranking.index[~ranking["coverage change"]]) - {"C"} == set(med.attrs["countries"])


def test_below_the_line_signs_and_debt_instruments():
    rows = [("F7", "ASS", 2020, 1000.0), ("F7", "LIAB", 2020, -500.0),     # derivative payments raise debt
            ("F4", "ASS", 2020, 2000.0), ("F4", "LIAB", 2020, 3000.0),     # loans received are debt, not below the line
            ("F8", "ASS", 2020, 0.0), ("F8", "LIAB", 2020, 4000.0),        # tax credits granted, not yet used
            ("F5", "ASS", 2020, -7000.0)]                                  # privatisation receipts
    t = pd.DataFrame(rows, columns=["item", "side", "year", "value"])
    out = history.below_the_line(t)
    assert out.loc[2020, "Financial derivatives"] == pytest.approx(1.5)
    assert out.loc[2020, "Loans granted"] == pytest.approx(2.0)
    assert out.loc[2020, "Other accounts (incl. tax credits)"] == pytest.approx(-4.0)
    assert out.loc[2020, "Equity and investment fund shares"] == pytest.approx(-7.0)


def test_reaction_by_regime_recovers_known_responses():
    rng = np.random.default_rng(3)
    years = pd.RangeIndex(1960, 2020, name="year")
    debt = pd.Series(0.6 + np.cumsum(rng.normal(0, 0.03, years.size)), index=years)
    rho = np.where(years < 1990, 0.0, 0.05)
    pb = -0.02 + rho * debt.shift(1).fillna(0.6) + rng.normal(0, 0.001, years.size)
    f = pd.DataFrame({"debt": debt, "primary_balance": pb}, index=years)
    gap = pd.Series(rng.normal(0, 0.01, years.size), index=years)
    out = history.reaction_by_regime(f, gap, {"before": (1961, 1989), "after": (1990, 2019)},
                                     dummies={"one-off": [1995]})
    assert float(out.loc["before", "rho"]) == pytest.approx(0.0, abs=0.01)
    assert float(out.loc["after", "rho"]) == pytest.approx(0.05, abs=0.01)
    assert out.loc["before", "dummies"] == "none" and out.loc["after", "dummies"] == "one-off"
