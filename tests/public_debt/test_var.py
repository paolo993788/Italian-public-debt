"""VAR(1) of growth, inflation and interest rate: recovered dynamics and properties of the
shocks."""

import numpy as np
import pandas as pd
import pytest

from public_debt import fiscal
from public_debt.var import fit_var1

NAMES = ["real_growth", "inflation", "long_rate"]


def test_estimate_recovers_the_dynamics():
    rng = np.random.default_rng(3)
    A = np.array([[0.4, 0.0, -0.1], [0.1, 0.6, 0.0], [0.0, 0.2, 0.8]])
    mean, size = [0.01, 0.02, 0.03], [0.01, 0.005, 0.004]
    u = np.zeros((20_000, 3))
    for t in range(1, len(u)):
        u[t] = A @ u[t - 1] + rng.normal(0, size)
    var = fit_var1(pd.DataFrame(u + mean, columns=NAMES))
    np.testing.assert_allclose(var.A, A, atol=0.03)
    np.testing.assert_allclose(var.mean, mean, atol=0.001)
    np.testing.assert_allclose(np.sqrt(np.diag(var.residual_cov)), size, rtol=0.03)
    assert var.stable


def test_shocks_are_centred_and_have_the_unbiased_variance():
    # A short sample, as in notebook 4: each equation is an OLS regression with a constant.
    x = np.random.default_rng(4).normal([0.01, 0.02, 0.04], [0.02, 0.01, 0.01], (30, 3))
    frame = pd.DataFrame(x, columns=NAMES, index=range(1996, 2026))
    var = fit_var1(frame)
    assert var.sample == "1996-2025" and var.residuals.shape == (29, 3)
    np.testing.assert_allclose(var.residuals.mean(axis=0), 0.0, atol=1e-16)
    X = np.column_stack([np.ones(29), x[:-1]])
    for j in range(3):
        fit = fiscal.ols(x[1:, j], X)
        constant, slopes = fit["coef"][0], fit["coef"][1:]
        np.testing.assert_allclose(var.A[j], slopes, atol=1e-12)
        variance = fit["resid"] @ fit["resid"] / (29 - 4)
        assert var.residual_cov[j, j] == pytest.approx(variance, rel=1e-10)
        assert var.mean[j] == pytest.approx(constant + slopes @ var.mean, rel=1e-10)
    covariance = np.cov(var.residuals, rowvar=False, ddof=0)
    np.testing.assert_allclose(var.residual_cov, covariance, atol=1e-18)
    np.testing.assert_allclose(var.last_deviation(frame), x[-1] - var.mean, atol=1e-16)
    with pytest.raises(ValueError, match="complete years"):
        fit_var1(frame.iloc[:5])
