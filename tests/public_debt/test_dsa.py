"""Projections and simulations of the C++ engine: identity of the debt, limiting cases, plans."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from public_debt import accounting, dsa
from public_debt.data import synthetic
from public_debt.var import VAR1, fit_var1

NAMES = ["real_growth", "inflation", "long_rate"]


def no_shocks() -> VAR1:
    return VAR1(NAMES, np.zeros(3), np.zeros((3, 3)), np.zeros((5, 3)), "none")


def random_shocks(seed: int) -> VAR1:
    residuals = np.random.default_rng(seed).normal(0, [0.015, 0.008, 0.006], (40, 3))
    return VAR1(NAMES, np.zeros(3), np.diag([0.3, 0.5, 0.6]), residuals, "simulated")


def baseline(shocks: VAR1, primary_balance=0.01, **options) -> dsa.Baseline:
    """Debt of 135% of GDP at 3.5%, and ten years without policy changes."""
    scenario = dsa.Scenario.constant(2025, 10, 0.008, 0.02, 0.037, primary_balance, sfa=0.001)
    return dsa.Baseline(1.35, 0.035, scenario, shocks, **options)


def test_projection_matches_the_identity_of_the_accounts():
    base = baseline(no_shocks())
    s, out = base.scenario, base.project()
    rates = [0.035]
    for market_rate in s.market_rate:
        rates.append(0.85 * rates[-1] + 0.15 * market_rate)
    paths = (rates[1:], s.growth, s.inflation, s.primary_balance, s.sfa)
    np.testing.assert_allclose(out["debt"], accounting.replay(1.35, *paths), rtol=1e-13)
    np.testing.assert_allclose(out["effective_rate"], rates[1:], rtol=1e-13)
    fixed = base.project(refinancing_share=0.0)  # no debt pays the market rate
    np.testing.assert_allclose(fixed["effective_rate"], 0.035, rtol=1e-15)


def test_stabilising_primary_balance_keeps_debt_constant():
    balance = float(accounting.stabilising_primary_balance(1.35, 0.035, 0.008, 0.02))
    scenario = dsa.Scenario.constant(2025, 8, 0.008, 0.02, 0.035, balance)
    base = dsa.Baseline(1.35, 0.035, scenario, no_shocks())
    np.testing.assert_allclose(base.project(refinancing_share=0.0)["debt"], 1.35, rtol=1e-12)


def test_simulation_without_shocks_equals_the_projection():
    base = baseline(no_shocks())
    paths = base.simulate(n_paths=50, seed=1)["paths"]
    np.testing.assert_allclose(paths, np.tile(base.project()["debt"], (50, 1)), rtol=1e-13)


def test_fiscal_reaction_reduces_dispersion_and_threads_are_irrelevant():
    base = baseline(random_shocks(0))
    loose, tight = (
        replace(base, rho=rho).simulate(n_paths=20_000, seed=2)["paths"][:, -1]
        for rho in (0.0, 0.05)
    )
    assert tight.std() < loose.std()
    one, four = (base.simulate(n_paths=500, seed=3, n_threads=n)["paths"] for n in (1, 4))
    np.testing.assert_array_equal(one, four)


def test_fan_percentiles_and_probabilities_match_numpy():
    base = baseline(random_shocks(4))
    for n_paths in (1, 2, 999):
        fan = base.simulate(n_paths=n_paths, seed=5)
        paths = fan["paths"]
        assert paths.shape == (n_paths, 10)
        assert list(fan["percentiles"]) == [f"p{q}" for q in dsa.PERCENTILES]
        expected = np.percentile(paths, dsa.PERCENTILES, axis=0).T
        np.testing.assert_allclose(fan["percentiles"], expected, rtol=1e-14)
        above = (paths > 1.35).mean(axis=0)
        np.testing.assert_array_equal(fan["prob_higher_than_start"], above)


def test_resampled_shocks_leave_the_fan_centred_on_the_projection():
    # Shocks scaled down to 1%, so that only their mean matters: the convexity of debt in the
    # shocks is of second order.
    rng = np.random.default_rng(6)
    x = np.zeros((31, 3))
    for t in range(1, 31):
        x[t] = np.diag([0.2, 0.5, 0.8]) @ x[t - 1] + rng.normal(0, [0.025, 0.012, 0.009])
    shocks = fit_var1(pd.DataFrame(x + [0.01, 0.02, 0.04], columns=NAMES))
    base = baseline(replace(shocks, residuals=0.01 * shocks.residuals))
    final = base.simulate(n_paths=100_000, seed=7)["paths"][:, -1]
    expected = base.project()["debt"].iloc[-1]
    assert abs(final.mean() - expected) < 4 * final.std() / np.sqrt(final.size)


def test_adjustment_risk_equals_a_separate_simulation_of_each_plan():
    options = {"u0": (0.01, 0.0, 0.002), "rho": 0.02, "sigma_pb": 0.004}
    base = baseline(random_shocks(1), primary_balance=0.0, **options)
    steps, lengths, last = [0.0, 0.004, 0.008], [4, 7], 2034 - 2025
    for reference_year in (None, 2028):
        risk = base.adjustment_risk(steps, lengths, 3000, 3, reference_year)
        for step in steps:
            for length in lengths:
                plan = base.scenario.with_adjustment(step, length)
                paths = base.simulate(plan, n_paths=3000, seed=3)["paths"]
                start = 1.35 if reference_year is None else paths[:, 2028 - 2025]
                assert risk.loc[step, length] == np.mean(paths[:, last] > start)
        assert np.all(np.diff(risk, axis=0) <= 0)  # more adjustment, lower probability


def test_required_adjustment_is_the_smallest_step_that_meets_the_probability():
    base = baseline(random_shocks(1), primary_balance=0.0)
    draws = {"n_paths": 3000, "seed": 3}
    for probability in (0.1, 0.3, 0.55):
        required = base.required_adjustment([4, 7], probability, **draws)
        assert required[7] < required[4]  # the same goal, spread over more years
        for length, step in required.items():
            around = [step + 1e-12, step - 1e-9]
            met, missed = base.adjustment_risk(around, [length], **draws)[length]
            assert met <= probability < missed
    rich = baseline(random_shocks(1), primary_balance=0.06)
    assert rich.required_adjustment([4], 0.3, **draws)[4] < 0  # met with room to spare
    with pytest.raises(ValueError, match="between 0 and 1"):
        base.required_adjustment([4], 1.0, **draws)


def test_fiscal_multiplier_moves_growth_and_the_primary_balance():
    scenario = baseline(no_shocks()).scenario
    plain, costly = (scenario.with_adjustment(0.005, 2, multiplier=m) for m in (0.0, 0.8))
    np.testing.assert_allclose(
        np.subtract(plain.primary_balance, scenario.primary_balance), [0.005] + [0.01] * 9
    )
    assert plain.growth == scenario.growth
    gap = np.array([-0.004, -0.006, -0.003, -0.0015])  # -m x, then half of the previous gap - m x
    growth = np.subtract(costly.growth, scenario.growth)[:4]
    np.testing.assert_allclose(growth, np.diff(np.r_[0.0, gap]), atol=1e-15)
    balance = np.subtract(costly.primary_balance, plain.primary_balance)[:4]
    np.testing.assert_allclose(balance, 0.5 * gap, atol=1e-15)


def test_baseline_starts_from_the_last_observation():
    italy, yields = synthetic.fiscal_dataset(), synthetic.bond_yields()
    base = dsa.Baseline.from_data(italy, yields, growth=0.01, epsilon=0.4)
    assert base.last_year == italy.index[-1] and len(base.scenario.years) == 10
    assert (base.debt, base.effective_rate) == tuple(italy[["debt", "effective_rate"]].iloc[-1])
    assert set(base.scenario.growth) == {0.01} and set(base.scenario.inflation) == {0.02}
    assert base.scenario.primary_balance[0] == italy["primary_balance"].iloc[-1]
    assert base.scenario.market_rate[0] == yields["IT"].iloc[-1] / 100
    assert (base.refinancing_share, base.epsilon, base.shocks.names) == (0.15, 0.4, NAMES)


def test_checks_of_the_fiscal_rules_on_a_known_path():
    debt = [1.02, 1.00, 0.985, 0.99]
    balance = [-0.035, -0.02, -0.012, -0.012]
    path = pd.DataFrame({"debt": debt, "overall balance": balance}, index=range(2026, 2030))
    checks = dsa.eu_rules_check(path, start_debt=1.04, adjustment_end_year=2028)
    assert checks.tolist()[:4] == [True, True, True, False]  # debt rises again after the plan
    assert checks.iloc[4] == pytest.approx(-100 * (1.04 - 0.985) / 3)
    slow = dsa.eu_rules_check(path, start_debt=1.01, adjustment_end_year=2028)
    assert not slow["average debt decline >= 1 pp per year"]
    assert dsa.eu_rules_check(path, start_debt=0.89, adjustment_end_year=2028).iloc[1]  # below 90%
