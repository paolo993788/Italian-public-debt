"""VAR(1) for the macroeconomic drivers of debt (real growth, inflation, long-term rate).

The model x_t = c + A x_{t-1} + e_t is estimated by OLS and used in deviations from its
unconditional mean m = (I - A)^{-1} c, that is u_t = A u_{t-1} + e_t with u_t = x_t - m. The
stochastic debt sustainability analysis resamples the residuals, so that their joint
distribution (fat tails, falling growth together with rising rates) is preserved. The
simulated shocks have the right centre and size because of two properties:

* the constant makes the mean of the residuals exactly zero. Resampling a bootstrap needs
  centred residuals (Freedman, 1981): otherwise the average shock moves every simulated path
  away from the baseline, year after year;
* OLS residuals are smaller than the errors they estimate, so they are multiplied by
  sqrt(n / (n - k)), with n observations and k coefficients in each equation: their mean
  square is then the unbiased estimate of the error variance.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class VAR1:
    """An estimated VAR(1) in deviations from the mean of the process."""

    names: list
    mean: np.ndarray  # unconditional mean of the process
    A: np.ndarray
    residuals: np.ndarray  # centred and rescaled, one row per year: the shocks to resample
    sample: str

    @property
    def stable(self) -> bool:
        """Whether the effect of a shock dies out."""
        return bool(np.max(np.abs(np.linalg.eigvals(self.A))) < 1.0)

    @property
    def residual_cov(self) -> np.ndarray:
        """Unbiased covariance of the errors, equal to the covariance of the resampled shocks."""
        return self.residuals.T @ self.residuals / len(self.residuals)

    def last_deviation(self, frame: pd.DataFrame) -> np.ndarray:
        """Distance of the last complete year from the mean."""
        return frame[self.names].dropna().iloc[-1].to_numpy() - self.mean


def fit_var1(frame: pd.DataFrame, columns=("real_growth", "inflation", "long_rate")) -> VAR1:
    """Estimate the VAR(1) equation by equation on the complete years of `frame`."""
    data = frame[list(columns)].dropna()
    x = data.to_numpy(dtype=float)
    Y, X = x[1:], np.column_stack([np.ones(len(x) - 1), x[:-1]])
    n, k = X.shape
    if n <= k:
        raise ValueError(
            f"a VAR(1) in {len(columns)} variables needs more than {k + 1} complete years, got "
            f"{n + 1}"
        )
    coefficients = np.linalg.lstsq(X, Y, rcond=None)[0]
    constant, A = coefficients[0], coefficients[1:].T
    residuals = (Y - X @ coefficients) * np.sqrt(n / (n - k))
    mean = np.linalg.solve(np.eye(len(A)) - A, constant)
    return VAR1(list(columns), mean, A, residuals, f"{data.index.min()}-{data.index.max()}")
