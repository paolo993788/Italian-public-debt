"""C++ debt engine: identity, stabilisation, deterministic limit of the stochastic model, adjustment plans."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from public_debt import accounting, dsa
from public_debt.var import VAR1, fit_var1


def scenario(pb=0.01):
    return dsa.Scenario.constant(2025, 10, growth=0.008, inflation=0.02, market_rate=0.037, primary_balance=pb, sfa=0.001)


def zero_var():
    return VAR1(["g", "pi", "r"], np.zeros(3), np.zeros((3, 3)), np.zeros((5, 3)), "none")


def simulated_var(seed):
    residuals = np.random.default_rng(seed).normal(0, [0.015, 0.008, 0.006], (40, 3))
    return VAR1(["g", "pi", "r"], np.zeros(3), np.diag([0.3, 0.5, 0.6]), residuals, "simulated")


def test_projection_matches_python_identity():
    s = scenario()
    out = dsa.project(1.35, 0.035, 0.15, s)
    i = [0.035]
    for r in s.market_rate:
        i.append(0.85 * i[-1] + 0.15 * r)
    expected = accounting.replay(1.35, i[1:], s.growth, s.inflation, s.primary_balance, s.sfa)
    np.testing.assert_allclose(out["debt"], expected, rtol=1e-13)
    np.testing.assert_allclose(out["effective_rate"], i[1:], rtol=1e-13)


def test_stabilising_primary_balance_keeps_debt_constant():
    d0, i, g, pi = 1.35, 0.035, 0.008, 0.02
    pb = float(accounting.stabilising_primary_balance(d0, i, g, pi))
    s = dsa.Scenario.constant(2025, 8, g, pi, i, pb, 0.0)
    out = dsa.project(d0, i, 0.0, s)
    np.testing.assert_allclose(out["debt"], d0, rtol=1e-12)


def test_stochastic_without_shocks_equals_deterministic():
    s = scenario()
    det = dsa.project(1.35, 0.035, 0.15, s)["debt"].to_numpy()
    fan = dsa.stochastic(1.35, 0.035, 0.15, s, zero_var(), n_paths=50, seed=1)
    np.testing.assert_allclose(fan["paths"], np.tile(det, (50, 1)), rtol=1e-13)


def test_fiscal_reaction_reduces_dispersion_and_threads_are_irrelevant():
    var, s = simulated_var(0), scenario()
    loose = dsa.stochastic(1.35, 0.035, 0.15, s, var, rho=0.0, n_paths=20_000, seed=2)["paths"][:, -1]
    tight = dsa.stochastic(1.35, 0.035, 0.15, s, var, rho=0.05, n_paths=20_000, seed=2)["paths"][:, -1]
    assert tight.std() < loose.std()
    one = dsa.stochastic(1.35, 0.035, 0.15, s, var, n_paths=500, seed=3, n_threads=1)
    four = dsa.stochastic(1.35, 0.035, 0.15, s, var, n_paths=500, seed=3, n_threads=4)
    np.testing.assert_array_equal(one["paths"], four["paths"])


def test_fan_percentiles_and_probabilities_match_numpy():
    s = scenario()
    for n_paths in (1, 2, 999):
        fan = dsa.stochastic(1.35, 0.035, 0.15, s, simulated_var(4), n_paths=n_paths, seed=5)
        assert fan["paths"].shape == (n_paths, 10) and list(fan["percentiles"].columns[:2]) == ["p5", "p10"]
        expected = np.percentile(fan["paths"], dsa.PERCENTILES, axis=0).T
        np.testing.assert_allclose(fan["percentiles"], expected, rtol=1e-14)
        np.testing.assert_array_equal(fan["prob_higher_than_start"], (fan["paths"] > 1.35).mean(axis=0))


def test_resampled_var_shocks_leave_the_fan_centred_on_the_projection():
    # Shocks scaled down to 1%, so that only their mean matters: the convexity of debt in the shocks is of second order.
    rng = np.random.default_rng(6)
    x = np.zeros((31, 3))
    for t in range(1, 31):
        x[t] = np.diag([0.2, 0.5, 0.8]) @ x[t - 1] + rng.normal(0, [0.025, 0.012, 0.009])
    var = fit_var1(pd.DataFrame(x + [0.01, 0.02, 0.04], columns=["real_growth", "inflation", "long_rate"]))
    small, s = replace(var, residuals=0.01 * var.residuals), scenario()
    final = dsa.stochastic(1.35, 0.035, 0.15, s, small, n_paths=100_000, seed=7)["paths"][:, -1]
    expected = dsa.project(1.35, 0.035, 0.15, s)["debt"].iloc[-1]
    assert abs(final.mean() - expected) < 4 * final.std() / np.sqrt(final.size)


def test_adjustment_grid_equals_a_separate_simulation_of_each_plan():
    var, s = simulated_var(1), scenario(pb=0.0)
    steps, lengths = [0.0, 0.004, 0.008], [4, 7]
    shocks = dict(u0=[0.01, 0.0, 0.002], rho=0.02, sigma_pb=0.004, n_paths=3000, seed=3)
    for reference_year in (None, 2028):
        grid = dsa.adjustment_grid(1.35, 0.035, 0.15, s, var, steps, lengths, reference_year, 2034, **shocks)
        for step in steps:
            for years in lengths:
                paths = dsa.stochastic(1.35, 0.035, 0.15, s.with_adjustment(step, years), var, **shocks)["paths"]
                start = 1.35 if reference_year is None else paths[:, 2028 - 2025]
                assert grid.loc[step, years] == np.mean(paths[:, 2034 - 2025] > start)
        assert np.all(np.diff(grid.to_numpy(), axis=0) <= 0)            # more adjustment, lower probability


def test_required_adjustment_is_the_smallest_step_that_meets_the_probability():
    var, s = simulated_var(1), scenario(pb=0.0)
    plan = dict(reference_year=None, target_year=2034, n_paths=3000, seed=3)
    for probability in (0.1, 0.3, 0.55):
        required = dsa.required_adjustment(1.35, 0.035, 0.15, s, var, [4, 7], probability=probability, **plan)
        assert required[7] < required[4]                                # the same goal, spread over more years
        for years, step in required.items():
            met, missed = dsa.adjustment_grid(1.35, 0.035, 0.15, s, var, [step + 1e-12, step - 1e-9], [years], **plan)[years]
            assert met <= probability < missed
    room = dsa.required_adjustment(1.35, 0.035, 0.15, scenario(pb=0.06), var, [4], **plan)
    assert room[4] < 0                                                  # the criterion holds with a looser budget
    with pytest.raises(ValueError, match="between 0 and 1"):
        dsa.required_adjustment(1.35, 0.035, 0.15, s, var, [4], probability=1.0, **plan)


def test_fiscal_multiplier_moves_growth_and_the_primary_balance():
    s = scenario()
    plain, costly = s.with_adjustment(0.005, 2), dsa.with_fiscal_multiplier(s, 0.005, 2, multiplier=0.8, gap_persistence=0.5)
    gap = np.array([-0.004, -0.006, -0.003, -0.0015])                   # -m x, then half of the previous gap - m x
    np.testing.assert_allclose(np.subtract(costly.growth, s.growth)[:4], np.diff(np.r_[0.0, gap]), atol=1e-15)
    np.testing.assert_allclose(np.subtract(costly.primary_balance, plain.primary_balance)[:4], 0.5 * gap, atol=1e-15)
    assert dsa.with_fiscal_multiplier(s, 0.005, 2, multiplier=0.0) == plain
