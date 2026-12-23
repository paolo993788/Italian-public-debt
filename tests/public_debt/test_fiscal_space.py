"""Panel regressions against direct formulas, limiting cases of the debt limit, spreads."""

import numpy as np
import pandas as pd
import pytest
from scipy import optimize, stats

from public_debt import fiscal_space as fs
from public_debt.data import synthetic
from public_debt.fiscal import output_gap


def simulated(n_geo=8, years=range(2000, 2030), seed=3, noise=0.01):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_geo):
        mu = rng.normal(0, 0.02)
        for t in years:
            x1, x2 = rng.normal(1, 0.3), rng.normal(0, 0.02)
            rows.append({
                "geo": f"G{i}",
                "year": t,
                "x1": x1,
                "x2": x2,
                "y": mu + 0.05 * x1 + 0.4 * x2 + 0.01 * np.sin(t) + noise * rng.standard_normal(),
            })
    return pd.DataFrame(rows)


def panel():
    """Synthetic panel with the variables of the regressions."""
    return fs.prepare(synthetic.panel_dataset(fs.ADVANCED_EU))


def test_preparation_adds_lags_spread_and_gap_country_by_country():
    raw = synthetic.panel_dataset(("DE", "IT")).drop(columns="gap")
    table = fs.prepare(raw).set_index(["geo", "year"])
    italy, germany = table.loc["IT"], table.loc["DE"]
    np.testing.assert_allclose(italy["spread"], italy["yield"] - germany["yield"])
    assert (germany["spread"] == 0).all() and np.isnan(italy["debt_lag"].iloc[0])
    np.testing.assert_array_equal(italy["debt_lag"].iloc[1:], italy["debt"].iloc[:-1])
    np.testing.assert_array_equal(italy["pb_lag"].iloc[1:], italy["primary_balance"].iloc[:-1])
    gap = output_gap((1 + italy["real_growth"]).cumprod())
    np.testing.assert_allclose(italy["gap"], gap, atol=1e-12)


def test_within_estimator_equals_dummy_variable_regression():
    df = simulated()
    for time_effects in (False, True):
        res = fs.within_regression(df, "y", ["x1", "x2"], time_effects=time_effects, se="classical")
        D = pd.get_dummies(df["geo"], dtype=float)
        parts = [df[["x1", "x2"]], D]
        if time_effects:
            parts.append(pd.get_dummies(df["year"], dtype=float).iloc[:, 1:])
        Z = pd.concat(parts, axis=1).to_numpy()
        beta = np.linalg.lstsq(Z, df["y"].to_numpy(), rcond=None)[0]
        np.testing.assert_allclose(res["coef"].to_numpy(), beta[:2], rtol=1e-9)
        # entity effect + average year effect reproduces the mean fitted intercept
        fitted = Z @ beta
        implied = (
            res["fixed_effects"].reindex(df["geo"]).to_numpy()
            + df[["x1", "x2"]].to_numpy() @ res["coef"].to_numpy()
        )
        if time_effects:
            implied = (
                implied
                + df["year"]
                .map({
                    **{y: 0.0 for y in df["year"].unique()},
                    **{int(k.split("_")[1]): v for k, v in res["time_coef"].items()},
                })
                .to_numpy()
            )
        np.testing.assert_allclose(implied, fitted, atol=1e-10)
    assert abs(res["coef"]["x1"] - 0.05) < 0.01 and abs(res["coef"]["x2"] - 0.4) < 0.1


def test_standard_errors_match_direct_formulas():
    df = simulated(seed=4)
    dk = fs.within_regression(df, "y", ["x1", "x2"], se="driscoll_kraay", lags=0)
    cl = fs.within_regression(df, "y", ["x1", "x2"], se="cluster")
    dm = df[["y", "x1", "x2"]] - df.groupby("geo")[["y", "x1", "x2"]].transform("mean")
    Z, Y = dm[["x1", "x2"]].to_numpy(), dm["y"].to_numpy()
    b = np.linalg.solve(Z.T @ Z, Z.T @ Y)
    u = Y - Z @ b
    ZZi = np.linalg.inv(Z.T @ Z)
    h_t = pd.DataFrame(Z * u[:, None]).groupby(df["year"].to_numpy()).sum().to_numpy()
    np.testing.assert_allclose(
        dk["se"].to_numpy(), np.sqrt(np.diag(ZZi @ h_t.T @ h_t @ ZZi)), rtol=1e-10
    )
    h_g = pd.DataFrame(Z * u[:, None]).groupby(df["geo"].to_numpy()).sum().to_numpy()
    G, n, k = 8, len(Y), 2
    adj = G / (G - 1) * (n - 1) / (n - k)
    np.testing.assert_allclose(
        cl["se"].to_numpy(), np.sqrt(np.diag(adj * ZZi @ h_g.T @ h_g @ ZZi)), rtol=1e-10
    )
    lagged = fs.within_regression(df, "y", ["x1", "x2"], se="driscoll_kraay", lags=3)
    assert np.all(lagged["se"] > 0)


def test_required_balance_and_debt_limit_limiting_cases():
    r, g = 0.04, 0.02
    assert fs.required_balance(1.0, r, g) == pytest.approx(0.02 / 1.02)
    # a reaction steeper than (r - g)/(1 + g) everywhere: no upper limit
    assert np.isinf(fs.debt_limit(lambda d: 0.01 + 0.05 * np.asarray(d), r, g))
    # a reaction below the line everywhere: no sustainable debt level
    assert np.isnan(fs.debt_limit(lambda d: -0.05 + 0.0 * np.asarray(d), r, g))
    # cubic with fatigue: the limit is the upper root of pb(d) = required(d)
    pb = lambda d: -0.02 + 0.12 * np.asarray(d) - 0.04 * np.asarray(d) ** 3  # noqa: E731
    root = optimize.brentq(lambda d: pb(d) - fs.required_balance(d, r, g), 1.0, 3.0)
    assert fs.debt_limit(pb, r, g) == pytest.approx(root, abs=1e-12)
    # a debt-dependent interest rate lowers the limit
    assert fs.debt_limit(pb, r, g, kappa=0.02, d0=1.0) < fs.debt_limit(pb, r, g)


def test_reaction_function_and_draws_on_the_simulated_panel():
    data = panel()
    res = fs.fiscal_reaction_panel(data, degree=3)
    assert res["coef"]["gap"] == pytest.approx(0.4, abs=0.1)
    d = np.array([0.5, 1.0])
    geo = data["geo"].iloc[0]
    assert fs.reaction(res, geo, d).shape == (2,)
    # without parameter uncertainty every draw is the debt limit of the estimated reaction function
    for degree, time_effects in ((1, False), (3, False), (3, True)):
        res = fs.fiscal_reaction_panel(data, degree=degree, time_effects=time_effects)
        frozen = dict(res, cov=res["cov"] * 0.0)
        for r, kappa in ((0.03, 0.0), (0.035, 0.02), (0.06, 0.0)):
            draws = fs.debt_limit_draws(frozen, geo, r, 0.02, kappa=kappa, d0=1.2, n_draws=5)
            expected = fs.debt_limit(
                lambda x, res=res: fs.reaction(res, geo, x), r, 0.02, kappa=kappa, d0=1.2
            )
            np.testing.assert_allclose(draws, expected, atol=1e-12)


def test_summary_of_the_debt_limit_counts_the_extreme_draws():
    fit = fs.fiscal_reaction_panel(panel(), degree=3)
    out = fs.limit_summary(fit, "IT", 0.05, 0.02, current=1.2, n_draws=2000, seed=4)
    draws = fs.debt_limit_draws(fit, "IT", 0.05, 0.02, d0=1.2, n_draws=2000, seed=4)
    assert out["P(no sustainable level)"] == np.isnan(draws).mean()
    below = np.isnan(draws) | (draws < 1.2)  # without a sustainable level any debt is too high
    assert out["P(limit below current debt)"] == below.mean()
    known = np.where(np.isinf(draws), fs.MAX_DEBT, np.nan_to_num(draws))
    interval = [out[k] for k in ("5%", "median", "95%")]
    np.testing.assert_allclose(interval, np.percentile(known, [5, 50, 95]))
    expected = fs.debt_limit(lambda debt: fs.reaction(fit, "IT", debt), 0.05, 0.02)
    np.testing.assert_equal(out["limit"], expected)


def test_table_of_the_coefficients():
    data = panel()
    fits = {d: fs.fiscal_reaction_panel(data, degree=d) for d in (1, 3)}
    table = fs.coefficient_table(fits)
    b = fits[1]["coef"]["debt_lag"], fits[1]["se"]["debt_lag"]
    assert (
        table.loc[1, "debt_lag"] == f"{b[0]:.3f} ({b[1]:.3f})" and table.loc[1, "debt_lag^3"] == ""
    )
    low, high = table.loc[3, "response rises between (% of GDP)"].rsplit("-", 1)
    slope = [
        fs.reaction(fits[3], "IT", d / 100 + np.array([-1e-3, 1e-3]))
        for d in map(float, (low, high))
    ]
    ends = np.diff(slope).ravel() / 2e-3  # the response to debt is close to zero at both ends
    assert np.abs(ends).max() < 0.01


def test_debt_limits_are_the_largest_roots_of_the_cubic():
    # cubics, parabolas, lines and constants, checked against the eigenvalues of the companion
    # matrix
    c = np.random.default_rng(8).normal(0, [0.05, 0.3, 0.3, 0.1], (3000, 4))
    c[:900, 3] = c[:500, 2] = c[:50, 1] = 0.0
    limits = fs._largest_crossing(*c.T)
    for coefficients, limit in zip(c, limits):
        polynomial = np.polynomial.Polynomial(coefficients).trim()
        roots = polynomial.roots() if polynomial.degree() > 0 else np.array([])
        roots = roots[np.isreal(roots)].real
        inside = roots[(roots >= 0) & (roots <= fs.MAX_DEBT)]
        if polynomial(fs.MAX_DEBT) >= 0:
            assert np.isposinf(limit)
        elif inside.size:
            assert limit == pytest.approx(inside.max(), abs=1e-9)
        else:
            assert np.isnan(limit)
    assert np.isnan(limits).any() and np.isinf(limits).any() and np.isfinite(limits).sum() > 500


def test_spread_regression_detects_the_post_2008_change():
    others = [geo for geo in fs.ADVANCED_EU if geo != "DE"]
    res = fs.spread_regression(panel(), others, first_year=1996)
    assert res["coef"]["debt_lag x post"] > 0 and res["t"]["debt_lag x post"] > 2
    names = ["debt_lag", "debt_lag x post"]
    test = fs.wald_test(res, names)
    assert test["estimate"] == pytest.approx(res["coef"][names].sum())
    (a, ab), (_, b) = res["cov"].loc[names, names].to_numpy()
    assert test["se"] == pytest.approx(np.sqrt(a + b + 2 * ab))
    assert test["p_value"] == pytest.approx(2 * stats.norm.sf(test["estimate"] / test["se"]))
    fund = fs.fundamental_spread(res, "IT")
    np.testing.assert_allclose(fund["actual"], fund["fundamental"] + fund["residual"], atol=1e-12)
