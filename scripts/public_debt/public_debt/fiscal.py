"""Cyclical adjustment, fiscal stance and fiscal reaction functions.

* Output gap from the Hodrick-Prescott trend of log real GDP (lambda = 100 for annual
  data by default; the European Commission uses a production-function approach, so
  the gap here is an approximation).
* Cyclically adjusted balance CAB = b - epsilon * gap, with epsilon the semi-elasticity
  of the budget balance to the output gap (about 0.5-0.55 for Italy in the European
  Commission's estimates, Mourre, Poissonnier and Lausegger, 2019). The cyclically
  adjusted primary balance CAPB adds back interest; its annual change measures the
  discretionary fiscal stance.
* Fiscal reaction function (Bohn, 1998): pb_t = a + rho d_{t-1} + beta gap_t + e_t.
  rho > 0 means that the primary balance improves when debt rises, a sufficient
  condition for sustainability in Bohn's framework. Standard errors are Newey-West.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.linalg import solveh_banded

SEMI_ELASTICITY_ITALY = 0.55

# --------------------------------------------------------------------------- economic cycle


def hp_filter(y, lam=100.0):
    """Hodrick-Prescott trend: argmin sum (y - tau)^2 + lam sum (second difference of tau)^2.

    The first-order condition (I + lam D'D) tau = y, with D the second-difference matrix, is a
    positive definite system with five diagonals, solved in linear time.
    """
    y = np.asarray(y, dtype=float)
    if y.size < 3:
        raise ValueError("the Hodrick-Prescott filter needs at least three observations")
    rows = np.ones(y.size - 2)  # each row of D is (1, -2, 1)
    bands = np.zeros((3, y.size))  # upper diagonals of I + lam D'D
    bands[2] = 1.0 + lam * np.convolve(rows, [1.0, 4.0, 1.0])
    bands[1, 1:] = lam * np.convolve(rows, [-2.0, -2.0])
    bands[0, 2:] = lam * rows
    return solveh_banded(bands, y)


def output_gap(real_gdp: pd.Series, lam=100.0) -> pd.Series:
    """Output gap as a fraction of potential output, from the HP trend of log GDP."""
    log_y = np.log(real_gdp.astype(float))
    return pd.Series(
        log_y.to_numpy() - hp_filter(log_y, lam), index=real_gdp.index, name="output gap"
    )


def cyclically_adjusted(
    fiscal: pd.DataFrame, gap: pd.Series, epsilon=SEMI_ELASTICITY_ITALY
) -> pd.DataFrame:
    """Balances without the effect of the cycle, and the fiscal stance, as fractions of GDP."""
    out = pd.DataFrame(index=fiscal.index)
    out["output gap"] = gap.reindex(fiscal.index)
    out["cyclical component"] = epsilon * out["output gap"]
    out["cyclically adjusted balance"] = fiscal["balance"] - out["cyclical component"]
    out["cyclically adjusted primary balance"] = (
        out["cyclically adjusted balance"] + fiscal["interest"]
    )
    out["fiscal stance (change in CAPB)"] = out["cyclically adjusted primary balance"].diff()
    return out


# --------------------------------------------------------------------------- regressions


def newey_west(scores: np.ndarray, lags: int) -> np.ndarray:
    """Long-run covariance of the rows of `scores`, with Bartlett weights up to `lags`."""
    total = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        total += (1 - lag / (lags + 1)) * (cross + cross.T)
    return total


def ols(y, X, newey_west_lags=None):
    """OLS with classical or Newey-West standard errors. Returns coefficients, s.e., t, p, R^2."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    n, k = X.shape
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ beta
    XtX_inv = np.linalg.inv(X.T @ X)
    if newey_west_lags is None:
        cov = XtX_inv * (e @ e) / (n - k)
    else:
        cov = XtX_inv @ newey_west(X * e[:, None], newey_west_lags) @ XtX_inv * n / (n - k)
    se = np.sqrt(np.diag(cov))
    t = beta / se
    p = 2 * stats.t.sf(np.abs(t), n - k)
    r2 = 1 - (e @ e) / np.sum((y - y.mean()) ** 2)
    return {"coef": beta, "se": se, "t": t, "p": p, "r2": r2, "n": n, "resid": e}


def fiscal_reaction(
    fiscal: pd.DataFrame, gap: pd.Series, lags=2, dummies=None, years=None
) -> pd.DataFrame:
    """Bohn (1998) regression of the primary balance on lagged debt and the output gap.

    `dummies` maps a label to the years in which an indicator variable equals one (for example
    exceptional pandemic years); `years` restricts the sample to an inclusive (first, last) range.
    """
    frame = pd.DataFrame({
        "primary balance": fiscal["primary_balance"],
        "constant": 1.0,
        "lagged debt ratio (rho)": fiscal["debt"].shift(1),
        "output gap": gap.reindex(fiscal.index),
    }).dropna()
    if years is not None:
        frame = frame.loc[years[0] : years[1]]
    for label, dummy_years in (dummies or {}).items():
        frame[label] = frame.index.isin(list(dummy_years)).astype(float)
    X = frame.drop(columns="primary balance")
    res = ols(frame["primary balance"], X, newey_west_lags=lags)
    names = {"coef": "coefficient", "se": "std. error (Newey-West)", "t": "t", "p": "p-value"}
    table = pd.DataFrame({name: res[key] for key, name in names.items()}, index=X.columns)
    table.attrs.update(r2=res["r2"], n=res["n"], years=f"{frame.index.min()}-{frame.index.max()}")
    return table


def compare_reactions(fiscal: pd.DataFrame, gap: pd.Series, specifications: dict) -> pd.DataFrame:
    """Response to debt (rho) and to the output gap in several versions of `fiscal_reaction`.

    `specifications` maps the name of each regression to its arguments.
    """
    rows = {}
    for name, arguments in specifications.items():
        table = fiscal_reaction(fiscal, gap, **arguments)
        rho = table.loc["lagged debt ratio (rho)"]
        rows[name] = {
            "rho": rho["coefficient"],
            "std. error (Newey-West)": rho["std. error (Newey-West)"],
            "p-value": rho["p-value"],
            "output gap coefficient": table.loc["output gap", "coefficient"],
            "R^2": table.attrs["r2"],
            "sample": table.attrs["years"],
        }
    return pd.DataFrame(rows).T


def reaction_by_regime(
    fiscal: pd.DataFrame, gap: pd.Series, regimes: dict, lags=2, dummies=None
) -> pd.DataFrame:
    """`fiscal_reaction` estimated separately on each regime, e.g. {"1962-1991": (1962, 1991)}.

    Returns, by regime, the response of the primary balance to the lagged debt ratio (rho), its
    Newey-West standard error and p-value, and the sample. Dummies (label -> years) are used in
    the regimes that contain some of their years.
    """
    rows = {}
    for name, (start, end) in regimes.items():
        active = {k: v for k, v in (dummies or {}).items() if any(start <= y <= end for y in v)}
        table = fiscal_reaction(fiscal, gap, lags=lags, years=(start, end), dummies=active or None)
        rho = table.loc["lagged debt ratio (rho)"]
        rows[name] = {
            "rho": rho["coefficient"],
            "std. error": rho["std. error (Newey-West)"],
            "p-value": rho["p-value"],
            "observations": table.attrs["n"],
            "sample": table.attrs["years"],
            "dummies": ", ".join(active) or "none",
        }
    return pd.DataFrame(rows).T
