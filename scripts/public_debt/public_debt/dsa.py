"""Debt sustainability analysis: scenarios, projections, fan charts and fiscal rules.

Scenario paths are annual and expressed in decimals (growth, inflation, market rate)
or fractions of GDP (primary balance, stock-flow adjustment). The C++ engine runs the
simulations. The debt ratio of a simulated path is linear in the primary balance, so one
simulation gives the outcome of every adjustment plan: the probability attached to a plan
(`adjustment_grid`) and the smallest plan that reaches a given probability
(`required_adjustment`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from . import require_cpp
from .var import VAR1

PATHS = ("growth", "inflation", "market_rate", "primary_balance", "sfa")
PERCENTILES = (5, 10, 25, 50, 75, 90, 95)


@dataclass(frozen=True)
class Scenario:
    years: tuple
    growth: tuple
    inflation: tuple
    market_rate: tuple
    primary_balance: tuple
    sfa: tuple

    @classmethod
    def constant(cls, first_year, horizon, growth, inflation, market_rate, primary_balance, sfa=0.0):
        n = horizon
        return cls(tuple(range(first_year, first_year + n)), (growth,) * n, (inflation,) * n, (market_rate,) * n,
                   (primary_balance,) * n, (sfa,) * n)

    def shifted(self, **deltas) -> "Scenario":
        """Add constant (or per-year) changes to some paths."""
        changes = {}
        for name, delta in deltas.items():
            base = np.asarray(getattr(self, name), dtype=float)
            changes[name] = tuple(base + np.broadcast_to(np.asarray(delta, dtype=float), base.shape))
        return replace(self, **changes)

    def with_adjustment(self, annual_step, years_of_adjustment) -> "Scenario":
        """Primary balance improved by `annual_step` each year for `years_of_adjustment` years, then kept."""
        steps = annual_step * np.minimum(np.arange(1, len(self.years) + 1), years_of_adjustment)
        return self.shifted(primary_balance=steps)

    def arrays(self) -> list:
        return [np.asarray(getattr(self, k), dtype=float) for k in PATHS]

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame({k: getattr(self, k) for k in PATHS}, index=pd.Index(self.years, name="year"))


def project(d0, i0, refinancing_share, scenario: Scenario) -> pd.DataFrame:
    core = require_cpp()
    out = core.project(d0, i0, refinancing_share, *scenario.arrays())
    frame = scenario.to_frame()
    for key in ("debt", "effective_rate", "interest", "snowball"):
        frame[key] = out[key]
    frame["overall balance"] = frame["primary_balance"] - frame["interest"]
    return frame


def _simulation(d0, i0, refinancing_share, scenario: Scenario, var: VAR1, u0, epsilon, rho, sigma_pb) -> tuple:
    """Arguments shared by the simulations of the C++ engine."""
    u0 = np.zeros(3) if u0 is None else np.asarray(u0, dtype=float)
    return (d0, i0, refinancing_share, *scenario.arrays(), var.A, var.residuals, u0, epsilon, rho, sigma_pb)


def _row_percentiles(values, q) -> np.ndarray:
    """np.percentile(values, q, axis=1).T from fully sorted rows, faster than its partial sorts."""
    ordered = np.sort(values, axis=1)
    last = values.shape[1] - 1
    position = np.asarray(q, dtype=float) / 100 * last
    low = np.floor(position).astype(int)
    below, above = ordered[:, low], ordered[:, np.minimum(low + 1, last)]
    return below + (position - low) * (above - below)


def stochastic(d0, i0, refinancing_share, scenario: Scenario, var: VAR1, u0=None, epsilon=0.5, rho=0.0, sigma_pb=0.0,
               n_paths=100_000, seed=12345, n_threads=0) -> dict:
    """Fan chart of the debt ratio: paths (n_paths x years), percentiles by year and probability of a debt
    ratio above the starting one."""
    out = require_cpp().stochastic_dsa(*_simulation(d0, i0, refinancing_share, scenario, var, u0, epsilon, rho, sigma_pb),
                                       n_paths, seed, n_threads)
    debt, years = out["debt"], pd.Index(scenario.years, name="year")
    return {"paths": debt.T, "interest": out["interest"].T,
            "percentiles": pd.DataFrame(_row_percentiles(debt, PERCENTILES), index=years,
                                        columns=[f"p{q}" for q in PERCENTILES]),
            "prob_higher_than_start": pd.Series((debt > d0).mean(axis=1), index=years)}


def _plan_outcomes(d0, i0, refinancing_share, scenario, var, adjustment_years, reference_year, target_year, u0, epsilon,
                   rho, sigma_pb, n_paths, seed) -> tuple:
    """Excess debt and slope of each path: under an annual step x the ratio of `target_year` is above the
    reference (the ratio of `reference_year` on the same path, or d0 if None) when excess > x slope."""
    years = list(scenario.years)
    reference = -1 if reference_year is None else years.index(reference_year)
    return require_cpp().adjustment_paths(
        *_simulation(d0, i0, refinancing_share, scenario, var, u0, epsilon, rho, sigma_pb),
        [int(y) for y in adjustment_years], reference, years.index(target_year), n_paths, seed, 0)


def adjustment_grid(d0, i0, refinancing_share, scenario: Scenario, var: VAR1, annual_steps, adjustment_years,
                    reference_year, target_year, u0=None, epsilon=0.5, rho=0.0, sigma_pb=0.0, n_paths=20_000,
                    seed=12345) -> pd.DataFrame:
    """Probability that debt in `target_year` exceeds debt in `reference_year` (the starting ratio if None) when
    the primary balance improves by `annual_steps` a year for `adjustment_years` years."""
    excess, slopes = _plan_outcomes(d0, i0, refinancing_share, scenario, var, adjustment_years, reference_year,
                                    target_year, u0, epsilon, rho, sigma_pb, n_paths, seed)
    grid = [[np.count_nonzero(excess > step * slope) / n_paths for slope in slopes] for step in annual_steps]
    return pd.DataFrame(grid, index=pd.Index(annual_steps, name="annual improvement of the primary balance"),
                        columns=pd.Index(adjustment_years, name="years of adjustment"))


def required_adjustment(d0, i0, refinancing_share, scenario: Scenario, var: VAR1, adjustment_years, reference_year,
                        target_year, probability=0.30, u0=None, epsilon=0.5, rho=0.0, sigma_pb=0.0, n_paths=20_000,
                        seed=12345) -> pd.Series:
    """Smallest annual improvement of the primary balance, by length of the plan, with which debt in `target_year`
    exceeds debt in `reference_year` with at most the given probability.

    A path crosses the reference at the step excess / slope, so the answer is a quantile of this ratio and
    needs no search over a grid. It is negative if the scenario meets the criterion with room to spare.
    """
    if not 0 < probability < 1:
        raise ValueError("probability must lie between 0 and 1")
    excess, slopes = _plan_outcomes(d0, i0, refinancing_share, scenario, var, adjustment_years, reference_year,
                                    target_year, u0, epsilon, rho, sigma_pb, n_paths, seed)
    if not (slopes > 0).all():
        raise ValueError("on some paths a larger adjustment does not lower debt relative to the reference year")
    allowed = int(np.floor(probability * n_paths + 1e-9))      # paths that may end above the reference
    rank = n_paths - allowed - 1
    steps = [np.partition(excess / slope, rank)[rank] for slope in slopes]
    return pd.Series(steps, index=pd.Index(adjustment_years, name="years of adjustment"), name="required annual improvement")


def with_fiscal_multiplier(scenario: Scenario, annual_step, years_of_adjustment, multiplier=0.8, gap_persistence=0.5,
                           epsilon=0.5) -> Scenario:
    """Consolidation that lowers output in the short run.

    Each year's tightening d_pb reduces the output gap by `multiplier * d_pb`; the gap
    closes at rate (1 - gap_persistence). Growth falls by the change in the gap and
    automatic stabilisers give back epsilon * gap of the primary balance.
    """
    tightening = annual_step * (np.arange(1, len(scenario.years) + 1) <= years_of_adjustment)
    gap = np.zeros(len(tightening) + 1)                        # gap[0] = 0: closed before the first year
    for t, step in enumerate(tightening, start=1):
        gap[t] = gap_persistence * gap[t - 1] - multiplier * step
    adjusted = scenario.with_adjustment(annual_step, years_of_adjustment)
    return adjusted.shifted(growth=np.diff(gap), primary_balance=epsilon * gap[1:])


def eu_rules_check(projection: pd.DataFrame, start_debt, adjustment_end_year) -> pd.Series:
    """Headline checks inspired by the 2024 EU economic governance framework.

    - deficit below the 3% of GDP reference value by the end of the adjustment period;
    - debt sustainability safeguard: for debt above 90% of GDP, an average decline of at
      least 1 percentage point per year over the adjustment period;
    - deficit resilience safeguard: deficit at or below 1.5% of GDP (the framework refers to
      the structural balance; with a closed output gap the two coincide);
    - debt on a declining path over the ten years after the adjustment.
    Illustrative only: the official assessment uses the Commission's full methodology.
    """
    p = projection
    horizon_years = p.loc[:adjustment_end_year].index
    avg_decline = (start_debt - p.loc[adjustment_end_year, "debt"]) / len(horizon_years)
    after = p.loc[adjustment_end_year:, "debt"]
    return pd.Series({
        "deficit <= 3% at end of adjustment": -p.loc[adjustment_end_year, "overall balance"] <= 0.03,
        "average debt decline >= 1 pp per year": avg_decline >= 0.01 if start_debt > 0.9 else True,
        "deficit <= 1.5% (resilience)": -p.loc[adjustment_end_year, "overall balance"] <= 0.015,
        "debt declining after adjustment": bool(after.iloc[-1] < after.iloc[0]),
        "average annual debt change during adjustment (pp)": -100 * avg_decline,
    })
