"""Debt accounting: decomposition of debt dynamics and counterfactual paths.

Identity for the debt ratio d (debt / nominal GDP), with the effective interest
rate i, real growth g, inflation pi (GDP deflator), nominal growth
gamma = (1 + g)(1 + pi) - 1, primary balance pb and stock-flow adjustment sfa:

    d_t - d_{t-1} = -pb_t + d_{t-1} (i_t - gamma_t) / (1 + gamma_t) + sfa_t.

The "snowball" term d (i - gamma) / (1 + gamma) is split, following the European
Commission's convention, into

    interest effect      d_{t-1} i_t / (1 + gamma_t)
    real-growth effect  -d_{t-1} g_t / (1 + gamma_t)
    inflation effect    -d_{t-1} pi_t (1 + g_t) / (1 + gamma_t)

and the stock-flow adjustment is the residual that closes the identity
(privatisation receipts, accumulation of financial assets, exchange-rate and
valuation effects, differences between cash and accrual accounting, statistical
reclassifications). All inputs are fractions/decimals.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def nominal_growth(real_growth, inflation):
    """Growth of nominal GDP: (1 + g)(1 + pi) - 1."""
    return (1 + real_growth) * (1 + inflation) - 1


# --------------------------------------------------------------------------- decomposition


def debt_decomposition(fiscal: pd.DataFrame) -> pd.DataFrame:
    """Year-by-year contributions to the change in the debt ratio (fractions of GDP)."""
    f = fiscal.sort_index()
    d_prev = f["debt"].shift(1)
    gamma = nominal_growth(f["real_growth"], f["inflation"])
    out = pd.DataFrame(index=f.index)
    out["change in debt"] = f["debt"] - d_prev
    out["primary deficit"] = -f["primary_balance"]
    out["interest"] = f["interest"]  # equals d_{t-1} i_t / (1 + gamma_t) by construction
    out["real growth"] = -d_prev * f["real_growth"] / (1 + gamma)
    out["inflation"] = -d_prev * f["inflation"] * (1 + f["real_growth"]) / (1 + gamma)
    out["snowball"] = out["interest"] + out["real growth"] + out["inflation"]
    out["stock-flow adjustment"] = out["change in debt"] - out["primary deficit"] - out["snowball"]
    return out.dropna()


def by_period(decomposition: pd.DataFrame, periods: dict) -> pd.DataFrame:
    """Cumulative contributions over named periods, e.g. {"1995-1999": (1995, 1999)}."""
    rows = {name: decomposition.loc[start:end].sum() for name, (start, end) in periods.items()}
    return pd.DataFrame(rows).T


# --------------------------------------------------------------------------- stabilising balance


def stabilising_primary_balance(debt, effective_rate, real_growth, inflation):
    """Primary balance that keeps the debt ratio constant: d (i - gamma) / (1 + gamma)."""
    gamma = nominal_growth(np.asarray(real_growth), np.asarray(inflation))
    return np.asarray(debt) * (np.asarray(effective_rate) - gamma) / (1 + gamma)


def primary_balance_gap(fiscal: pd.DataFrame) -> pd.DataFrame:
    """Primary balance, its debt-stabilising level and the gap between them, fractions of GDP.

    The stabilising balance of year t uses the debt ratio of t-1, pb*_t = d_{t-1} (i_t - gamma_t) /
    (1 + gamma_t), which is the snowball term of `debt_decomposition`. By the identity the gap pb_t
    - pb*_t equals sfa_t - (d_t - d_{t-1}): a positive gap lowers the debt ratio and a negative gap
    raises it, before stock-flow adjustments.
    """
    f = fiscal.sort_index()
    rates = (f["effective_rate"], f["real_growth"], f["inflation"])
    stable = stabilising_primary_balance(f["debt"].shift(1), *rates)
    out = pd.DataFrame(
        {"primary balance": f["primary_balance"], "debt-stabilising primary balance": stable},
        index=f.index,
    )
    out["gap"] = out["primary balance"] - out["debt-stabilising primary balance"]
    return out.dropna()


# --------------------------------------------------------------------------- alternative paths


def replay(d0, effective_rate, real_growth, inflation, primary_balance, sfa):
    """Debt ratio path implied by the identity for given component paths (counterfactuals)."""
    d = [float(d0)]
    for i, g, pi, pb, s in zip(effective_rate, real_growth, inflation, primary_balance, sfa):
        d.append(d[-1] * (1 + i) / ((1 + g) * (1 + pi)) - pb + s)
    return np.array(d[1:])


def counterfactual(fiscal: pd.DataFrame, start: int, **overrides) -> pd.Series:
    """Replay the observed debt path from `start` changing some components.

    `overrides` maps component names (effective_rate, real_growth, inflation, primary_balance,
    stock_flow_adjustment) to scalars or Series; a Series replaces the observed values in the
    years of its index (a missing value there propagates, so data gaps stay visible) and leaves
    the other years unchanged. Components that are not overridden, including the stock-flow
    adjustments, keep their observed values. With no override the observed path is reproduced
    exactly.
    """
    f = fiscal.sort_index()
    dec = debt_decomposition(f)
    window = f.loc[start + 1 :]
    names = (
        "effective_rate",
        "real_growth",
        "inflation",
        "primary_balance",
    )  # in the order of `replay`
    components = {name: window[name] for name in names}
    components["stock_flow_adjustment"] = dec["stock-flow adjustment"].reindex(window.index)
    for name, value in overrides.items():
        if name not in components:
            raise KeyError(f"unknown component {name}")
        if isinstance(value, pd.Series):
            covered = window.index.isin(value.index)
            components[name] = value.reindex(window.index).where(covered, components[name])
        else:
            components[name] = pd.Series(float(value), index=window.index)
    path = replay(f.loc[start, "debt"], *components.values())
    return pd.Series(path, index=window.index, name="counterfactual debt")


def carry_forward(path: pd.Series, observed: pd.Series, last: int) -> pd.Series:
    """Extend a counterfactual debt path beyond `last` with the observed changes in the debt ratio.

    After `last` the path keeps the distance from the observed ratio that it had in `last`: d'_t =
    d_t - (d_last - d'_last). By the identity this is the replay in which the primary balance is
    lower than the observed one by (d_last - d'_last)(i_t - gamma_t)/(1 + gamma_t), the saving on
    interest net of growth on the smaller debt, with everything else as observed: the smaller debt
    is kept, and the saving is not used to reduce it further.
    """
    distance = observed.loc[last] - path.loc[last]
    return pd.concat([path.loc[:last], observed.loc[last + 1 :] - distance])


def path_to(target: float, start: float, differential: float, balance: float, limit=100) -> list:
    """Debt ratio from `start` until it falls to `target`, year by year, with constant conditions.

    `differential` is (i - gamma) / (1 + gamma) and `balance` the primary balance. The path stops
    after `limit` years if it does not reach the target.
    """
    path = [float(start)]
    while path[-1] > target and len(path) <= limit:
        path.append(path[-1] * (1 + differential) - balance)
    return path
