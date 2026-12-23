# Italian Public Debt

[![CI](https://github.com/paolo993788/italian-public-debt/actions/workflows/ci.yml/badge.svg)](https://github.com/paolo993788/italian-public-debt/actions/workflows/ci.yml)

<div align="justify">

**How Italy's public debt was built, what keeps it high and what would lower it: debt accounting from Unification (1861) to 2025, comparisons with the EU, panel econometrics and stochastic projections with a C++ engine.**

The repository follows the debt from its causes to the policy options: the contribution of deficits, interest, growth and inflation in each period, the structure of spending and revenue, the weakness of growth, the room left by markets and past behaviour, and the size of the adjustment that would put the ratio on a declining path. Facts computed from official data, estimates and policy judgements are kept apart.

## Highlights

Results on official data: Eurostat from 1995 (general government, ESA 2010, October 2026 notification), the European Commission's AMECO database and the IMF *Public Finances in Modern History* before, and the reconstruction of the Osservatorio CPI from the same kind of sources for the years since 1861. In 2025 Italy's gross debt was **136.7% of GDP**, up from 134.3% in 2024, against **81.5%** in the EU27; the primary surplus was 0.7% of GDP and interest 3.8%.

| Study | Main result |
| :--- | :--- |
| [Debt and growth since 1861](notebooks/debt_dynamics/07_debt_and_growth_since_1861.ipynb) | The debt has been above 100% of GDP in 78 of the 165 years since Unification, and in every year since 1992, the longest stretch on record. The ratio has fallen by at least 15 points eight times: three mainly through primary surpluses (1871-1874, 1894-1913 and 1994-2007), four through growth and inflation net of interest, and one with the end of the debts of the First World War. An average surplus of about 3% of GDP lowered it by 2.7 points a year in 1894-1913 but by 1.3 in 1994-2007, when the debt cost 6.1% a year instead of 3.6%. GDP per head has grown by 0.2% a year since 2008, less than in any other period since 1861. |
| [How the debt was built](notebooks/debt_dynamics/06_how_the_debt_was_built.ipynb) | The debt was built in peacetime, from 32% of GDP in 1967 to 117% in 1994. Italy ran a primary deficit in every year from 1968 to 1991: over those years primary deficits added 77 points of GDP and stock-flow adjustments 45, while inflation removed 144. Its primary balances of 1971-1994 sum to -68 points, the largest deficit among 12 advanced economies with comparable data, and did not respond significantly to debt before 1992. In a mechanical replay the 1994 ratio is 46% without those deficits and 40% with the median primary balance of 11 peers in 1971-1991. |
| [Debt history and decomposition](notebooks/debt_dynamics/01_debt_history_and_decomposition.ipynb) | Since 1996 the primary balance has lowered the debt ratio by 35 points of GDP in total, but interest net of growth and inflation has raised it by 49. In 2008-2013 the ratio rose by 28.5 points: primary surpluses lowered it by 6.8, while interest added 28.1 and the recessions 10.0. In mechanical replays the 2025 ratio is about 110% with the primary surplus of 1997-2000 kept until 2007, about 110% with the growth of the EU27 since 2001 and about 113% with the 2020-2023 primary balance at its 2019 level. |
| [Reading the public accounts](notebooks/public_accounts/02_state_budget_analysis.ipynb) | In 2024 Italy spent more than the EU27 on old-age pensions (13.9% of GDP against 10.6%) and interest (4.0% against 1.9%), and less on education (4.0% against 4.7%), health (6.6% against 7.3%) and families (1.5% against 2.0%). In 1996-2025 the primary balance did not rise with the debt ratio in any specification of the fiscal reaction function. |
| [Macro and micro drivers](notebooks/growth_drivers/03_macro_micro_drivers.ipynb) | Real GDP grew by 0.5% a year in 2001-2025, against 1.4% in the EU27. The employment rate at ages 20-64 is 67.6% against 76.1%, and 58.0% against 71.3% for women; R&D spending is 1.4% of GDP against 2.2%. Closing the employment gap over ten years would bring the debt to about 114% of GDP in 2035 instead of about 136%. |
| [Fiscal space and sovereign spreads](notebooks/sustainability/05_fiscal_space_and_sovereign_spreads.ipynb) | In a panel of 12 advanced EU economies primary balances rise with debt only between about 56% and 127% of GDP, and Italy is past this range. On this average behaviour Italy's debt limit is 141% of GDP at the 2025 bond yield, 4.6 points above its debt, but the estimate is fragile: its 90% interval is 133-199%, and with Greece in the panel the limit is 228%. Since 2009 spreads rise by 2.3 points per 100 points of debt, twice as much as before. |
| [Sustainability and policy options](notebooks/sustainability/04_debt_sustainability_and_policy_options.ipynb) | With no policy change the debt is still about 136% of GDP in 2035, and 49% of 100,000 simulated paths end above the 2025 ratio. Improving the primary balance by 0.5 points of GDP a year for seven years lowers this share to 13%; bringing it to 30% takes 0.22 points a year for seven years or 0.31 for four. |
| [Engines and tests](scripts/public_debt/README.md) | One simulation gives the outcome of every adjustment plan, and the plan that reaches a given risk is an exact quantile of its paths. The 100,000 paths of a fan chart take less than 15 ms from Python on four cores, with results that do not depend on the number of threads. Python tests compare the engine with accounting identities, closed forms and NumPy references; 179 C++ checks run with warnings as errors and under AddressSanitizer, UndefinedBehaviorSanitizer and ThreadSanitizer. CI also executes every Python notebook offline. |

The [chronology of fiscal episodes](docs/fiscal_mismanagement_chronology.md) documents the laws and decisions behind each period and labels the strength of the evidence for each entry. Operations outside the budget balance also moved the debt: derivatives cost 52.7 billion euro net in 2008-2025, and the building tax credits recorded as spending in 2021-2023 reach the debt only as they are used, from 2024 (section 8 of notebook 6).

### Data vintage and corrections

- **October 2026 notification.** Eurostat's excessive deficit procedure (EDP) notification of October 2026 puts the 2025 debt at 136.7% of GDP for Italy and 81.5% for the EU27; the April notification reported 137.1% and 81.7%. Upward revisions of GDP explain the lower ratios, partly offset by revisions of nominal debt. [April notification](https://ec.europa.eu/eurostat/web/products-euro-indicators/w/2-22042026-ap) · [October notification](https://ec.europa.eu/eurostat/web/products-euro-indicators/w/2-21102026-ap) · [Eurostat revision note](https://ec.europa.eu/eurostat/documents/d/government-finance-statistics/edp-notif-2026-oct-main-revisions)
- **Nominal growth before 1999.** Eurostat's GDP in euro (`CP_MEUR`) converts the years before 1999 at market ECU exchange rates, so the lira's recovery in 1996 appeared as growth: Italy's nominal GDP rose by 15.0% in that series against 5.8% in national currency. The loaders now use GDP in national currency (`CP_MNAC`, converted to euro at the irrevocable rate). In 1996-1999 the contribution of inflation to the change in the debt ratio falls from -22.9 to -12.4 points and the stock-flow adjustment from +9.8 to -0.5 points. Debt ratios and primary balances are unaffected.
- **Two debt series before 1995.** Notebook 6 takes the ratio of 1960-1994 from AMECO and notebook 7 from the Bank of Italy series collected by the Osservatorio CPI. GDP is the same, but the debt of the second is 1 to 3.5 points of GDP higher: 120% instead of 117% in 1994. The two agree from 1995.
- **Shocks of the fan charts.** Until December 2026 the resampled shocks did not average zero (-0.20 points a year for the long-term rate) and pushed every simulated path below its own scenario. They now have zero mean and the variance of the estimated model. The share of paths with a higher debt in 2035 rises from 40.7% to 49.0% with no policy change and from 8.0% to 13.1% with the seven-year plan; the scenarios themselves do not change.

## Charts

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/debt_since_1861-dark.png">
  <img alt="Italy's general government gross debt as a percentage of GDP, 1861-2025: 38% in 1861, 125% in 1894, 74% in 1913, 159% in 1920, 26% in 1947, 120% in 1994, 104% in 2007, 155% in 2020 and 136.7% in 2025. Bands mark the eight falls of at least 15 points. Primary surpluses lowered the ratio most in 1871-1874, 1894-1913 and 1994-2007; growth and inflation net of interest in 1920-1926, 1934-1939, 1942-1947 and 2020-2023; operations outside the budget in 1930-1932." src="docs/figures/debt_since_1861-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/debt_ratio-dark.png">
  <img alt="General government gross debt as a percentage of GDP, 1995-2025. Italy falls from 119.1% to 103.5% in 2007, peaks at 154.7% in 2020 and ends 2025 at 136.7%; the EU27 goes from 66.6% in 2000 to 81.5% in 2025. A dashed line shows the IMF projection for Italy, 135.8% in 2030, and a dotted line the 60% reference value." src="docs/figures/debt_ratio-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/debt_decomposition-dark.png">
  <img alt="Contributions of primary deficits, interest, real growth, inflation and stock-flow adjustments to the change in Italy's debt ratio in six periods, in points of GDP. Interest raised the ratio in every period and primary surpluses lowered it until 2019. Net change: -6.0 in 1996-99, -9.6 in 2000-07, +28.5 in 2008-13, +2.2 in 2014-19, +11.9 in 2020-21 and -9.4 in 2022-25." src="docs/figures/debt_decomposition-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/spending_gap-dark.png">
  <img alt="Italy minus EU27 general government spending by function in 2024, in points of GDP: old-age pensions +3.3, interest +2.1, survivors' pensions +1.0, public order and safety +0.1, defence -0.2, economic affairs -0.2, unemployment -0.3, family and children -0.5, education -0.7, health -0.7, sickness and disability -1.1." src="docs/figures/spending_gap-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/spread_fundamentals-dark.png">
  <img alt="Annual average 10-year BTP-Bund spread, 2005-2025, and the part explained by debt, primary balance, growth and common euro-area shocks, in percentage points. The spread peaks at 4.0 in 2012, against 3.1 explained; it exceeds the explained part by 0.6 to 0.9 points in 2012-2013 and 2018-2019 and is about 0.4 points below it in 2024-2025, ending at 1.0." src="docs/figures/spread_fundamentals-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/debt_fan_chart-dark.png">
  <img alt="Two fan charts of simulated debt to 2035. With no policy change the median is 136% of GDP, nine paths in ten lie between 104% and 177%, and 49% of paths end above the 2025 ratio. With the primary balance improving by 0.5 points of GDP a year for seven years the median is 111%, nine paths in ten lie between 81% and 150%, and 13% of paths end above the 2025 ratio." src="docs/figures/debt_fan_chart-light.png">
</picture>

The charts are drawn by `python -m public_debt.charts.readme` with the same data, model and seeds as the notebooks (light and dark variants in `docs/figures/`), from the source files listed in the [input manifest](docs/figures/source-sha256.txt). The fan chart is a model-based simulation, and the IMF series in the second chart is a separate projection.

[Figure generation and provenance](docs/figure-style.md#reproducing-the-figures)

## Catalogue

| Item | Question answered | Data |
| :--- | :--- | :--- |
| [`scripts/public_debt`](scripts/public_debt/README.md) (library) | Reusable debt accounting, long-run history, fiscal and growth analysis, debt limits and spreads, and a C++ engine for projections, fan charts and adjustment plans | Eurostat, IMF, AMECO and Osservatorio CPI loaders |
| [1. Debt history and decomposition](notebooks/debt_dynamics/01_debt_history_and_decomposition.ipynb) | Which factors drove the debt in each period since 1995, and what if different choices had been made? | Eurostat EDP and national accounts, AMECO, IMF WEO |
| [2. Reading the public accounts](notebooks/public_accounts/02_state_budget_analysis.ipynb) | Where does the money go and come from, compared with peers? How much of the deficit is structural? Has policy reacted to debt? | Eurostat government finance statistics (ESA 2010, COFOG) |
| [3. Macro and micro drivers](notebooks/growth_drivers/03_macro_micro_drivers.ipynb) | Why has Italy grown less, and what would closing the employment and productivity gaps be worth for the debt? | Eurostat national accounts, labour market, demography, R&D, bond yields |
| [4. Sustainability and policy options](notebooks/sustainability/04_debt_sustainability_and_policy_options.ipynb) | Where is the debt heading, how large an adjustment is needed, and which policy mix works best? | Eurostat, model-based scenarios |
| [5. Fiscal space and sovereign spreads](notebooks/sustainability/05_fiscal_space_and_sovereign_spreads.ipynb) | Do governments tire of adjusting at high debt, how far is Italy from its debt limit, and how much do markets charge for debt? | Eurostat EDP, national accounts and 10-year yields for 13 EU countries |
| [6. How the debt was built](notebooks/debt_dynamics/06_how_the_debt_was_built.ipynb) | When and why did the debt explode, did policy react to it, how did Italy compare with its peers, and what moved the debt outside the budget balance? | IMF *Public Finances in Modern History* (17 countries), European Commission AMECO, Eurostat EDP, national and financial accounts |
| [7. Debt and growth since 1861](notebooks/debt_dynamics/07_debt_and_growth_since_1861.ipynb) | How often has the debt risen and fallen since Unification, what lowered it each time, how did the economy grow, and how long would it take today? | Historical series of the Osservatorio CPI (Bank of Italy, Istat, IMF and AMECO data) until 1994, Eurostat from 1995 |
| [Chronology of fiscal episodes](docs/fiscal_mismanagement_chronology.md) | Which laws and decisions are associated with the growth of the debt, and how strong is the evidence for each? | Legal texts, literature, press estimates and results of notebooks 1 and 6, each labelled |
| [Guide: how to read Italy's public accounts](docs/reading_public_accounts.md) | How are the State budget and the general government accounts read, from which sources, and what do their terms mean? | |
| [Fiscal econometrics in R](notebooks/r_crosschecks/fiscal_econometrics_r.ipynb) (R) | Do R's econometric packages reproduce the decomposition, output gap and fiscal reaction estimates, and when did fiscal regimes change? | Eurostat `gov_10dd_edpt1`, `nama_10_gdp` |

Each notebook states its data, perimeter and assumptions, fixes its random seeds and ends with conclusions and limitations. Figures and tables are written to `outputs/`.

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
| :--- | :--- | :--- |
| Data | [`data/`](scripts/public_debt/public_debt/data) | One loader for each source (Eurostat, IMF, AMECO, Osservatorio CPI) and synthetic stand-ins with the same functions. |
| Public accounts and growth | [`accounting.py`](scripts/public_debt/public_debt/accounting.py), [`history.py`](scripts/public_debt/public_debt/history.py), [`fiscal.py`](scripts/public_debt/public_debt/fiscal.py), [`growth.py`](scripts/public_debt/public_debt/growth.py) | Debt accounting, the long-run history since 1861, fiscal analysis and growth accounting. |
| Debt sustainability | [`dsa.py`](scripts/public_debt/public_debt/dsa.py), [`var.py`](scripts/public_debt/public_debt/var.py), [`fiscal_space.py`](scripts/public_debt/public_debt/fiscal_space.py) | Stochastic projections, adjustment plans, debt limits and spreads. |
| Numerical core | [C++ source](scripts/public_debt/cpp/) | Numerical kernels and native bindings. |
| Figures | [`charts/`](scripts/public_debt/public_debt/charts) | Style, shared elements, one module with the figures of each notebook, and the figures of this page. |
| Validation suite | [Python tests](tests/public_debt/), [C++ tests](scripts/public_debt/cpp/tests/), [benchmarks](scripts/public_debt/cpp/bench/) | Numerical and implementation checks, timings. |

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

For the exact versions used by CI, install `scripts/public_debt/requirements-lock.txt` instead of `requirements.txt`. The standalone C++ tests and sanitizer builds are described in the [library README](scripts/public_debt/README.md#c-unit-tests-and-sanitizers), with the [timings of the engine](scripts/public_debt/README.md#performance).

Open the notebooks in Visual Studio Code (extensions *Python*, *Jupyter* and *C/C++*) in numerical order and select the `.venv` environment as kernel. Official data are downloaded and cached on first use; `PUBLIC_DEBT_DATA_MODE=synthetic` runs them offline on random placeholder data.

The notebooks include saved outputs from official data, so tables and figures can be read on GitHub. All seven Python notebooks use the data available in December 2026: the October 2026 EDP notification and government finance statistics (updated on 21 October 2026), national accounts updated on 9 December 2026, and employment, population and R&D series updated between 7 and 10 December 2026. Notebook 7 also uses the historical workbook that the Osservatorio CPI updated in March 2026. The debt sustainability notebook records its input vintage separately. The R notebooks in [`notebooks/r_crosschecks/`](notebooks/r_crosschecks/README.md) recompute selected results with independent packages. They need R 4.2 or later. Run `Rscript notebooks/r_crosschecks/install_packages.R` once and select the **R** kernel.

## Repository layout

```text
.
├── notebooks/                   seven studies numbered in reading order, and the checks in R
├── scripts/public_debt/         package, C++ engine (cpp/), dependency files and documentation
│   └── public_debt/
│       ├── data/                one loader for each source, synthetic data
│       ├── accounting.py        identity of the debt, contributions, counterfactual paths
│       ├── history.py           long-run datasets, eras, rises and falls since 1861
│       ├── growth.py            growth accounting
│       ├── fiscal.py            cyclical adjustment, fiscal reaction functions
│       ├── fiscal_space.py      panel estimates, debt limits, sovereign spreads
│       ├── var.py, dsa.py       shocks, projections, fan charts, adjustment plans
│       ├── charts/              style, one module with the figures of each notebook, README figures
│       └── notebook.py          start of a notebook
├── tests/public_debt/           one test file for each module
├── docs/                        guide to the accounts, chronology, figure guide, publishing workflow
├── data/                        download cache (ignored by Git)
└── outputs/                     generated figures and tables (ignored by Git)
```

## Conventions

- **Official data first**: Eurostat, ISTAT, Bank of Italy, MEF, European Commission, IMF; every dataset, perimeter and vintage is stated.
- **Facts, estimates and judgements are kept apart**: numbers computed from data, estimates from the literature (with sources) and policy assessments are labelled as such. The analysis is non-partisan: it evaluates policies by their measurable effects.
- **Notebooks tell, modules compute**: a cell takes one step, the calculations are in the module of the topic and the figures in the module of `charts/` with the name of the notebook.
- **Reproducible and tested**: accounting identities and limiting cases are tested, and simulations use fixed, documented seeds.
- **Documented**: each project states its purpose, inputs, outputs and exact run command, following the [project README template](docs/script-template.md).

## Development workflow

Changes follow the [publishing workflow](docs/publishing.md). Every pull request runs the [CI workflow](.github/workflows/ci.yml): layout and lint of the code (`ruff.toml`), the Python tests on Python 3.10-3.12, the C++ tests with GCC and Clang and under sanitizers, and every Python notebook offline on synthetic data. The [`CLAUDE.md`](CLAUDE.md) file provides project instructions for [Claude Code](https://claude.com/claude-code), so that AI-assisted contributions meet the same standards.

## Disclaimer

Research and educational material. Projections depend on stated assumptions and are not official forecasts.

## License

Released under the [MIT License](LICENSE).

</div>
