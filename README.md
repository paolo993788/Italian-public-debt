# Italian Public Debt

[![CI](https://github.com/paolo993788/italian-public-debt/actions/workflows/ci.yml/badge.svg)](https://github.com/paolo993788/italian-public-debt/actions/workflows/ci.yml)

This project studies the drivers of Italy's public debt, how its spending and revenues compare with those of other EU economies, and how growth, interest rates and fiscal policy affect debt sustainability. The analysis combines debt accounting and panel econometrics with an illustrative stochastic debt model implemented in C++ and analysed in Python.

## Data revisions and research findings

Eurostat's October 2026 excessive deficit procedure (EDP) notification puts 2025 general government gross debt at **136.7% of GDP for Italy** and **81.5% for the EU27**. The April notification reported 137.1% and 81.7% respectively. Upward revisions to GDP explain the lower ratios in both cases, partly offset by revisions to nominal debt. All the findings below use the October vintage. [April notification](https://ec.europa.eu/eurostat/web/products-euro-indicators/w/2-22042026-ap) · [October notification](https://ec.europa.eu/eurostat/web/products-euro-indicators/w/2-21102026-ap) · [Eurostat revision note](https://ec.europa.eu/eurostat/documents/d/government-finance-statistics/edp-notif-2026-oct-main-revisions)

- **Recent observations.** In the October EDP vintage, Italy's debt rose from 134.3% of GDP in 2024 to 136.7% in 2025. In 2025 the primary surplus was 0.7% of GDP and interest expenditure was 3.8% of GDP.
- **The debt was built in peacetime, mostly before the snowball** (AMECO and IMF *Public Finances in Modern History* to 1994, Eurostat from 1995). The ratio rose from 32% of GDP in 1967 to 54% in 1980 and 117% in 1994. Italy ran a primary deficit every year from 1968 to 1991: over those years primary deficits added 77 points of GDP and stock-flow adjustments (a residual before 1995) 45 points, while inflation removed 144. The snowball was close to zero in 1981-1991 and dominated only in 1992-1994. The primary balance stayed below its debt-stabilising level in every year from 1981 to 1994, by 2.8 points of GDP a year on average in 1981-1991 and by 4.8 points in 1992-1994. Summed over 1968-2025, interest added 316 points of GDP to the ratio and inflation removed 233; the contribution of primary deficits peaked at 77 points in 1991, and later surpluses took back more than half of it. Replaying the identity without the primary deficits of 1968-1991 gives a 1994 ratio of 46% instead of 117%, and 66% in 2025 if the ratio then changes by the same amounts as observed.
- **Italy was an outlier, and policy did not react to debt before 1992.** Among 17 advanced economies in the IMF dataset, Italy's primary balances summed to -68 points of GDP in 1971-1994, the largest deficit among those with comparable coverage. In a mechanical replay with the median primary balance of the 11 peers whose coverage did not change after 1971, applied to 1971-1991 with everything else as observed, Italy's ratio would have been 32% of GDP in 1991 and 40% in 1994 instead of 95% and 117%. A Bohn (1998) regression finds no significant response of the primary balance to the debt ratio in 1969-1991; over 1969-2019 the positive response comes from a regime shift in 1992 (+4.3 points of GDP), not from a steady correction.
- **Since the 1990s the snowball, not the primary balance, has driven the debt.** The primary balance exceeded its debt-stabilising level in 19 of the 30 years since 1996. In 2008-2013 the ratio rose by 28.5 points, from 103.5% to 132.0% of GDP: primary surpluses lowered it by 6.8 points, but interest added 28.1 and the recessions 10.0.
- **Missed opportunities** (mechanical counterfactuals, without feedback effects): keeping the 1997-2000 primary surplus (4.8% of GDP) during the low-rate years 2001-2007 would give a 2025 ratio of about 110% instead of 137%; growing like the EU27 since 2001 about 110%; holding the 2020-2023 primary balance at its 2019 level about 113%; an effective interest rate one point lower since 2012 about 120%.
- **Debt also moves below the line** (Eurostat financial accounts, 1995-2025). Derivatives brought net receipts of 11.9 billion euro in 1995-2007 and net payments of 52.7 billion in 2008-2025. Building tax credits granted in 2021-2023 were recorded as spending at once but reach the debt only as they are used: other accounts lowered the debt relative to the deficit by 193.6 billion in 2021-2023 and raised it by 68.9 billion in 2024-2025.
- **Budget structure** (COFOG 2024, % of GDP): old-age pensions 13.9 against 10.6 in the EU, interest 4.0 against 1.9; less than the EU on education (4.0 against 4.7), health (6.6 against 7.3) and family benefits (1.5 against 2.0).
- **Fiscal policy has not reacted systematically to debt**: in a Bohn (1998) regression on 1996-2025 the response of the primary balance to the debt ratio is not positive in any specification (full sample, pandemic and tax-credit dummies, pre-pandemic sample).
- **Growth is the missing ingredient**: real GDP grew by 0.4% a year in 2001-2025 against 1.4% in the EU27. The employment rate (20-64) is 67.6% against 76.1% in the EU, 58.0% against 71.3% for women; R&D spending is 1.4% of GDP against 2.2%. Closing the employment gap over ten years would bring the ratio to about 114% in 2035 instead of about 136%.
- **Little fiscal space, and markets watch debt more than before 2008.** In a panel of 12 advanced EU economies (1996-2025, country and year effects) primary balances respond more strongly to debt between about 56% and 127% of GDP and less beyond: Italy is past that fatigue point. On this average behaviour Italy's debt limit is about 141% of GDP at today's interest-growth differential (0.8 points), only 4.6 points above current debt; there is no limit above current debt if the differential widens to 1.7 points. The estimate is very sensitive to the specification: with Greece's programme years in the panel the limit rises to 228%. Euro-area spreads rise by 2.3 points per 100 points of debt since 2009, twice the earlier slope; the BTP-Bund spread exceeded fundamentals by 0.6-0.9 points in 2012-2013 and 2018-2019 and is about 0.4 points below them in 2024-2025.
- **Illustrative sustainability scenarios.** With the revised inputs, the deterministic ratio reaches 135.8% in 2035 under the no-policy-change baseline. In the 100,000-path simulation, debt in 2035 exceeds the 2025 ratio in 40.7% of baseline paths and 8.0% of paths with a 0.5 percentage point improvement in the primary balance each year for seven years. Before the correction of nominal growth described below, the same inputs gave 52.8% and 10.1%. These estimates depend on the specified assumptions and resampled shocks.

**Correction of nominal growth before 1999.** Eurostat's GDP in euro (`CP_MEUR`) converts the years before 1999 at market ECU exchange rates, so the lira's recovery in 1996 appeared as growth: Italy's nominal GDP rose by 15.0% in that series against 5.8% in national currency. The loaders now use GDP in national currency (`CP_MNAC`, converted to euro at the irrevocable rate). In 1996-1999 the contribution of inflation to the change in the debt ratio falls from -22.9 to -12.4 points and the stock-flow adjustment from +9.8 to -0.5 points; the count of years above the debt-stabilising primary balance falls from 20 to 19, and the simulated distributions above change. Debt ratios and primary balances are unaffected.

Figures before 1995 come from AMECO and the IMF *Public Finances in Modern History* database (notebook 6) and from the Bank of Italy literature cited in notebook 1; the IMF World Economic Outlook series used in notebook 1 starts in 1988. The [chronology of fiscal episodes](docs/fiscal_mismanagement_chronology.md) documents the laws and decisions behind each era and labels the evidence for each entry.

## Charts

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/debt_ratio-dark.png">
  <img alt="General government gross debt as a percentage of GDP. Italy ends 2025 at 136.7% and the EU27 at 81.5% in the October 2026 Eurostat notification. A dashed line shows the IMF projection for Italy, and a dotted line the 60% reference value." src="docs/figures/debt_ratio-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/debt_decomposition-dark.png">
  <img alt="Contributions of the primary balance, interest, real growth, inflation and stock-flow adjustments to changes in Italy's debt ratio, in percentage points of GDP. Diamonds mark the net change in each period. Interest raised the ratio in every period, and primary surpluses offset it until 2019." src="docs/figures/debt_decomposition-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/spending_gap-dark.png">
  <img alt="Italy minus EU27 general government spending by function in 2024, in percentage points of GDP. Italy spends more on old-age pensions and interest and less on health, education and family benefits." src="docs/figures/spending_gap-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/spread_fundamentals-dark.png">
  <img alt="Observed and fitted annual BTP–Bund spreads in percentage points for 2005–2025. The observed spread exceeds the fitted value in 2012 and 2018 and falls below it in 2025." src="docs/figures/spread_fundamentals-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/debt_fan_chart-dark.png">
  <img alt="Two fan charts of simulated debt to 2035. The median is 132% of GDP and 41% of paths exceed the 2025 ratio under no policy change. With an annual 0.5 percentage point improvement in the primary balance for seven years, the median is 107% and 8% of paths exceed the 2025 ratio." src="docs/figures/debt_fan_chart-light.png">
</picture>

The figures use the archived source inputs identified in the figure manifest. The debt history uses the October 2026 EDP vintage, and the fan chart is a model-based simulation. The IMF series shown in the debt history is a separate projection.

[Figure generation and provenance](docs/figure-style.md#reproducing-the-figures)

## Catalogue

| Item | Question | Data |
| --- | --- | --- |
| [`scripts/public_debt`](scripts/public_debt/README.md) (library) | Debt accounting, fiscal analysis, long-run history, growth accounting and a C++ engine for projections, fan charts and adjustment grids | Eurostat, IMF and AMECO loaders |
| [1. Debt history and decomposition](notebooks/debt_dynamics/01_debt_history_and_decomposition.ipynb) | How was the debt built, which factors drove it in each period, and what if different choices had been made? | Eurostat EDP and national accounts, IMF WEO, optional Bank of Italy series since 1861 |
| [2. Reading the public accounts](notebooks/public_accounts/02_state_budget_analysis.ipynb) | Where does the money go and come from, compared with peers? How much of the deficit is structural? Has policy reacted to debt? | Eurostat government finance statistics (ESA 2010, COFOG) |
| [3. Macro and micro drivers](notebooks/growth_drivers/03_macro_micro_drivers.ipynb) | Why has Italy grown less, and what would closing the employment and productivity gaps be worth for the debt? | Eurostat national accounts, labour market, demography, R&D, bond yields |
| [4. Sustainability and policy options](notebooks/sustainability/04_debt_sustainability_and_policy_options.ipynb) | Where is the debt heading, how large an adjustment is needed, and which policy mix works best? | Eurostat, model-based scenarios |
| [5. Fiscal space and sovereign spreads](notebooks/sustainability/05_fiscal_space_and_sovereign_spreads.ipynb) | Do governments tire of adjusting at high debt, how far is Italy from its debt limit, and how much do markets charge for debt? | Eurostat EDP, national accounts and 10-year yields for 13 EU countries |
| [6. How the debt was built](notebooks/debt_dynamics/06_how_the_debt_was_built.ipynb) | When and why did the debt explode? What drove it in each era and in total since 1967, how far was the primary balance from the level that stabilises the debt, did policy react to debt, how did Italy compare with its peers and where would the debt be at their primary balances, and what moved the debt below the line? | IMF *Public Finances in Modern History* (17 countries), European Commission AMECO, Eurostat EDP, national and financial accounts |
| [Chronology of fiscal episodes](docs/fiscal_mismanagement_chronology.md) | Which laws and decisions are associated with the growth of the debt, and how strong is the evidence for each? | Legal texts, literature, press estimates and results of notebooks 1 and 6, each labelled |
| [Guide: how to read Italy's public accounts](docs/reading_public_accounts.md) | State budget versus general government, balances, budget cycle, data sources, analysis workflow, glossary | |
| [Fiscal econometrics in R](notebooks/r_crosschecks/fiscal_econometrics_r.ipynb) (R) | Do R's econometric packages reproduce the decomposition, output gap and fiscal reaction estimates, and when did fiscal regimes change? | Eurostat `gov_10dd_edpt1`, `nama_10_gdp` |

## Architecture

Research notebooks call the Python package. Computationally intensive methods are implemented in C++17 and exposed through pybind11.

```mermaid
flowchart TD
    N[Research notebooks] --> P[Python package]
    P --> C[C++17 numerical core]
    P --> R[Research outputs]
    T[Tests] -.-> P
    T -.-> C
```

| Component | Source | Responsibility |
| --- | --- | --- |
| Data | [`data.py`](scripts/public_debt/public_debt/data.py) | Eurostat, IMF and AMECO data acquisition. |
| Public accounts | [`accounting.py`](scripts/public_debt/public_debt/accounting.py), [`fiscal.py`](scripts/public_debt/public_debt/fiscal.py), [`history.py`](scripts/public_debt/public_debt/history.py) | Debt accounting, fiscal analysis and the long-run history since 1968. |
| Debt sustainability | [`dsa.py`](scripts/public_debt/public_debt/dsa.py), [`fiscal_space.py`](scripts/public_debt/public_debt/fiscal_space.py) | Stochastic projections and fiscal space. |
| Numerical core | [C++ source](scripts/public_debt/cpp/) | Numerical kernels and native bindings. |
| Visualisation | [`figstyle.py`](scripts/public_debt/public_debt/figstyle.py), [`readme_figures.py`](scripts/public_debt/public_debt/readme_figures.py) | Figure styling and reproducible research outputs. |
| Validation suite | [Python tests](tests/public_debt/), [C++ tests](scripts/public_debt/cpp/tests/) | Numerical and implementation checks. |

Implementation and installation details: [package documentation](scripts/public_debt/README.md).

## Getting started

Requirements: Python 3.10 or later and a C++17 compiler. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r scripts/public_debt/requirements.txt
python -m pip install -e scripts/public_debt
python -m pytest tests/public_debt
```

For the exact versions used by CI, install `scripts/public_debt/requirements-lock.txt` instead of `requirements.txt`. The standalone C++ tests and sanitizer builds are described in the [library README](scripts/public_debt/README.md#c-unit-tests-and-sanitizers).

Open the notebooks in Visual Studio Code (extensions *Python*, *Jupyter* and *C/C++*) in numerical order and select the `.venv` environment as kernel. Official data are downloaded and cached on first use; `PUBLIC_DEBT_DATA_MODE=synthetic` runs them offline on random placeholder data.

The notebooks include saved outputs from official data, so tables and figures can be read on GitHub. All six Python notebooks use the data available in December 2026: the October 2026 EDP notification and government finance statistics (updated on 21 October 2026), national accounts updated on 9 December 2026, and employment, population and R&D series updated between 7 and 10 December 2026. The debt sustainability notebook records its input vintage separately. The R notebooks in [`notebooks/r_crosschecks/`](notebooks/r_crosschecks/README.md) recompute selected results with independent packages. They need R 4.2 or later. Run `Rscript notebooks/r_crosschecks/install_packages.R` once and select the **R** kernel.

## Repository layout

```text
.
├── scripts/public_debt/   C++ engine (cpp/), Python package, build and dependency files
├── notebooks/             debt_dynamics/, public_accounts/, growth_drivers/, sustainability/, r_crosschecks/ (R)
├── docs/                  guide to the public accounts, chronology of fiscal episodes, project template, publishing workflow
├── tests/public_debt/     validation suite (pytest)
├── data/                  download cache and optional external series (ignored by Git)
└── outputs/               generated figures and tables (ignored by Git)
```

## Principles

- **Official data first**: Eurostat, ISTAT, Bank of Italy, MEF, European Commission, IMF; every dataset, perimeter and vintage is stated.
- **Facts, estimates and judgements are kept apart**: numbers computed from data, estimates from the literature (with sources) and policy assessments are labelled as such. The analysis is non-partisan: it evaluates policies by their measurable effects.
- **Reproducible and tested**: accounting identities and limiting cases are tested; simulations use fixed seeds.

## Development workflow

Changes follow the [publishing workflow](docs/publishing.md). Every pull request runs the [CI workflow](.github/workflows/ci.yml): lint, the Python tests on Python 3.10-3.12, the C++ tests with GCC and Clang and under sanitizers, and every Python notebook offline on synthetic data. The [`CLAUDE.md`](CLAUDE.md) file provides project instructions for [Claude Code](https://claude.com/claude-code).

## Disclaimer

Research and educational material. Projections depend on stated assumptions and are not official forecasts.

## License

Released under the [MIT License](LICENSE).
