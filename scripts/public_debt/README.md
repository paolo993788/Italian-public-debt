# Public debt: accounting, fiscal analysis and C++ debt sustainability

<div align="justify">

Python package with a C++17 engine (pybind11) to analyse Italy's public debt: debt-dynamics decomposition and counterfactuals, a history of the debt since 1861, cyclically adjusted balances and fiscal reaction functions, growth accounting, deterministic projections, a stochastic debt sustainability analysis (Monte Carlo fan charts and the fiscal adjustment that reaches a given risk), and panel estimates of fiscal fatigue, debt limits and sovereign spreads. It downloads official data from Eurostat, the IMF and the European Commission (AMECO), and the historical series of the Osservatorio CPI.

## Map

| Module | Content | Notebook |
| :--- | :--- | :--- |
| [`data`](public_debt/data) | `eurostat`, `imf`, `ameco`, `osservatorio_cpi`: official loaders; `synthetic`: random data with the same functions; `cache`: downloaded files | all |
| [`accounting`](public_debt/accounting.py) | Identity of the debt ratio, contributions, stabilising balance, counterfactual paths | [1](../../notebooks/debt_dynamics/01_debt_history_and_decomposition.ipynb), [6](../../notebooks/debt_dynamics/06_how_the_debt_was_built.ipynb), [7](../../notebooks/debt_dynamics/07_debt_and_growth_since_1861.ipynb) |
| [`history`](public_debt/history.py) | Datasets since the 1960s and since 1861, eras, rises and falls, other countries, below the line | [6](../../notebooks/debt_dynamics/06_how_the_debt_was_built.ipynb), [7](../../notebooks/debt_dynamics/07_debt_and_growth_since_1861.ipynb) |
| [`fiscal`](public_debt/fiscal.py) | Output gap, cyclical adjustment, regressions, fiscal reaction functions | [2](../../notebooks/public_accounts/02_state_budget_analysis.ipynb), [6](../../notebooks/debt_dynamics/06_how_the_debt_was_built.ipynb) |
| [`growth`](public_debt/growth.py) | Growth accounting | [3](../../notebooks/growth_drivers/03_macro_micro_drivers.ipynb) |
| [`var`](public_debt/var.py), [`dsa`](public_debt/dsa.py) | Shocks; scenarios, projections, fan charts, size of an adjustment, EU rules | [2](../../notebooks/public_accounts/02_state_budget_analysis.ipynb), [3](../../notebooks/growth_drivers/03_macro_micro_drivers.ipynb), [4](../../notebooks/sustainability/04_debt_sustainability_and_policy_options.ipynb) |
| [`fiscal_space`](public_debt/fiscal_space.py) | Panel regressions, debt limits, sovereign spreads | [5](../../notebooks/sustainability/05_fiscal_space_and_sovereign_spreads.ipynb) |
| [`charts`](public_debt/charts) | `style`, `elements`, one module with the figures of each notebook, `readme` | all |
| [`notebook`](public_debt/notebook.py) | Style, output folder and source of the data, set at the start of a notebook | all |

## Requirements

- Python 3.10 or later (developed and tested with Python 3.11).
- A C++17 compiler: Visual Studio Build Tools ("Desktop development with C++") on Windows, Xcode Command Line Tools on macOS, GCC 9+ or Clang 10+ on Linux.
- Python dependencies: [`requirements.txt`](requirements.txt).
- Development tools: [`requirements-dev.txt`](requirements-dev.txt) (ruff, nbconvert).
- Exact versions: [`requirements-lock.txt`](requirements-lock.txt) pins the two files above to versions that pass the test suite and execute every notebook (Python 3.11, Linux). CI installs it on Python 3.11 and the unpinned files on 3.10 and 3.12.
- For the standalone C++ tests and benchmarks: CMake 3.16 or later (Ninja optional).

## Usage

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r scripts/public_debt/requirements.txt
python -m pip install -e scripts/public_debt
python -m pytest tests/public_debt
python -m public_debt.data --geo IT   # optional: pre-download the Eurostat datasets
ruff check . && ruff format --check . # lint and layout (ruff.toml)
python -m public_debt.charts.readme   # charts of the README

# Standalone C++ tests (strict warnings; add -DPD_SANITIZE=address,undefined or =thread) and benchmarks
cmake -S scripts/public_debt/cpp -B build/cpp -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build build/cpp && ctest --test-dir build/cpp --output-on-failure
cmake -S scripts/public_debt/cpp -B build/cpp-release -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build/cpp-release && build/cpp-release/core_bench
```

For the exact environment used by CI, install `requirements-lock.txt` instead of `requirements.txt`.

In Visual Studio Code, install the *Python*, *Jupyter* and *C/C++* extensions, select the `.venv` interpreter and use it as the notebook kernel. Set `PUBLIC_DEBT_DATA_MODE=synthetic` to run the notebooks offline on random placeholder data.

## Inputs

| Name | Source | Content |
| :--- | :--- | :--- |
| `gov_10dd_edpt1` | Eurostat | EDP gross debt (GD), net lending/borrowing (B9), interest (D41PAY), % of GDP, general government, from 1995 |
| `nama_10_gdp` | Eurostat | GDP at current prices in national currency (CP_MNAC; for euro members the euro at the irrevocable conversion rate) and real growth (CLV_PCH_PRE). The euro series (CP_MEUR) is not used for growth: before 1999 it converts at market ECU rates, which adds exchange-rate movements to growth (Italy: +15.0% in 1996 instead of +5.8%). `data.real_growth` returns real growth over the whole span of the national accounts, which for the EU27 start four years before the debt data |
| `nasa_10_f_tr` | Eurostat | Financial transactions of general government (S13) by instrument, consolidated, EUR million, from 1995 |
| `gov_10a_main`, `gov_10a_exp` | Eurostat | Revenue and expenditure by ESA 2010 item and by COFOG function, % of GDP |
| `irt_lt_mcby_a` | Eurostat | 10-year government bond yields (convergence criterion) |
| Panel of 13 countries | Eurostat `gov_10dd_edpt1`, `nama_10_gdp`, `irt_lt_mcby_a` | AT, BE, DE, DK, EL, ES, FI, FR, IE, IT, NL, PT, SE (Greece is `EL` in Eurostat codes), 1995-2025 |
| `nama_10_pe`, `nama_10_a10_e`, `demo_pjanind`, `lfsi_emp_a`, `rd_e_gerdtot` | Eurostat | Population, employment, hours worked, working-age share (100 minus the shares aged 0-14 and 65+), employment rates, old-age dependency, R&D |
| `GGXWDG_NGDP` | IMF DataMapper (World Economic Outlook) | Gross debt, % of GDP (for Italy from 1988, with projections) |
| `d`, `pb`, `ie`, `rev`, `prim_exp`, `rgc`, `rltir` | IMF DataMapper, *Public Finances in Modern History* (Mauro, Romeu, Binder and Zaman, 2015) | Debt, primary balance, interest, revenue and primary expenditure (% of GDP), real growth and real long-term interest rate; Italy from 1861 and 16 peers. National sources whose coverage changes over time (Italy: central government until 1967, general government from 1968); ratios on the GDP estimates of the time |
| `1.0.319.0.UDGG`, `1.1.0.0.OVGD`, `3.1.0.0.PVGD` | European Commission, AMECO (bulk file `ameco0.zip`) | General government gross debt (% of GDP, ESA 2010), real GDP and GDP deflator from 1960; the last years of each release are forecasts |
| `serie_storiche.xlsx` | Osservatorio CPI (Università Cattolica), [historical series](https://osservatoriocpi.unicatt.it/risorse/serie-storiche.html), workbook of March 2026 | Italy since 1861: GDP at current and 2020 prices (Bank of Italy until 1959, AMECO 1960-1994, Istat from 1995), gross debt, in total and in foreign currency (Bank of Italy), primary balance and interest (IMF until 1979, Bank of Italy 1980-1994, Istat from 1995), residents. The loader finds the current workbook on the page and reads it with the standard library |

Downloads are cached in `data/raw/` (ignored by Git); `PUBLIC_DEBT_DATA_DIR` changes the base folder. Eurostat, IMF and AMECO data may be reused with acknowledgement of the source; the workbook of the Osservatorio CPI is downloaded from its page and is not redistributed here. Codes are selected after download; if Eurostat renames a code, the error message lists the available ones.

## Outputs

Figures and tables in `outputs/debt_history/`, `outputs/public_accounts/`, `outputs/growth_drivers/`, `outputs/sustainability/`, `outputs/fiscal_space/`, `outputs/debt_roots/` and `outputs/debt_since_1861/`.

The README charts are drawn by `python -m public_debt.charts.readme` (official data; `--synthetic` for an offline check) and saved in a light and a dark variant in `docs/figures/`, the only generated files committed to the repository. The [figure guide](../../docs/figure-style.md) describes the style of all charts.

## Method

**Units.** Ratios are fractions of GDP and rates decimals in the code; charts and tables show percentages.

**Debt decomposition** (`accounting`): $d_t - d_{t-1} = -pb_t + d_{t-1}(i_t-\gamma_t)/(1+\gamma_t) + sfa_t$, with the snowball split into interest $d_{t-1}i_t/(1+\gamma_t)$, real growth $-d_{t-1}g_t/(1+\gamma_t)$ and inflation $-d_{t-1}\pi_t(1+g_t)/(1+\gamma_t)$ effects (European Commission convention). The effective rate is interest paid over the previous year's debt, $i_t = \text{int} _ t(1+\gamma_t)/d_{t-1}$; the stock-flow adjustment is the residual. Counterfactuals replay the identity with modified components and observed stock-flow adjustments.

**Long-run history** (`history`): `long_run_fiscal` joins three sources into one dataset for the identity above. Until 1994 it takes the debt ratio, real growth and the GDP deflator from AMECO and the primary balance and interest from the IMF FPP; from 1995 it takes Eurostat. The FPP flows are moved to the AMECO GDP basis with $k_t = d^{\text{AMECO}} _ t / d^{\text{FPP}} _ t$, which assumes that both sources measure the same debt and differ only in GDP ($k$ is 0.94-0.99 for Italy in 1968-1994). The series start in the year of the last change of perimeter (1968 for Italy), found by `coverage_breaks` as a simultaneous jump of at least 8 points of GDP in revenue and primary expenditure. Before 1995 the stock-flow adjustment is a residual. The module also sums the contributions by era, ranks cumulative primary balances across countries with a flag for perimeter changes, estimates the fiscal reaction by regime and measures the effect on the debt of financial transactions below the line (net acquisition of assets, minus net incurrence of liabilities for instruments that are not debt).

**History since Unification** (`history`): `since_unification` takes the workbook of the Osservatorio CPI until 1994 and Eurostat from 1995, without rescaling, because the two sources agree on the years that they share (at most 0.4 points of GDP on the debt). `turning_points` finds the alternating peaks and troughs of a series that are at least a given distance apart (15 points of GDP in notebook 7), in one pass, and `phases` lists the rises and falls between them. `phase_contributions` applies the identity above to each phase, and `fall_drivers` names what lowered the ratio most: the primary balance, growth and inflation net of interest, or the stock-flow adjustment. Until 1967 the balances cover central government and the debt general government, so the stock-flow adjustment includes the balance of the other levels of government.

**Fiscal analysis** (`fiscal`): Hodrick-Prescott output gap ($\lambda = 100$; the trend solves a linear system with five diagonals, in linear time), cyclically adjusted balance with semi-elasticity 0.55, fiscal stance as the change in the cyclically adjusted primary balance, Bohn (1998) fiscal reaction function with Newey-West standard errors, optional indicator variables for exceptional years and sample restrictions.

**Growth accounting** (`growth`): exact log decomposition of GDP per capita growth into productivity per hour, hours per worker, employment rate and working-age share.

**Debt engine** (`cpp/debt_dynamics.hpp`, `dsa`): the effective rate reprices gradually, $i_t = (1-s) i_{t-1} + s r_t$, with $s$ the share of debt refinanced each year. The stochastic analysis adds to the scenario the deviations $u_t = A u_{t-1} + e_t$ of real growth, inflation and the 10-year rate, with $e_t$ resampled from historical residual vectors, which keeps their correlation and their fat tails; the primary balance responds to growth surprises ($\varepsilon$) and optionally to debt ($\rho$). Fiscal multipliers can be added to consolidation scenarios.

**Shocks** (`var`): $A$ and the residuals come from a VAR(1) with a constant, estimated by least squares. The constant makes the residuals average zero, as resampling requires (Freedman, 1981): otherwise the average shock moves every path away from its scenario, year after year. The residuals are then multiplied by $\sqrt{n/(n-k)}$, with $n$ years and $k$ coefficients in each equation, because least squares makes them smaller than the errors that they estimate: the resampled shocks have the unbiased variance of the errors (Davidson and MacKinnon, 2002, rescale in this way).

**Adjustment plans** (`Baseline.adjustment_risk`, `Baseline.required_adjustment`): on a simulated path the debt ratio is a linear recursion, $d_t = m_t d_{t-1} + c_t$ with $m_t = (1+i_t)/((1+g_t)(1+\pi_t)) - \rho$, where $m_t$ and $c_t$ depend on the shocks but not on the debt. A plan that improves the primary balance by $x$ a year for $n$ years lowers $c_t$ by $x \min(t, n)$, so $d_t$ falls by $x S_t$ with $S_t = m_t S_{t-1} + \min(t, n)$ and $S_0 = 0$. One simulation therefore gives the outcome of every plan. A path ends above the reference ratio when $x$ is smaller than its excess debt divided by $S_T$, so the smallest step that leaves at most a given share of the paths above the reference is a quantile of this ratio, without a search over a grid.

**Random numbers and threads.** Each path has its own random stream (xoshiro256** seeded through SplitMix64), so results do not depend on the number of threads or of paths. Threads take blocks of 256 paths, which advance together year by year.

**Fiscal space and spreads** (`fiscal_space`): within (fixed-effects) estimator, with year effects added as dummies (exact in unbalanced panels), and Driscoll-Kraay standard errors (Newey-West over time of the cross-sectional sums of scores) or errors clustered by country. The fiscal reaction function is cubic in lagged debt with the output gap (Ghosh, Kim, Mendoza, Ostry and Qureshi, 2013). A country's reaction is its fixed effect plus the average year effect plus the common polynomial. The debt limit is the largest debt ratio at which the reaction still reaches the debt-stabilising balance $((r(d) - g)/(1+g))\thinspace d$, with $r(d) = r_0 + \kappa(d - d_0)$; for the cubic reaction function it is the largest root of a cubic, solved to machine precision for all the draws at once, and for any other function a grid brackets the crossing and Brent's method refines it. Parameter uncertainty comes from draws of the slope coefficients from their asymptotic normal distribution, with the country effect recomputed from the within-estimator identity. Spreads over the Bund are regressed on lagged debt (with a post-2008 interaction), the lagged primary balance and real growth; the residual is the part not explained by fundamentals and the common year effect.

**EU rules** (`dsa.eu_rules_check`): simplified checks inspired by the 2024 framework (3% deficit, average debt decline of 1 point a year above 90% of GDP, 1.5% resilience margin, declining debt after the adjustment).

## Verification

Run `python -m pytest tests/public_debt` from the repository root (about ten seconds). Main checks:

| Check | Tolerance |
| :--- | :--- |
| C++ projection vs the Python identity, including the repricing of the effective rate | relative $10^{-13}$ |
| The debt-stabilising primary balance keeps the ratio constant | relative $10^{-12}$ |
| Stochastic engine without shocks equals the deterministic projection on every path | relative $10^{-13}$ |
| Fiscal reaction reduces the dispersion; results independent of the number of threads | exact |
| Percentiles and probabilities of the fan chart vs NumPy, with 1, 2 and 999 paths | relative $10^{-14}$; exact |
| VAR shocks: zero mean, covariance equal to the unbiased one of three separate regressions, unconditional mean | $10^{-16}$; relative $10^{-10}$ |
| A fan chart drawn with the shocks of an estimated VAR stays centred on the deterministic projection | 4 standard errors |
| Adjustment grid: every cell equal to the share computed from a separate simulation of that plan, with and without a reference year; monotone in the annual step | exact |
| Required step: the target probability is met just above it and missed just below it; smaller for a longer plan; negative when the scenario meets the target with room to spare | $10^{-12}$ and $10^{-9}$ of GDP |
| Fiscal multiplier: path of the output gap, growth and stabilisers in closed form; no effect with a zero multiplier | $10^{-15}$; exact |
| Decomposition closes the identity; stock-flow adjustments of synthetic data recovered exactly | $10^{-12}$ to $10^{-15}$ |
| The path to a target debt falls by the primary balance when interest equals growth, and stops at the target or after the given number of years; averages, compound growth and runs of consecutive years on short known series | relative $10^{-6}$; exact |
| Counterfactual without changes reproduces history; one point more of primary balance lowers next year's debt by one point | $10^{-12}$ |
| HP filter: a line is its own trend, no smoothing as lambda goes to 0, dense solution of the same system; OLS and White/Newey-West standard errors | $10^{-8}$ to $10^{-12}$ |
| Fiscal reaction and VAR(1) recover known parameters from simulated data; an indicator variable absorbs an exceptional shift without biasing the debt response | 0.005-0.1 (sampling error) |
| Growth decomposition is exact, and each component is the growth of its ratio | $10^{-14}$; relative $10^{-5}$ |
| Eurostat JSON-stat and IMF parsers; offline assembly of the fiscal dataset from cached files | exact |
| Nominal growth measured in national currency, not in euro converted at market rates before 1999; real growth in the years without debt data; IMF panels, FPP, AMECO archive and financial transactions read from cached files, with missing codes reported | relative $10^{-6}$; exact |
| Long-run join: starts at the change of perimeter, FPP flows rescaled by $k$, AMECO debt to 1994, Eurostat unchanged from 1995, gaps in Eurostat growth filled from AMECO; rescaling neutral when the sources agree | relative $10^{-12}$; exact |
| Long-run decomposition closes the identity, the replay reproduces the observed path, era sums equal the annual sums; the interest-growth differential and the real effective rate are zero in limiting cases | $10^{-12}$ to $10^{-9}$ |
| Historical workbook: units, growth and effective rate of a workbook written for the test, text in shared strings, missing series and sheets reported; the current link read from the page and the file from the cache | relative $10^{-6}$; exact |
| History since 1861: the workbook unchanged until 1994 and Eurostat from 1995, growth of the first Eurostat year from the workbook, GDP per head built from real growth and residents | exact; relative $10^{-12}$ |
| Turning points alternate, differ by at least the threshold and are the extremes of the values between them, on a known path and on 50 random walks; consecutive phases share a turning point, and the contributions to a phase add up to its change | exact; $10^{-10}$ |
| Counterfactual with $i = \gamma$, no primary balance and no stock-flow adjustment keeps the ratio constant; a partial override equals the full override over the same years, and a missing value in an override propagates | relative $10^{-12}$; exact |
| Coverage breaks found only for same-direction jumps; cumulative primary balances ranked and flagged; below-the-line signs for debt and non-debt instruments | exact; relative $10^{-6}$ |
| Debt-stabilising primary balance equals the snowball and its gap to the actual balance equals the stock-flow adjustment minus the change in the ratio; at the stabilising level the gap is zero and the replay keeps the ratio constant | $10^{-14}$ to $10^{-15}$; relative $10^{-12}$ |
| Carrying a counterfactual forward with the observed changes keeps a constant distance $D$ from the observed ratio and equals the replay whose primary balance is lower by $D(i_t - \gamma_t)/(1 + \gamma_t)$ | relative $10^{-12}$ |
| Peers' median uses the same coverage rule as the ranking of cumulative primary balances | exact |
| Chart layout: the colour key sits between the subtitle and the plot; end labels do not overlap and displaced labels are linked to their lines | exact (rendered positions) |
| Palette: every categorical colour within the lightness band of its mode, with chroma of at least 0.10 and contrast of at least 3:1; neighbours separated by OKLab ΔE of at least 15 (normal vision) and 8 (simulated protanopia and deuteranopia) | exact thresholds |
| README layout: title, subtitle, key, plot and source in reading order on one left edge, the label margin kept free; the six README figures draw on synthetic data without text overflowing the canvas | 3 pixels; exact |
| Shared chart elements: stacked contributions add up to the net change, a fan opens from the last observation, the explained and unexplained parts of a spread add up to it, events are labelled only in years with data; one band for each fall of the debt, in the colour of its driver | exact (drawn coordinates) |
| Synthetic data: the functions, the arguments and the codes of the official loaders; a notebook refuses an unknown data mode and marks its charts when the data are synthetic | exact |
| Documents: justified prose, relative links, tables with an explicit alignment, formulas that GitHub renders unchanged | exact |
| Fiscal reaction by regime recovers known responses (0 and 0.05) from simulated data; several versions of the regression side by side equal the separate ones; Newey-West weights fall with the lag as in a sum written by hand | 0.01 (sampling error); exact; relative $10^{-6}$ |
| The cyclically adjusted balance and the fiscal stance on three known years | relative $10^{-7}$ |
| Within estimator equals the dummy-variable regression, with and without year effects; entity and year effects reproduce the fitted values | relative $10^{-9}$, absolute $10^{-10}$ |
| Driscoll-Kraay (zero lags) and cluster-robust standard errors against direct formulas | relative $10^{-10}$ |
| Debt limit: infinite for a reaction steeper than the stabilising line, undefined below it, equal to the root of the cubic case (brentq), lower with a debt-dependent rate | $10^{-12}$; exact |
| Debt limits of 3,000 random polynomials of degree 0 to 3 vs the eigenvalues of the companion matrix | $10^{-9}$; same class (finite, infinite, undefined) |
| Interval of the debt limit: draws without any sustainable level count as zero and unlimited ones as 300% of GDP; ends of the range where the response to debt rises; standard error of a sum of coefficients | relative $10^{-7}$; 0.01; relative $10^{-6}$ |
| Draws with zero covariance reproduce the point limit, for degrees 1 and 3, with and without year effects and a debt-dependent rate; synthetic panel recovers the gap response and the post-2008 spread slope | $10^{-12}$; 0.1 and $t > 2$ |

## C++ unit tests and sanitizers

**Tests.** The engine is header-only, so [`cpp/CMakeLists.txt`](cpp/CMakeLists.txt) also compiles it without Python. It uses `-Wall -Wextra -Wpedantic -Wshadow -Wold-style-cast -Wnull-dereference -Wdouble-promotion -Werror` (`/W4 /WX` with MSVC) and bounds-checked standard containers outside Release builds. [`cpp/tests/test_core.cpp`](cpp/tests/test_core.cpp) runs 179 checks without any test framework. The Python suite compares the engine with NumPy implementations; these tests add exact identities, reductions of the stochastic engine to deterministic projections, thread invariance and argument validation on the C++ code alone:

| Check | Tolerance |
| :--- | :--- |
| SplitMix64 and xoshiro256** against the published reference outputs; uniform and normal moments | exact; 4 standard errors |
| `parallel_for`: same result for 1, 3 and 8 threads; an exception in a task is rethrown | exact |
| Projection: change in the debt ratio = snowball - primary balance + stock-flow adjustment, interest = $d_{t-1} i_t / (1 + \gamma_t)$, effective-rate recursion; refinancing shares 0 and 1 | $10^{-14}$ to $10^{-15}$; exact |
| Closed forms: $i_t = r + (i_0 - r)(1 - s)^t$; $d_t = d_0 ((1 + i)/(1 + \gamma))^t$ without primary balance; the debt-stabilising primary balance keeps $d_t = d_0$ | $10^{-15}$ to $10^{-12}$ |
| Stochastic DSA with degenerate shocks equals the deterministic projection: no shocks, a constant shock (with the growth semi-elasticity), VAR decay, the -2% floor on the market rate | $10^{-13}$ to $10^{-14}$ |
| Stochastic DSA vs a scalar version of the model written out for one path at a time, on 600 paths with every channel at work: coupled VAR, residual draws, noise, stabilisers, fiscal reaction, floor, a scenario that changes every year | $10^{-13}$ |
| Residual bootstrap: two residual vectors are drawn with frequency 1/2 each; 1 vs 6 threads, and 700 vs 3,000 paths, with primary-balance noise; argument validation | 4 standard errors; bitwise; exact |
| Adjustment plans: path by path, the debt predicted from one simulation vs a separate simulation of 16 plans with the same shocks, relative to the starting ratio and to an earlier year; 1 vs 3 threads | $10^{-13}$; bitwise |
| Effect of a plan without shocks vs the sum $\sum_t \min(t, n) m^{T-t}$; argument validation | $10^{-12}$; exact |

**Mutation check.** Deliberate bugs were injected one at a time, 28 in the engine and 80 in the Python package, and each makes the tests fail:

- **Projection:** nominal growth added instead of compounded, in the snowball or in the debt equation; interest or the snowball not deflated by nominal growth; the market rate lagged one year.
- **Shocks:** random streams that restart in each block; paths lost in the last block; a residual vector never drawn; the VAR matrix transposed; the new growth deviation used in the inflation equation; the last observed deviations ignored; noise with the wrong size or sign, or equal in every year; no floor on the market rate.
- **Fiscal behaviour:** no stabilisers, no reaction to debt, or a reaction to its level instead of its change; interest on the debt at the end of the year; stock-flow adjustments ignored.
- **Plans:** the years of a plan counted from zero, a plan that never stops, an effect without the snowball, a reference year that is ignored, a simulation one year short.
- **History since 1861:** the workbook used one year too long, the first Eurostat year without growth, a peak or a trough that is not restarted, the last phase lost, the flows of the starting year counted, the largest rise taken for the driver of a fall, interest over the debt of the same year, inflation as a difference of rates, a missing series accepted.
- **Python:** a VAR without a constant, residuals that are not rescaled, wrong ranks in the percentiles or in the required step, a multiplier that never fades, wrong weights at the ends of the HP filter, the smallest instead of the largest crossing of the debt limit, the average year effect lost, AMECO codes that match only in part, kernel weights that do not fall, growth measured at market exchange rates, runs of years that do not break, a synthetic chart without its warning.

**Sanitizers.** The same tests pass under two sanitizer builds:

- AddressSanitizer with UndefinedBehaviorSanitizer (`-DPD_SANITIZE=address,undefined`): out-of-bounds access, use after free, signed overflow and similar;
- ThreadSanitizer (`-DPD_SANITIZE=thread`): data races in the parallel Monte Carlo loop.

CI runs both, plus GCC and Clang builds with warnings as errors.

## Performance

[`core_bench`](cpp/bench/bench_core.cpp) times the kernels at the sizes used by the notebooks and prints a checksum of each result. Median times in milliseconds of the `Release` build (GCC 13, December 2026, 4 virtual cores), with one and four threads:

| Kernel | Problem | 1 thread | 4 threads |
| :--- | :--- | ---: | ---: |
| `stochastic_dsa` | 100,000 paths x 10 years | 7.2 | 2.4 |
| `stochastic_dsa` | 100,000 paths x 10 years, noisy primary balance | 26 | 6.9 |
| `adjustment_paths` | 20,000 paths x 10 years, plans of 4 and 7 years | 1.4 | 0.49 |

In December 2026 the engine began to advance blocks of paths together and to derive every adjustment plan from one simulation; the debt limits are solved exactly instead of on a grid of 1,501 points for each draw, the HP filter uses a banded factorisation, and the AMECO parser splits only the lines that it needs. On the same machine, through the Python interface and with four threads (medians of alternating runs):

| Task | Before (ms) | After (ms) | Ratio |
| :--- | ---: | ---: | ---: |
| Fan chart, 100,000 paths x 10 years | 54 | 12 | 4.3 |
| Risk of 9 annual steps x 2 plan lengths, 20,000 paths | 44 | 1.0 | 42 |
| Debt limits, 5,000 draws of the coefficients | 141 | 6.3 | 22 |
| HP filter, 60 years | 0.36 | 0.045 | 8 |
| Three series from the AMECO archive | 325 | 134 | 2.4 |

The annual step that reaches a given risk, which was read off the grid before, takes 0.8 ms. On the same shocks the simulated paths agree with those of the previous engine to $3\times10^{-15}$ in relative terms and the probabilities of the plans are identical. CI runs the benchmark with small inputs (`--quick`) as a smoke test, without checking times.

## Continuous integration

[`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) runs on every pull request and on pushes to `main`. It needs no credentials and downloads no data. Its jobs:

1. **Layout and lint:** `ruff check` and `ruff format` with the settings of [`ruff.toml`](../../ruff.toml).
2. **Python:** the test suite, on Python 3.11 with the locked versions and on 3.10 and 3.12 with the newest allowed versions.
3. **C++:** the standalone tests and the benchmark smoke test with GCC and Clang (warnings as errors), and with GCC under ASan/UBSan and under TSan.
4. **Notebooks:** every Python notebook executed offline on synthetic data. The job checks that the data cache stays empty, i.e. that synthetic mode does not touch the network.

## References

- Astore, M. and Fratianni, M. (2019). 'We can't pay': how Italy dealt with war debts after World War I. *Financial History Review*, 26(2), 197-222.
- Balassone, F., Francese, M. and Pace, A. (2011). Public debt and economic growth in Italy. Banca d'Italia, Quaderni di storia economica 11.
- Balassone, F., Francese, M. and Pace, A. (2013). Public debt and economic growth: Italy's first 150 years. *The Oxford Handbook of the Italian Economy since Unification*.
- Bernoth, K., von Hagen, J. and Schuknecht, L. (2012). Sovereign risk premiums in the European government bond market. *Journal of International Money and Finance*, 31(5), 975-995.
- Blackman, D. and Vigna, S. (2021). Scrambled linear pseudorandom number generators. *ACM TOMS*, 47(4) (public-domain xoshiro256** reference code).
- Blanchard, O. (2019). Public debt and low interest rates. *American Economic Review*, 109(4), 1197-1229.
- Blanchard, O. and Leigh, D. (2013). Growth forecast errors and fiscal multipliers. *American Economic Review*, 103(3), 117-120.
- Bohn, H. (1998). The behavior of U.S. public debt and deficits. *Quarterly Journal of Economics*, 113(3), 949-963.
- Davidson, R. and MacKinnon, J. G. (2002). Fast double bootstrap tests of nonnested linear regression models. *Econometric Reviews*, 21(4), 419-429.
- De Grauwe, P. and Ji, Y. (2013). Self-fulfilling crises in the Eurozone: an empirical test. *Journal of International Money and Finance*, 34, 15-36.
- Driscoll, J. C. and Kraay, A. C. (1998). Consistent covariance matrix estimation with spatially dependent panel data. *Review of Economics and Statistics*, 80(4), 549-560.
- European Commission. *Debt Sustainability Monitor*; Regulation (EU) 2024/1263.
- Francese, M. and Pace, A. (2008). Il debito pubblico italiano dall'Unità a oggi. Banca d'Italia, Questioni di Economia e Finanza 31.
- Freedman, D. A. (1981). Bootstrapping regression models. *Annals of Statistics*, 9(6), 1218-1228.
- Ghosh, A. R., Kim, J. I., Mendoza, E. G., Ostry, J. D. and Qureshi, M. S. (2013). Fiscal fatigue, fiscal space and debt sustainability in advanced economies. *Economic Journal*, 123(566), F4-F30.
- IMF (2021). Review of the Debt Sustainability Framework for Market Access Countries.
- Mauro, P., Romeu, R., Binder, A. and Zaman, A. (2015). A modern history of fiscal prudence and profligacy. *Journal of Monetary Economics*, 76, 55-70.
- Mourre, G., Poissonnier, A. and Lausegger, M. (2019). The semi-elasticities underlying the cyclically-adjusted budget balance. European Commission Discussion Paper 098.

</div>
