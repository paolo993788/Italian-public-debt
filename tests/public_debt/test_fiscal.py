"""Hodrick-Prescott filter, cyclical adjustment, regressions and fiscal reaction functions."""

import numpy as np
import pandas as pd
import pytest

from public_debt import fiscal

RHO = "lagged debt ratio (rho)"


def test_hp_filter_limits():
    line = 3.0 + 0.2 * np.arange(40)
    np.testing.assert_allclose(fiscal.hp_filter(line, 1600.0), line, atol=1e-9)  # its own trend
    y = np.random.default_rng(0).standard_normal(30)
    np.testing.assert_allclose(fiscal.hp_filter(y, 1e-10), y, atol=1e-8)  # no smoothing
    for n in (3, 4, 30):  # dense solution of the same system
        D = np.diff(np.eye(n), n=2, axis=0)
        expected = np.linalg.solve(np.eye(n) + 100.0 * D.T @ D, y[:n])
        np.testing.assert_allclose(fiscal.hp_filter(y[:n]), expected, atol=1e-12)
    with pytest.raises(ValueError, match="three observations"):
        fiscal.hp_filter(y[:2])


def test_cyclical_adjustment_removes_the_effect_of_the_gap():
    years = range(2000, 2003)
    accounts = pd.DataFrame({"balance": [-0.03, -0.05, -0.02], "interest": 0.04}, index=years)
    gap = pd.Series([0.0, -0.02, 0.01], index=years)
    table = fiscal.cyclically_adjusted(accounts, gap, epsilon=0.5)
    np.testing.assert_allclose(table["cyclically adjusted balance"], [-0.03, -0.04, -0.025])
    np.testing.assert_allclose(table["cyclically adjusted primary balance"], [0.01, 0.0, 0.015])
    np.testing.assert_allclose(table["fiscal stance (change in CAPB)"], [np.nan, -0.01, 0.015])


def test_ols_matches_lstsq_and_newey_west_without_lags_is_white():
    rng = np.random.default_rng(1)
    X = np.column_stack([np.ones(200), rng.standard_normal(200)])
    y = X @ [1.0, 2.0] + rng.standard_normal(200)
    res = fiscal.ols(y, X)
    np.testing.assert_allclose(res["coef"], np.linalg.lstsq(X, y, rcond=None)[0], rtol=1e-12)
    white, scores = fiscal.ols(y, X, newey_west_lags=0), X * res["resid"][:, None]
    bread = np.linalg.inv(X.T @ X)
    expected = np.sqrt(np.diag(bread @ scores.T @ scores @ bread * 200 / 198))
    np.testing.assert_allclose(white["se"], expected, rtol=1e-12)


def test_newey_west_weights_fall_with_the_lag():
    scores = np.array([[1.0], [2.0], [3.0], [4.0]])
    variance, first, second = 30.0, 2 + 6 + 12, 3 + 8  # sums of products at lags 0, 1 and 2
    assert fiscal.newey_west(scores, 0)[0, 0] == variance
    expected = variance + 2 * (2 / 3 * first + 1 / 3 * second)
    assert fiscal.newey_west(scores, 2)[0, 0] == pytest.approx(expected)


# --------------------------------------------------------------------------- fiscal reaction


def known_reaction():
    """Debt and a primary balance that responds with 0.06 to it and with 0.5 to the output gap."""
    rng = np.random.default_rng(2)
    years = np.arange(1960, 2025)
    debt = 0.6 + np.cumsum(0.01 * rng.standard_normal(years.size))
    gap = 0.01 * rng.standard_normal(years.size)
    noise = 0.002 * rng.standard_normal(years.size - 1)
    balance = np.r_[np.nan, -0.02 + 0.06 * debt[:-1] + 0.5 * gap[1:] + noise]
    table = pd.DataFrame({"debt": debt, "primary_balance": balance}, index=years)
    return table, pd.Series(gap, index=years)


def test_fiscal_reaction_recovers_the_response():
    table, gap = known_reaction()
    fit = fiscal.fiscal_reaction(table, gap)["coefficient"]
    assert fit[RHO] == pytest.approx(0.06, abs=0.02)
    assert fit["output gap"] == pytest.approx(0.5, abs=0.1)
    # An exceptional shift in two years is absorbed by an indicator variable and does not bias rho.
    shocked = table.copy()
    shocked.loc[[2000, 2001], "primary_balance"] -= 0.06
    fixed = fiscal.fiscal_reaction(shocked, gap, dummies={"shock": [2000, 2001]})["coefficient"]
    assert fixed["shock"] == pytest.approx(-0.06, abs=0.005)
    assert fixed[RHO] == pytest.approx(fit[RHO], abs=0.005)
    part = fiscal.fiscal_reaction(table, gap, years=(1970, 1999))
    assert part.attrs["years"] == "1970-1999" and part.attrs["n"] == 30


def test_versions_of_the_regression_side_by_side():
    table, gap = known_reaction()
    versions = {"all years": {}, "from 1990": {"years": (1990, 2024)}}
    compared = fiscal.compare_reactions(table, gap, versions)
    for name, options in versions.items():
        fit = fiscal.fiscal_reaction(table, gap, **options)
        row = compared.loc[name]
        assert row["rho"] == fit.loc[RHO, "coefficient"]
        assert row["p-value"] == fit.loc[RHO, "p-value"]
        assert row["output gap coefficient"] == fit.loc["output gap", "coefficient"]
        assert (row["R^2"], row["sample"]) == (fit.attrs["r2"], fit.attrs["years"])


def test_reaction_by_regime_recovers_known_responses():
    rng = np.random.default_rng(3)
    years = pd.RangeIndex(1960, 2020, name="year")
    debt = pd.Series(0.6 + np.cumsum(rng.normal(0, 0.03, years.size)), index=years)
    rho = np.where(years < 1990, 0.0, 0.05)
    balance = -0.02 + rho * debt.shift(1).fillna(0.6) + rng.normal(0, 0.001, years.size)
    table = pd.DataFrame({"debt": debt, "primary_balance": balance}, index=years)
    gap = pd.Series(rng.normal(0, 0.01, years.size), index=years)
    regimes = {"before": (1961, 1989), "after": (1990, 2019)}
    out = fiscal.reaction_by_regime(table, gap, regimes, dummies={"one-off": [1995]})
    assert out.loc["before", "rho"] == pytest.approx(0.0, abs=0.01)
    assert out.loc["after", "rho"] == pytest.approx(0.05, abs=0.01)
    assert out["dummies"].tolist() == ["none", "one-off"]  # used where it has some years
