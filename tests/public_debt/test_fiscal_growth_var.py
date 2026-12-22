"""HP filter, OLS/Newey-West, fiscal reaction, VAR(1) and growth accounting."""

import numpy as np
import pandas as pd
import pytest

from public_debt import fiscal, growth, synthetic
from public_debt.var import fit_var1


def test_hp_filter_limits():
    line = 3.0 + 0.2 * np.arange(40)
    np.testing.assert_allclose(fiscal.hp_filter(line, 1600.0), line, atol=1e-9)   # a line is its own trend
    y = np.random.default_rng(0).standard_normal(30)
    np.testing.assert_allclose(fiscal.hp_filter(y, 1e-10), y, atol=1e-8)        # lambda -> 0: no smoothing
    for n in (3, 4, 30):                                                         # dense solution of the same system
        D = np.diff(np.eye(n), n=2, axis=0)
        np.testing.assert_allclose(fiscal.hp_filter(y[:n]), np.linalg.solve(np.eye(n) + 100.0 * D.T @ D, y[:n]), atol=1e-12)
    with pytest.raises(ValueError, match="three observations"):
        fiscal.hp_filter(y[:2])


def test_ols_matches_lstsq_and_newey_west_zero_lag_is_white():
    rng = np.random.default_rng(1)
    X = np.column_stack([np.ones(200), rng.standard_normal(200)])
    y = X @ [1.0, 2.0] + rng.standard_normal(200)
    res = fiscal.ols(y, X)
    np.testing.assert_allclose(res["coef"], np.linalg.lstsq(X, y, rcond=None)[0], rtol=1e-12)
    white = fiscal.ols(y, X, newey_west_lags=0)
    e = res["resid"]
    meat = (X * e[:, None]).T @ (X * e[:, None])
    bread = np.linalg.inv(X.T @ X)
    np.testing.assert_allclose(white["se"], np.sqrt(np.diag(bread @ meat @ bread * 200 / 198)), rtol=1e-12)


def test_fiscal_reaction_recovers_the_response():
    rng = np.random.default_rng(2)
    years = np.arange(1960, 2025)
    debt = 0.6 + np.cumsum(0.01 * rng.standard_normal(years.size))
    gap = 0.01 * rng.standard_normal(years.size)
    pb = np.r_[np.nan, -0.02 + 0.06 * debt[:-1] + 0.5 * gap[1:] + 0.002 * rng.standard_normal(years.size - 1)]
    frame = pd.DataFrame({"debt": debt, "primary_balance": pb}, index=years)
    table = fiscal.fiscal_reaction(frame, pd.Series(gap, index=years))
    assert table.loc["lagged debt ratio (rho)", "coefficient"] == pytest.approx(0.06, abs=0.02)
    assert table.loc["output gap", "coefficient"] == pytest.approx(0.5, abs=0.1)
    # An exceptional shift in two years is absorbed by an indicator variable and does not bias rho.
    shocked = frame.copy()
    shocked.loc[[2000, 2001], "primary_balance"] -= 0.06
    biased = fiscal.fiscal_reaction(shocked, pd.Series(gap, index=years))
    fixed = fiscal.fiscal_reaction(shocked, pd.Series(gap, index=years), dummies={"shock": [2000, 2001]})
    assert fixed.loc["shock", "coefficient"] == pytest.approx(-0.06, abs=0.005)
    assert fixed.loc["lagged debt ratio (rho)", "coefficient"] == pytest.approx(table.loc["lagged debt ratio (rho)", "coefficient"], abs=0.005)
    assert "shock" not in biased.index
    sub = fiscal.fiscal_reaction(frame, pd.Series(gap, index=years), years=(1970, 1999))
    assert sub.attrs["years"] == "1970-1999" and sub.attrs["n"] == 30


def test_var1_recovers_dynamics():
    rng = np.random.default_rng(3)
    A = np.array([[0.4, 0.0, -0.1], [0.1, 0.6, 0.0], [0.0, 0.2, 0.8]])
    u = np.zeros((20_000, 3))
    for t in range(1, u.shape[0]):
        u[t] = A @ u[t - 1] + rng.normal(0, [0.01, 0.005, 0.004])
    frame = pd.DataFrame(u + [0.01, 0.02, 0.03], columns=["real_growth", "inflation", "long_rate"])
    var = fit_var1(frame)
    np.testing.assert_allclose(var.A, A, atol=0.03)
    np.testing.assert_allclose(var.mean, [0.01, 0.02, 0.03], atol=0.001)
    np.testing.assert_allclose(np.sqrt(np.diag(var.residual_cov)), [0.01, 0.005, 0.004], rtol=0.03)
    assert var.stable


def test_var1_shocks_are_centred_and_have_the_unbiased_variance():
    # A short sample, as in the sustainability notebook: each equation is an OLS regression with a constant.
    names = ["real_growth", "inflation", "long_rate"]
    x = np.random.default_rng(4).normal([0.01, 0.02, 0.04], [0.02, 0.01, 0.01], (30, 3))
    var = fit_var1(pd.DataFrame(x, columns=names, index=range(1996, 2026)))
    assert var.sample == "1996-2025" and var.residuals.shape == (29, 3)
    np.testing.assert_allclose(var.residuals.mean(axis=0), 0.0, atol=1e-16)
    X = np.column_stack([np.ones(29), x[:-1]])
    for j in range(3):
        res = fiscal.ols(x[1:, j], X)
        np.testing.assert_allclose(var.A[j], res["coef"][1:], atol=1e-12)
        assert var.residual_cov[j, j] == pytest.approx(res["resid"] @ res["resid"] / (29 - 4), rel=1e-10)
        assert var.mean[j] == pytest.approx(res["coef"][0] + res["coef"][1:] @ var.mean, rel=1e-10)
    np.testing.assert_allclose(var.residual_cov, np.cov(var.residuals, rowvar=False, ddof=0), atol=1e-18)
    np.testing.assert_allclose(var.last_deviation(pd.DataFrame(x, columns=names)), x[-1] - var.mean, atol=1e-16)
    with pytest.raises(ValueError, match="complete years"):
        fit_var1(pd.DataFrame(x[:5], columns=names))


def test_growth_decomposition_is_exact():
    lp = synthetic.labour_and_population()
    dec = growth.decompose(lp)
    parts = dec.drop(columns="GDP per capita").sum(axis=1)
    np.testing.assert_allclose(parts, dec["GDP per capita"], atol=1e-14)
