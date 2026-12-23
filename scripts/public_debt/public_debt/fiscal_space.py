"""Panel fiscal reaction functions, fiscal fatigue, debt limits and sovereign spreads.

* **Fiscal reaction with fatigue** (Ghosh, Kim, Mendoza, Ostry and Qureshi, 2013): in a panel of
  advanced EU economies the primary balance responds to lagged debt through a cubic, pb_it = mu_i +
  b1 d_{i,t-1} + b2 d^2 + b3 d^3 + c gap_it + e_it, so the response can weaken ("fatigue") at high
  debt. Estimated by the within (fixed-effects) estimator, optionally with year effects, with
  Driscoll-Kraay standard errors (robust to heteroskedasticity, serial correlation and cross-country
  correlation) or standard errors clustered by country.
* **Debt limit**: with an effective interest-growth differential, debt is stable where the primary
  balance equals ((r - g) / (1 + g)) d. The debt limit is the largest debt ratio at which the
  country's reaction function still reaches that line: above it, debt keeps rising. Fiscal space is
  the limit minus current debt. The interest rate can depend on debt through a spread elasticity,
  r(d) = r0 + kappa (d - d0). With a cubic reaction function the limit is the largest root of a
  cubic, computed exactly for every draw of the coefficients.
* **Sovereign spreads**: 10-year yield spreads against Germany in the euro area regressed on lagged
  debt, the lagged primary balance and growth, with the debt effect allowed to change after 2008
  (markets priced fiscal fundamentals much more after the global financial crisis; Bernoth, von
  Hagen and Schuknecht, 2012; De Grauwe and Ji, 2013). The fitted value is the "fundamental" spread,
  the residual the part not explained by fundamentals (redenomination and contagion risk, market
  sentiment).

Units: ratios as fractions of GDP (0.05 = 5%), rates as decimals, spreads in percentage points.
Data: Eurostat gov_10dd_edpt1 (debt, net lending, interest), nama_10_gdp (real growth, nominal GDP),
irt_lt_mcby_a (10-year yields, Maastricht criterion).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq

from .fiscal import hp_filter, newey_west

ADVANCED_EU = ("AT", "BE", "DE", "DK", "EL", "ES", "FI", "FR", "IE", "IT", "NL", "PT", "SE")
EURO_AREA_SPREAD = (
    "AT",
    "BE",
    "ES",
    "FI",
    "FR",
    "IE",
    "IT",
    "NL",
    "PT",
)  # Greece in a robustness check
MAX_DEBT = 3.0  # debt limits are searched between 0 and 300% of GDP
POWERS = ("debt_lag", "debt_lag^2", "debt_lag^3")  # regressors of the reaction function


# --------------------------------------------------------------------------- data


def prepare(panel: pd.DataFrame) -> pd.DataFrame:
    """Add output gap, lags, nominal growth and spread over Germany to `data.panel_dataset`.

    The output gap is that of the Hodrick-Prescott filter on the logarithm of real GDP, country by
    country, unless the panel already has one.
    """
    parts = []
    for _, g in panel.groupby("geo", sort=False):
        g = g.sort_values("year").assign(
            nominal_growth=lambda x: x["nominal_gdp"].pct_change(),
            debt_lag=lambda x: x["debt"].shift(1),
            pb_lag=lambda x: x["primary_balance"].shift(1),
        )
        if "gap" not in panel:
            known = g["real_growth"].notna()
            level = np.log((1 + g["real_growth"].fillna(0.0)).cumprod())[known]
            g["gap"] = level - hp_filter(level, 100.0) if len(level) > 5 else np.nan
        parts.append(g)
    out = pd.concat(parts, ignore_index=True)
    bund = out[out["geo"] == "DE"].set_index("year")["yield"]
    out["spread"] = out["yield"] - out["year"].map(bund)
    out.attrs["source"] = panel.attrs.get("source")
    return out


# --------------------------------------------------------------------------- regressions on a panel


def _covariance(kind: str, Z: np.ndarray, u: np.ndarray, entities, times, lags: int) -> np.ndarray:
    """Covariance of the coefficients of `within_regression`, from regressors Z and residuals u."""
    (n, k), groups = Z.shape, len(np.unique(entities))
    bread, scores = np.linalg.pinv(Z.T @ Z), pd.DataFrame(Z * u[:, None])
    if kind == "classical":
        return bread * (u @ u) / (n - k - groups)
    if kind == "cluster":
        by_entity = scores.groupby(entities).sum().to_numpy()
        small_sample = groups / (groups - 1) * (n - 1) / (n - k)
        return small_sample * bread @ (by_entity.T @ by_entity) @ bread
    if kind == "driscoll_kraay":
        by_year = scores.groupby(times).sum()
        years = range(int(by_year.index.min()), int(by_year.index.max()) + 1)
        by_year = by_year.reindex(years, fill_value=0.0).to_numpy()
        return bread @ newey_west(by_year, lags) @ bread
    raise ValueError("se must be 'driscoll_kraay', 'cluster' or 'classical'")


def within_regression(
    frame: pd.DataFrame,
    y: str,
    X: list,
    entity="geo",
    time="year",
    time_effects=False,
    se="driscoll_kraay",
    lags=2,
) -> dict:
    """Fixed-effects (within) OLS of y on X, optionally with time effects.

    The time effects are year dummies in the within regression, which is exact in unbalanced panels.
    Standard errors: "driscoll_kraay" (Newey-West over time of the cross-sectional sums of scores,
    `lags` lags), "cluster" (by entity, with the small-sample correction G/(G-1) (N-1)/(N-K)) or
    "classical".
    """
    names = list(X)
    df = frame[[y, *names, entity, time]].dropna().copy()
    if time_effects:
        df = df.join(pd.get_dummies(df[time], prefix="year", drop_first=True, dtype=float))
    regressors = [c for c in df if c not in (y, entity, time)]
    variables = df[[y, *regressors]]
    demeaned = variables - variables.groupby(df[entity]).transform("mean")
    Y, Z = demeaned[y].to_numpy(), demeaned[regressors].to_numpy()
    beta = np.linalg.lstsq(Z, Y, rcond=None)[0]
    u = Y - Z @ beta
    cov = _covariance(se, Z, u, df[entity].to_numpy(), df[time].to_numpy(), lags)
    b, error = (pd.Series(v, index=regressors) for v in (beta, np.sqrt(np.diag(cov))))
    time_coef = b.iloc[len(names) :]
    return {
        "coef": b[names],
        "se": error[names],
        "t": b[names] / error[names],
        "cov": pd.DataFrame(cov, index=regressors, columns=regressors).loc[names, names],
        "fixed_effects": (df[y] - df[regressors].to_numpy() @ beta).groupby(df[entity]).mean(),
        "time_coef": time_coef,
        # Average over the years, where the omitted first year counts as zero: with the effect of an
        # entity it is the intercept of an average year.
        "mean_time_effect": float(time_coef.sum() / df[time].nunique()),
        "time_effects": time_effects,
        "r2_within": float(1 - u @ u / (Y @ Y)),
        "n": len(df),
        "groups": df[entity].nunique(),
        "years": (int(df[time].min()), int(df[time].max())),
        "resid": pd.Series(u, index=df.index),
        "data": df,
    }


def fiscal_reaction_panel(
    panel: pd.DataFrame,
    degree=3,
    time_effects=False,
    exclude_years=(),
    geos=None,
    se="driscoll_kraay",
    lags=2,
) -> dict:
    """Fixed-effects fiscal reaction function, polynomial in lagged debt.

    The other regressor is the output gap. `degree` is 1 or 3.
    """
    df = panel if geos is None else panel[panel["geo"].isin(geos)]
    df = df[~df["year"].isin(list(exclude_years))].copy()
    names = list(POWERS[:degree])
    for p, name in enumerate(names, start=1):
        df[name] = df["debt_lag"] ** p
    X = [*names, "gap"]
    res = within_regression(df, "primary_balance", X, time_effects=time_effects, se=se, lags=lags)
    res["degree"] = degree
    return res


def coefficient_table(fits: dict) -> pd.DataFrame:
    """Coefficients with their standard errors, one row for each `fiscal_reaction_panel`.

    For a cubic it adds the range of debt over which the response of the primary balance is rising.
    """
    rows = {}
    for name, fit in fits.items():
        b = fit["coef"]
        rows[name] = {k: f"{b[k]:.3f} ({fit['se'][k]:.3f})" for k in b.index}
        if fit["degree"] == 3:
            b1, b2, b3 = b[list(POWERS)]
            low, high = np.sort(np.roots([3 * b3, 2 * b2, b1]).real)
            rows[name]["response rises between (% of GDP)"] = f"{100 * low:.0f}-{100 * high:.0f}"
        rows[name] |= {"within R2": f"{fit['r2_within']:.2f}", "observations": fit["n"]}
    return pd.DataFrame(rows).fillna("").T


# --------------------------------------------------------------------------- debt limit


def reaction(res: dict, geo: str, debt, gap=0.0) -> np.ndarray:
    """Primary balance that a fitted reaction function implies for a country at given debt."""
    d = np.asarray(debt, dtype=float)
    pb = res["fixed_effects"][geo] + res["mean_time_effect"] + res["coef"]["gap"] * gap
    for p, name in enumerate(POWERS[: res["degree"]], start=1):
        pb = pb + res["coef"][name] * d**p
    return pb


def required_balance(debt, r, g, kappa=0.0, d0=0.0):
    """Primary balance that keeps the debt ratio constant.

    It is ((r(d) - g) / (1 + g)) d, with r(d) = r + kappa (d - d0).
    """
    d = np.asarray(debt, dtype=float)
    rate = r + kappa * (d - d0)
    return (rate - g) / (1 + g) * d


def debt_limit(pb_function, r, g, kappa=0.0, d0=0.0) -> float:
    """Largest debt ratio at which a reaction function still reaches the debt-stabilising balance.

    `pb_function` maps debt to the primary balance and may have any shape: the last point of the
    grid where it reaches the debt-stabilising line brackets the upper crossing, which is then
    solved to machine precision. Returns +inf if the reaction is above the line at the end of the
    grid and NaN if it is below everywhere (no debt level is sustainable).
    """
    grid = np.linspace(0.0, MAX_DEBT, 601)

    def margin(debt):
        return np.asarray(pb_function(debt), dtype=float) - required_balance(debt, r, g, kappa, d0)

    reached = np.flatnonzero(margin(grid) >= 0)
    if reached.size == 0:
        return float("nan")
    last = reached[-1]
    if last == grid.size - 1:
        return float("inf")
    return float(brentq(margin, grid[last], grid[last + 1], xtol=1e-14))


def _largest_crossing(c0, c1, c2, c3, upper=MAX_DEBT) -> np.ndarray:
    """Largest d in [0, upper] with c0 + c1 d + c2 d^2 + c3 d^3 >= 0, for arrays of coefficients.

    It is +inf if the cubic is not negative at `upper` and NaN if it is negative on the whole
    interval. The critical points split the interval into at most three pieces where the cubic is
    monotone. The last breakpoint with a non-negative value opens the piece that holds the crossing,
    found by bisection.
    """
    c0, c1, c2, c3 = np.broadcast_arrays(*(np.asarray(c, dtype=float) for c in (c0, c1, c2, c3)))

    def cubic(d):
        return c0 + d * (c1 + d * (c2 + d * c3))

    with np.errstate(
        divide="ignore", invalid="ignore"
    ):  # roots of c1 + 2 c2 d + 3 c3 d^2, where they exist
        q = -(c2 + np.copysign(np.sqrt(c2**2 - 3.0 * c3 * c1), c2))
        critical = np.nan_to_num(np.stack([q / (3.0 * c3), c1 / q]), nan=0.0)
    zero = np.zeros_like(c0)
    points = np.stack([zero, *np.sort(np.clip(critical, 0.0, upper), axis=0), zero + upper])
    reached = np.stack([cubic(d) for d in points]) >= 0
    last = len(points) - 1 - np.argmax(reached[::-1], axis=0)
    ends = (last, np.minimum(last + 1, len(points) - 1))
    low, high = (np.take_along_axis(points, k[None], axis=0)[0] for k in ends)
    for _ in range(54):  # from a width of at most `upper` to rounding error
        middle = 0.5 * (low + high)
        inside = cubic(middle) >= 0
        low, high = np.where(inside, middle, low), np.where(inside, high, middle)
    return np.where(reached[-1], np.inf, np.where(reached.any(axis=0), low, np.nan))


def debt_limit_draws(
    res: dict, geo: str, r, g, kappa=0.0, d0=0.0, n_draws=5000, seed=1, kappa_se=0.0
) -> np.ndarray:
    """Debt limits under parameter uncertainty, for a reaction function of degree 1 to 3.

    The slope coefficients are drawn from their asymptotic normal distribution and the country
    effect is recomputed from the within-estimator identity mu_i = mean_i(pb) - mean_i(X) b -
    mean_i(year effects), with the year effects held at their estimates. `kappa_se` adds uncertainty
    on the spread elasticity.
    """
    rng = np.random.default_rng(seed)
    names = list(res["coef"].index)
    draws = rng.multivariate_normal(res["coef"].to_numpy(), res["cov"].to_numpy(), n_draws)
    kappas = kappa + kappa_se * rng.standard_normal(n_draws)
    sub = res["data"][res["data"]["geo"] == geo]
    mean_pb = sub["primary_balance"].mean() + res["mean_time_effect"]
    if res["time_effects"]:
        mean_pb -= (
            sub[list(res["time_coef"].index)].to_numpy() @ res["time_coef"].to_numpy()
        ).mean()
    country_effect = mean_pb - draws @ sub[names].mean().to_numpy()
    missing = np.zeros((n_draws, 3 - res["degree"]))
    b1, b2, b3 = np.column_stack([draws[:, : res["degree"]], missing]).T
    # primary balance minus required balance, as a cubic in debt (closed output gap)
    b1, b2 = b1 - (r - kappas * d0 - g) / (1 + g), b2 - kappas / (1 + g)
    return _largest_crossing(country_effect, b1, b2, b3)


def limit_summary(
    res: dict, geo: str, r, g, current, kappa=0.0, kappa_se=0.0, n_draws=5000, seed=1
) -> dict:
    """Debt limit of a country at one interest rate, with its uncertainty.

    Returns the estimate, the 90% interval and the probability of being above the limit. In the
    interval a limit beyond `MAX_DEBT` counts as `MAX_DEBT`, and a draw without any
    sustainable level counts as zero.
    """
    draws = debt_limit_draws(res, geo, r, g, kappa, current, n_draws, seed, kappa_se)
    capped = np.where(np.isinf(draws), MAX_DEBT, np.nan_to_num(draws, nan=0.0))
    low, median, high = np.quantile(capped, [0.05, 0.5, 0.95])
    return {
        "limit": debt_limit(lambda debt: reaction(res, geo, debt), r, g, kappa, current),
        "5%": low,
        "median": median,
        "95%": high,
        "P(limit below current debt)": np.mean(capped < current),
        "P(no sustainable level)": np.mean(np.isnan(draws)),
    }


# --------------------------------------------------------------------------- spreads


def spread_regression(
    panel: pd.DataFrame,
    geos=EURO_AREA_SPREAD,
    first_year=1999,
    break_year=2009,
    time_effects=True,
    se="driscoll_kraay",
    lags=2,
) -> dict:
    """Euro-area spreads over the Bund, percentage points, on fiscal fundamentals.

    The regressors are lagged debt, lagged primary balance and growth, with country effects and
    optionally year effects. The slope of the debt can change from `break_year`.
    """
    df = panel[panel["geo"].isin(geos) & (panel["year"] >= first_year)].copy()
    df["post"] = (df["year"] >= break_year).astype(float)
    df["debt_lag x post"] = df["debt_lag"] * df["post"]
    X = ["debt_lag", "debt_lag x post", "pb_lag", "real_growth"]
    if not time_effects:
        X.append("post")
    return within_regression(df, "spread", X, time_effects=time_effects, se=se, lags=lags)


def fundamental_spread(res: dict, geo: str) -> pd.DataFrame:
    """Actual spread of a country, its part explained by the regression and the residual.

    The explained part includes the country and year effects.
    """
    known = res["data"].assign(residual=res["resid"]).query("geo == @geo").set_index("year")
    return pd.DataFrame({
        "actual": known["spread"],
        "fundamental": known["spread"] - known["residual"],
        "residual": known["residual"],
    })


def wald_test(res: dict, names: list) -> dict:
    """Wald test that the sum of the named coefficients is zero."""
    estimate = res["coef"][names].sum()
    error = np.sqrt(res["cov"].loc[names, names].to_numpy().sum())
    z = estimate / error
    return {"estimate": estimate, "se": error, "z": z, "p_value": 2 * stats.norm.sf(abs(z))}
