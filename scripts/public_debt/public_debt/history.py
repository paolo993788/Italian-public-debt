"""Long-run accounting of the debt: how it was built since the 1960s, rose and fell since 1861.

For the years since the 1960s three official sources are joined into one annual dataset on a
consistent basis:

* IMF *Public Finances in Modern History* (FPP; Mauro, Romeu, Binder and Zaman, 2015): primary
  balance and interest as published by national sources. For Italy the flows refer to central
  government until 1967 and to general government from 1968 (`coverage_breaks` finds the change
  from the data), and the ratios before 1995 use an older GDP basis.
* AMECO (European Commission): general government gross debt (EDP), real GDP and the GDP deflator
  from 1960, on the current ESA 2010 basis.
* Eurostat (`data.fiscal_dataset`): the EDP notifications from 1995.

`long_run_fiscal` takes the debt ratio, real growth and inflation from AMECO and the primary
balance and interest from the FPP until 1994, and the Eurostat data from 1995. The FPP ratios are
moved to the AMECO GDP basis with the factor k = AMECO debt ratio / FPP debt ratio, which assumes
that the two sources measure the same debt so that k is a ratio of GDP levels (`rescale=False`
keeps the published ratios, as a robustness check). The result has the columns used by
`accounting`, so the debt-dynamics identity, the decomposition by era and the counterfactual
replays apply unchanged, and the identity closes exactly by construction of the stock-flow
adjustment.

`since_unification` goes back to 1861 with the reconstruction of the Osservatorio CPI, joined to
Eurostat in 1995, and `phases` splits any debt series into rises and falls of a minimum size, whose
drivers `phase_contributions` measures with the same identity.

The other functions compare primary balances across countries over a window, flagging changes of
perimeter, and measure the government's financial transactions that move the debt without passing
through the deficit.

Units: as in `accounting`, fractions of GDP and decimal rates, except where a docstring says
percentage points or EUR billion.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import accounting

# Instruments whose liabilities are part of Maastricht debt: their transactions finance the deficit.
DEBT_INSTRUMENTS = ("F2", "F3", "F4")
BELOW_THE_LINE = {
    "F5": "Equity and investment fund shares",
    "F4": "Loans granted",
    "F7": "Financial derivatives",
    "F8": "Other accounts (incl. tax credits)",
}

# --------------------------------------------------------------------------- datasets


def coverage_breaks(
    revenue: pd.Series, primary_expenditure: pd.Series, threshold: float = 8.0
) -> list:
    """Years in which revenue and primary expenditure jump together, a change of perimeter.

    A simultaneous jump of at least `threshold` points of GDP in the same direction signals a change
    in the perimeter of government (for example from central to general government), not a policy
    change. The year returned is the first one on the new perimeter.
    """
    dr, de = revenue.diff(), primary_expenditure.diff()
    both = (dr.abs() >= threshold) & (de.abs() >= threshold) & (np.sign(dr) == np.sign(de))
    return [int(y) for y in both[both].index]


def long_run_fiscal(
    fpp: pd.DataFrame,
    macro: pd.DataFrame,
    recent: pd.DataFrame,
    first: int | None = None,
    rescale: bool = True,
) -> pd.DataFrame:
    """Annual fiscal dataset from the first year of general-government coverage to today.

    `fpp` comes from data.public_finances_in_modern_history (percent), `macro` from
    data.ameco_long_run (debt in percent, real GDP and deflator levels) and `recent` from
    data.fiscal_dataset (fractions). `first` defaults to the last coverage break before the first
    Eurostat year (1968 for Italy); the previous year is kept for its debt ratio only.

    Returns the columns of data.fiscal_dataset plus `basis_factor` (k) and `source`.
    """
    join = int(recent.index.min())
    if first is None:
        breaks = [b for b in coverage_breaks(fpp["rev"], fpp["prim_exp"]) if b < join]
        first = max(breaks) if breaks else int(fpp["pb"].first_valid_index()) + 1
    k = macro["debt"] / fpp["d"] if rescale else pd.Series(1.0, index=fpp.index)
    growth = (
        macro[["real_gdp", "deflator"]].pct_change().set_axis(["real_growth", "inflation"], axis=1)
    )
    old = pd.DataFrame({
        "debt": macro["debt"] / 100,
        "primary_balance": fpp["pb"] * k / 100,
        "interest": fpp["ie"] * k / 100,
        "basis_factor": k,
    }).join(growth)
    old = old.reindex(pd.RangeIndex(first - 1, join))
    old.loc[first - 1, ["primary_balance", "interest", "real_growth", "inflation"]] = np.nan
    new = recent.copy()
    new = new.fillna(
        growth.reindex(new.index)
    )  # Eurostat growth rates can start a year after the debt
    new["basis_factor"] = 1.0
    out = pd.concat([old, new], sort=False).sort_index()
    out["nominal_growth"] = accounting.nominal_growth(out["real_growth"], out["inflation"])
    out["balance"] = out["primary_balance"] - out["interest"]
    out["effective_rate"] = out["interest"] * (1 + out["nominal_growth"]) / out["debt"].shift(1)
    out["source"] = np.where(out.index < join, "AMECO and IMF FPP", "Eurostat")
    out.index = out.index.astype(int).rename("year")
    out.attrs["source"] = (
        f"AMECO (debt, growth, inflation) and IMF FPP (primary balance, interest) to {join - 1}; "
        f"Eurostat from {join}"
    )
    return out


def since_unification(workbook: pd.DataFrame, recent: pd.DataFrame) -> pd.DataFrame:
    """Annual fiscal dataset from 1861: data.historical_series, then data.fiscal_dataset (`recent`).

    The two sources agree on the years they share, up to revisions, and join without rescaling; the
    growth rates of the first Eurostat year, which Eurostat publishes from the second, come from the
    workbook. Besides the columns of data.fiscal_dataset used by `accounting`, the result has
    `foreign_debt` (fraction of GDP) and `gdp_per_head` (EUR at 2020 prices for each resident on 1
    January).
    """
    join = int(recent.index.min())
    columns = ["debt", "primary_balance", "interest", "balance"]
    columns += ["real_growth", "nominal_growth", "inflation", "effective_rate"]
    out = pd.concat([workbook.loc[: join - 1, columns], recent[columns]])
    out = out.fillna(workbook[columns].reindex(out.index))
    real_gdp = workbook["real_gdp"].iloc[0] * (1 + out["real_growth"]).fillna(1.0).cumprod()
    out["foreign_debt"] = workbook["foreign_debt"].reindex(out.index)
    out["gdp_per_head"] = (
        1000 * real_gdp / workbook["population"].reindex(out.index)
    )  # EUR million / thousands
    out.index = out.index.astype(int).rename("year")
    out.attrs["source"] = (
        f"{workbook.attrs.get('source', 'historical series')} to {join - 1}; Eurostat from {join}"
    )
    return out


# --------------------------------------------------------------------------- averages and runs


def eras(last: int) -> dict:
    """Fiscal eras used in notebook 6, the last one ending in `last`."""
    return {
        "1968-1980": (1968, 1980),
        "1981-1991": (1981, 1991),
        "1992-1994": (1992, 1994),
        "1995-2007": (1995, 2007),
        "2008-2019": (2008, 2019),
        f"2020-{last}": (2020, last),
    }


def averages(table: pd.DataFrame, periods: dict) -> pd.DataFrame:
    """Mean of each column of a yearly table in each period, e.g. {"1968-1980": (1968, 1980)}."""
    return pd.DataFrame({name: table.loc[a:b].mean() for name, (a, b) in periods.items()}).T


def average_growth(rates: pd.DataFrame, periods: dict) -> pd.DataFrame:
    """Compound annual growth in each period of the yearly rates in the columns."""
    total = {
        name: (1 + rates.loc[a:b]).prod() ** (1 / (b - a + 1)) for name, (a, b) in periods.items()
    }
    return pd.DataFrame(total).T - 1


def runs(condition: pd.Series) -> pd.DataFrame:
    """Stretches of consecutive years in which a condition holds, longest first.

    Columns: `from` and `to`, the first and the last year, and `years`, the length.
    """
    years = condition.index[condition.astype(bool)].to_numpy()
    stretch = np.cumsum(np.diff(years, prepend=years[:1]) != 1)
    table = pd.DataFrame({"year": years}).groupby(stretch)["year"].agg(["first", "last", "size"])
    table = table.set_axis(["from", "to", "years"], axis=1)
    return table.sort_values("years", ascending=False, kind="stable").reset_index(drop=True)


# --------------------------------------------------------------------------- debt dynamics


def interest_growth_differential(fiscal_data: pd.DataFrame) -> pd.Series:
    """(i - gamma) / (1 + gamma): growth of the debt ratio before the primary balance."""
    gamma = accounting.nominal_growth(fiscal_data["real_growth"], fiscal_data["inflation"])
    return ((fiscal_data["effective_rate"] - gamma) / (1 + gamma)).rename(
        "interest-growth differential"
    )


def real_effective_rate(fiscal_data: pd.DataFrame) -> pd.Series:
    """Effective interest rate deflated by the GDP deflator: (1 + i) / (1 + pi) - 1."""
    return ((1 + fiscal_data["effective_rate"]) / (1 + fiscal_data["inflation"]) - 1).rename(
        "real effective rate"
    )


def era_contributions(fiscal_data: pd.DataFrame, periods: dict) -> pd.DataFrame:
    """Contributions to the change in the debt ratio over each period, points of GDP."""
    return 100 * accounting.by_period(accounting.debt_decomposition(fiscal_data), periods)


# --------------------------------------------------------------------------- rises and falls


def turning_points(series: pd.Series, minimum: float) -> list:
    """Years of the alternating peaks and troughs of a series.

    Each is at least `minimum` away from the one before.

    A year is a peak if the series then falls by at least `minimum` before exceeding it, and the
    opposite for a trough. The list starts from the extreme before the first move of that size and
    ends with the extreme reached since the last reversal, which later data can still change.
    """
    years, direction = [], 0  # of the current move: 1 up, -1 down, 0 not known yet
    high = low = series.index[0]
    for year, value in series.items():
        high = year if value >= series[high] else high
        low = year if value <= series[low] else low
        if direction >= 0 and series[high] - value >= minimum:
            years.append(high)
            direction, low = -1, year
        elif direction <= 0 and value - series[low] >= minimum:
            years.append(low)
            direction, high = 1, year
    if direction:
        years.append(high if direction > 0 else low)
    return [int(y) for y in years]


def phases(debt: pd.Series, minimum: float = 0.15) -> pd.DataFrame:
    """Rises and falls of the debt ratio by at least `minimum`, a fraction of GDP.

    One row for each phase, labelled "1894-1913": the years of its two `turning_points`, the change
    and the change per year.
    """
    points = turning_points(debt.dropna(), minimum)
    table = pd.DataFrame(
        {"from": points[:-1], "to": points[1:]},
        index=[f"{a}-{b}" for a, b in zip(points, points[1:])],
    )
    table["change"] = debt[table["to"]].to_numpy() - debt[table["from"]].to_numpy()
    table["change per year"] = table["change"] / (table["to"] - table["from"])
    return table


def phase_contributions(fiscal_data: pd.DataFrame, table: pd.DataFrame) -> pd.DataFrame:
    """Contributions to the change in the debt ratio in each row of `phases`, points of GDP.

    The flows of a phase are those of the years after its first turning point.
    """
    periods = {name: (int(a) + 1, int(b)) for name, a, b in table[["from", "to"]].itertuples()}
    return era_contributions(fiscal_data, periods)


def fall_drivers(contributions: pd.DataFrame) -> pd.Series:
    """What lowered the debt ratio most in each row of `phase_contributions`.

    It is the budget ("primary deficit"), growth and inflation net of interest ("snowball") or the
    operations outside the budget ("stock-flow adjustment").
    """
    return contributions[["primary deficit", "snowball", "stock-flow adjustment"]].idxmin(axis=1)


# --------------------------------------------------------------------------- other countries


def _same_perimeter(countries, breaks: dict, start: int) -> list:
    """Whether each country has no change of perimeter after `start`, from its `coverage_breaks`."""
    return [not any(year > start for year in breaks.get(country, [])) for country in countries]


def cumulative_primary_balance(
    primary_balance: pd.DataFrame, start: int, end: int, breaks: dict
) -> pd.DataFrame:
    """Sum of the annual primary balances (percent of GDP) of each country over `start`..`end`.

    `primary_balance` is a years x countries panel. Columns of the result: the cumulative balance
    (percentage points of GDP), the number of years with data and `coverage change`, true when one
    of the country's `breaks` falls after `start`, so that part or all of the window is measured on
    a different perimeter from today's. Sorted from the largest cumulative deficit.
    """
    window = primary_balance.loc[start:end]
    out = pd.DataFrame({
        "cumulative primary balance": window.sum(min_count=1),
        "years": window.notna().sum(),
    })
    out["coverage change"] = ~np.array(_same_perimeter(out.index, breaks, start))
    return out.sort_values("cumulative primary balance")


def comparable_median(
    panel: pd.DataFrame, breaks: dict, start: int, end: int, exclude=()
) -> pd.Series:
    """Median by year of the countries whose perimeter does not change after `start`.

    `panel` has years as rows and countries as columns, `breaks` gives the `coverage_breaks` of each
    country and `exclude` the countries to leave out. The result keeps the units of the panel;
    `attrs["countries"]` lists the countries used.
    """
    same = panel.columns[_same_perimeter(panel.columns, breaks, start)]
    countries = [c for c in same if c not in exclude]
    out = panel.loc[start:end, countries].median(axis=1).rename("median of comparable countries")
    out.attrs["countries"] = countries
    return out


# --------------------------------------------------------------------------- below the line


def below_the_line(transactions: pd.DataFrame) -> pd.DataFrame:
    """Effect on the debt of the transactions in the `BELOW_THE_LINE` instruments, EUR billion.

    `transactions` comes from data.government_financial_transactions (EUR million). For each
    instrument the effect is the net acquisition of assets minus, for instruments that are not
    part of Maastricht debt, the net incurrence of liabilities. A positive value raises the debt
    beyond the deficit (capital injections, loans granted, payments on derivatives, tax credits
    used against taxes), a negative value lowers it (privatisations, repayments, receipts on
    derivatives, tax credits granted but not yet used). Years x instrument names.
    """
    known = transactions[transactions["item"].isin(list(BELOW_THE_LINE))]
    wide = known.pivot_table(index="year", columns=["item", "side"], values="value", aggfunc="sum")
    out = pd.DataFrame(index=wide.index.astype(int).rename("year"))
    for code, name in BELOW_THE_LINE.items():
        assets = wide.get((code, "ASS"), 0.0)
        liabilities = 0.0 if code in DEBT_INSTRUMENTS else wide.get((code, "LIAB"), 0.0)
        out[name] = (assets - liabilities) / 1000
    return out
