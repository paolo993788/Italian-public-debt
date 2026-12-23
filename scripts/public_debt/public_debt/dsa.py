"""Debt sustainability analysis: scenarios, projections, fan charts and fiscal rules.

Scenario paths are annual and expressed in decimals (growth, inflation, market rate) or fractions of
GDP (primary balance, stock-flow adjustment). `Baseline` holds the last observation and the
assumptions, and runs projections and simulations with the C++ engine.

The debt ratio of a simulated path is linear in the primary balance, so one simulation gives the
outcome of every adjustment plan: the probability attached to a plan (`Baseline.adjustment_risk`)
and the smallest plan that reaches a given probability (`Baseline.required_adjustment`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from . import require_cpp
from .var import VAR1, fit_var1

PATHS = ("growth", "inflation", "market_rate", "primary_balance", "sfa")
PERCENTILES = (5, 10, 25, 50, 75, 90, 95)
SEED = 20250101


@dataclass(frozen=True)
class Scenario:
    """Yearly paths of the assumptions of a projection."""

    years: tuple
    growth: tuple
    inflation: tuple
    market_rate: tuple
    primary_balance: tuple
    sfa: tuple

    @classmethod
    def constant(
        cls, first_year, horizon, growth, inflation, market_rate, primary_balance, sfa=0.0
    ) -> Scenario:
        """The same values every year, for `horizon` years."""
        values = (growth, inflation, market_rate, primary_balance, sfa)
        years = tuple(range(first_year, first_year + horizon))
        return cls(years, *((value,) * horizon for value in values))

    def shifted(self, **deltas) -> Scenario:
        """Add constant (or per-year) changes to some paths."""
        changes = {}
        for name, delta in deltas.items():
            base = np.asarray(getattr(self, name), dtype=float)
            changes[name] = tuple(
                base + np.broadcast_to(np.asarray(delta, dtype=float), base.shape)
            )
        return replace(self, **changes)

    def with_adjustment(
        self, annual_step, length, multiplier=0.0, gap_persistence=0.5, epsilon=0.5
    ) -> Scenario:
        """Primary balance improved by `annual_step` each year for `length` years, then kept.

        With a fiscal `multiplier` the consolidation lowers output in the short run. The tightening
        of a year reduces the output gap by `multiplier` times its size, and the gap closes at the
        rate 1 - `gap_persistence`. Growth falls by the change in the gap, and automatic stabilisers
        move the primary balance by `epsilon` times the gap.
        """
        year = np.arange(1, len(self.years) + 1)
        gap = np.zeros(len(year) + 1)  # closed before the first year
        for t in year:
            gap[t] = gap_persistence * gap[t - 1] - multiplier * annual_step * (t <= length)
        steps = annual_step * np.minimum(year, length)
        return self.shifted(growth=np.diff(gap), primary_balance=steps + epsilon * gap[1:])

    def arrays(self) -> list:
        """The paths in the order of the C++ engine."""
        return [np.asarray(getattr(self, name), dtype=float) for name in PATHS]

    def to_frame(self) -> pd.DataFrame:
        """The paths as a table by year."""
        years = pd.Index(self.years, name="year")
        return pd.DataFrame({name: getattr(self, name) for name in PATHS}, index=years)


@dataclass(frozen=True)
class Baseline:
    """Last observation, assumptions and scenario without policy changes.

    In the simulations the shocks to growth, inflation and interest rate start from the deviation
    `u0` from their means. Every year the primary balance responds with `epsilon` to the surprise in
    growth and with `rho` to the change in debt since the start, and receives shocks of size
    `sigma_pb`.
    """

    debt: float  # last observed ratio
    effective_rate: float  # last observed rate on the debt
    scenario: Scenario
    shocks: VAR1  # joint process of growth, inflation and long-term rate
    refinancing_share: float = 0.15
    epsilon: float = 0.5
    rho: float = 0.0
    sigma_pb: float = 0.0
    u0: tuple = (0.0, 0.0, 0.0)

    @classmethod
    def from_data(
        cls, italy: pd.DataFrame, yields: pd.DataFrame, growth=0.008, inflation=0.020, **assumptions
    ) -> Baseline:
        """Ten years from the last one of `data.fiscal_dataset` and `data.bond_yields`.

        - Potential growth of 0.8% a year, in the middle of the 0.5-1% of recent official estimates.
        - GDP deflator at the 2% target of the European Central Bank.
        - Share of the debt refinanced every year, 15%: about 1 over an average residual maturity
          close to 7 years, plus the short-term bills.
        - Automatic stabilisers: the primary balance responds with 0.5 to surprises in growth.
        - Last primary balance and last 10-year yield kept constant.
        """
        rates, last = yields["IT"].dropna() / 100, italy.iloc[-1]
        paths = (growth, inflation, float(rates.iloc[-1]), float(last["primary_balance"]))
        scenario = Scenario.constant(int(italy.index[-1]) + 1, 10, *paths)
        shocks = fit_var1(italy[["real_growth", "inflation"]].assign(long_rate=rates))
        debt, effective_rate = float(last["debt"]), float(last["effective_rate"])
        return cls(debt, effective_rate, scenario, shocks, **assumptions)

    @property
    def last_year(self) -> int:
        """Year of the last observation."""
        return self.scenario.years[0] - 1

    def project(self, scenario: Scenario | None = None, refinancing_share=None) -> pd.DataFrame:
        """Debt, interest and balances year by year, without shocks."""
        scenario = scenario or self.scenario
        share = self.refinancing_share if refinancing_share is None else refinancing_share
        out = require_cpp().project(self.debt, self.effective_rate, share, *scenario.arrays())
        frame = scenario.to_frame()
        for key in ("debt", "effective_rate", "interest", "snowball"):
            frame[key] = out[key]
        frame["overall balance"] = frame["primary_balance"] - frame["interest"]
        return frame

    def simulate(
        self, scenario: Scenario | None = None, n_paths=100_000, seed=SEED, n_threads=0
    ) -> dict:
        """Fan chart of the debt ratio.

        Returns the paths (n_paths x years), their percentiles by year and the probability of a debt
        ratio above the last observed one.
        """
        scenario = scenario or self.scenario
        out = require_cpp().stochastic_dsa(*self._model(scenario), n_paths, seed, n_threads)
        debt, years = out["debt"], pd.Index(scenario.years, name="year")
        percentiles = pd.DataFrame(_row_percentiles(debt, PERCENTILES), index=years)
        return {
            "paths": debt.T,
            "interest": out["interest"].T,
            "percentiles": percentiles.set_axis([f"p{q}" for q in PERCENTILES], axis=1),
            "prob_higher_than_start": pd.Series((debt > self.debt).mean(axis=1), index=years),
        }

    def adjustment_risk(
        self,
        annual_steps,
        lengths,
        n_paths=20_000,
        seed=SEED,
        reference_year=None,
        target_year=None,
    ) -> pd.DataFrame:
        """Probability that debt in `target_year` exceeds debt in `reference_year`, plan by plan.

        In each plan the primary balance improves by one of the `annual_steps` a year for one of the
        `lengths`, in years. The two years are by default the last of the scenario and the last
        observed one.
        """
        years = (reference_year, target_year)
        excess, slopes = self._plan_outcomes(lengths, *years, n_paths, seed)
        risk = [[np.mean(excess > step * slope) for slope in slopes] for step in annual_steps]
        steps = pd.Index(annual_steps, name="annual improvement of the primary balance")
        return pd.DataFrame(risk, steps, pd.Index(lengths, name="years of adjustment"))

    def required_adjustment(
        self, lengths, probability, n_paths=20_000, seed=SEED, reference_year=None, target_year=None
    ) -> pd.Series:
        """Smallest annual improvement of the primary balance that meets a criterion, by length.

        The criterion is that the probability of `adjustment_risk` is at most the given one. A path
        crosses the reference at the step excess / slope, so the answer is a quantile of this ratio
        and needs no search over a grid. It is negative if the scenario meets the criterion with
        room to spare.
        """
        if not 0 < probability < 1:
            raise ValueError("probability must lie between 0 and 1")
        years = (reference_year, target_year)
        excess, slopes = self._plan_outcomes(lengths, *years, n_paths, seed)
        if not (slopes > 0).all():
            raise ValueError("on some paths a larger adjustment does not lower the debt")
        allowed = int(np.floor(probability * n_paths + 1e-9))  # paths that may end above
        rank = n_paths - allowed - 1
        steps = [np.partition(excess / slope, rank)[rank] for slope in slopes]
        index = pd.Index(lengths, name="years of adjustment")
        return pd.Series(steps, index=index, name="required annual improvement")

    def _model(self, scenario: Scenario) -> tuple:
        """Arguments shared by the simulations of the C++ engine."""
        start = (self.debt, self.effective_rate, self.refinancing_share)
        shocks = (self.shocks.A, self.shocks.residuals, np.asarray(self.u0, dtype=float))
        return (*start, *scenario.arrays(), *shocks, self.epsilon, self.rho, self.sigma_pb)

    def _plan_outcomes(self, lengths, reference_year, target_year, n_paths, seed) -> tuple:
        """Excess debt and slope of each path, for the adjustment plans of the given lengths.

        Under an annual step x the ratio of the target year is above the reference, the ratio of
        `reference_year` on the same path or the last observed one, when excess > x slope.
        """
        years = self.scenario.years
        reference = -1 if reference_year is None else years.index(reference_year)
        target = len(years) - 1 if target_year is None else years.index(target_year)
        plan = ([int(n) for n in lengths], reference, target)
        return require_cpp().adjustment_paths(*self._model(self.scenario), *plan, n_paths, seed, 0)


def _row_percentiles(values, q) -> np.ndarray:
    """np.percentile(values, q, axis=1).T from fully sorted rows, faster than its partial sorts."""
    ordered = np.sort(values, axis=1)
    last = values.shape[1] - 1
    position = np.asarray(q, dtype=float) / 100 * last
    low = np.floor(position).astype(int)
    below, above = ordered[:, low], ordered[:, np.minimum(low + 1, last)]
    return below + (position - low) * (above - below)


def eu_rules_check(projection: pd.DataFrame, start_debt, adjustment_end_year) -> pd.Series:
    """Headline checks inspired by the 2024 EU economic governance framework.

    - deficit below the 3% of GDP reference value by the end of the adjustment period;
    - debt sustainability safeguard: for debt above 90% of GDP, an average decline of at least 1
      percentage point per year over the adjustment period;
    - deficit resilience safeguard: deficit at or below 1.5% of GDP (the framework refers to the
      structural balance; with a closed output gap the two coincide);
    - debt on a declining path over the ten years after the adjustment.

    Illustrative only: the official assessment uses the Commission's full methodology.
    """
    after = projection.loc[adjustment_end_year:, "debt"]
    deficit = -projection.loc[adjustment_end_year, "overall balance"]
    length = len(projection.loc[:adjustment_end_year])
    decline = (start_debt - after.iloc[0]) / length  # average, per year
    checks = {
        "deficit <= 3% at end of adjustment": deficit <= 0.03,
        "average debt decline >= 1 pp per year": decline >= 0.01 if start_debt > 0.9 else True,
        "deficit <= 1.5% (resilience)": deficit <= 0.015,
        "debt declining after adjustment": bool(after.iloc[-1] < after.iloc[0]),
        "average annual debt change during adjustment (pp)": -100 * decline,
    }
    return pd.Series(checks)
