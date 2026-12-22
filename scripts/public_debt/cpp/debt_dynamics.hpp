// Public debt dynamics: deterministic projections and stochastic debt
// sustainability analysis (DSA).
//
// Debt ratio (debt / nominal GDP), all rates in decimals per year:
//     d_t = d_{t-1} (1 + i_t) / ((1 + g_t)(1 + pi_t)) - pb_t + sfa_t
// with i_t the effective (average) interest rate on the debt stock, g_t real
// GDP growth, pi_t GDP deflator inflation, pb_t the primary balance and
// sfa_t stock-flow adjustments, both as shares of GDP.
//
// Effective interest rate: each year a share s of the debt is refinanced at
// the market rate r_t, so i_t = (1 - s) i_{t-1} + s r_t (s is roughly one over
// the average residual maturity of the debt).
//
// Stochastic DSA (in the spirit of the European Commission's and IMF's
// fan charts): the macro variables x_t = (g_t, pi_t, r_t) equal a baseline
// plus deviations u_t that follow a VAR(1), u_t = A u_{t-1} + e_t, with e_t
// resampled from historical residual vectors (preserving their correlation).
// The primary balance reacts to growth surprises (automatic stabilisers,
// semi-elasticity epsilon) and, optionally, to the debt level (fiscal
// reaction rho):
//     pb_t = pb_base_t + epsilon (g_t - g_base_t) + rho (d_{t-1} - d_0) + sigma_pb z_t.
//
// On a simulated path the debt ratio is therefore a linear recursion,
//     d_t = m_t d_{t-1} + c_t,   m_t = (1 + i_t) / ((1 + g_t)(1 + pi_t)) - rho,
// where m_t and c_t depend on the shocks but not on the debt. A plan that
// improves the primary balance by x a year for n years lowers c_t by
// x min(t, n), so d_t falls by x S_t with S_t = m_t S_{t-1} + min(t, n) and
// S_0 = 0: one simulation gives the outcome of every plan (adjustment_paths).
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <vector>

#include "parallel.hpp"
#include "random.hpp"

namespace pd_engine {

struct Baseline {
    std::vector<double> growth, inflation, market_rate, primary_balance, sfa;  // length H
    std::size_t horizon() const { return growth.size(); }
    void validate() const {
        const std::size_t h = growth.size();
        if (h == 0 || inflation.size() != h || market_rate.size() != h || primary_balance.size() != h || sfa.size() != h)
            throw std::invalid_argument("baseline paths must be non-empty and of equal length");
    }
};

struct Projection {
    std::vector<double> debt;           // d_1..d_H
    std::vector<double> effective_rate; // i_1..i_H
    std::vector<double> interest;       // interest spending / GDP
    std::vector<double> snowball;       // d_{t-1} (i_t - gamma_t) / (1 + gamma_t)
};

inline double step_debt(double d_prev, double i, double g, double pi, double pb, double sfa) {
    return d_prev * (1.0 + i) / ((1.0 + g) * (1.0 + pi)) - pb + sfa;
}

inline Projection project(double d0, double i0, double refinancing_share, const Baseline& b) {
    b.validate();
    if (!(refinancing_share >= 0.0 && refinancing_share <= 1.0))
        throw std::invalid_argument("refinancing share must lie in [0, 1]");
    Projection p;
    const std::size_t H = b.horizon();
    p.debt.resize(H);
    p.effective_rate.resize(H);
    p.interest.resize(H);
    p.snowball.resize(H);
    double d = d0, i = i0;
    for (std::size_t t = 0; t < H; ++t) {
        i = (1.0 - refinancing_share) * i + refinancing_share * b.market_rate[t];
        const double gamma = (1.0 + b.growth[t]) * (1.0 + b.inflation[t]) - 1.0;
        p.interest[t] = d * i / (1.0 + gamma);
        p.snowball[t] = d * (i - gamma) / (1.0 + gamma);
        d = step_debt(d, i, b.growth[t], b.inflation[t], b.primary_balance[t], b.sfa[t]);
        p.debt[t] = d;
        p.effective_rate[t] = i;
    }
    return p;
}

struct ShockModel {
    std::vector<double> A;          // 3 x 3 VAR(1) matrix for (g, pi, r) deviations, row-major
    std::vector<double> residuals;  // n x 3 historical residuals, row-major
    std::vector<double> u0;         // initial deviations (3), usually the last observed ones
    double epsilon = 0.0;           // primary-balance response to growth surprises
    double rho = 0.0;               // fiscal reaction to the debt ratio
    double sigma_pb = 0.0;          // idiosyncratic primary-balance noise
    std::size_t n_residuals() const { return residuals.size() / 3; }
    void validate() const {
        if (A.size() != 9 || u0.size() != 3 || residuals.empty() || residuals.size() % 3 != 0)
            throw std::invalid_argument("A must be 3x3, u0 of length 3 and residuals an n x 3 matrix");
    }
};

inline constexpr double kRateFloor = -0.02;  // floor of the market rate, against implausible negative yields
inline constexpr std::size_t kBlock = 256;   // paths advanced together: their state fits in the L1 cache

// Simulates the `n` <= kBlock paths first, first + 1, ... for `years` years and calls
// visit(t, debt, interest, factor) at the end of each year t = 0, 1, ...: arrays of length n with the debt
// ratio, interest / GDP and the factor m_t of the linear recursion described above. Path p draws from its own
// random stream (seed, p), in the order residual index, primary-balance noise, year after year, so that it
// does not depend on the block it belongs to.
template <class Visit>
void simulate_block(double d0, double i0, double refinancing_share, const Baseline& b, const ShockModel& m,
                    std::size_t years, std::size_t first, std::size_t n, std::uint64_t seed, Visit&& visit) {
    const std::size_t n_res = m.n_residuals();
    const bool noisy = m.sigma_pb > 0.0;
    std::vector<std::uint32_t> drawn(years * n);           // index of the residual vector of each year and path
    std::vector<double> noise(noisy ? years * n : n, 0.0);  // without noise, one row of zeros serves every year
    for (std::size_t p = 0; p < n; ++p) {
        Xoshiro256 rng(seed, first + p);
        for (std::size_t t = 0; t < years; ++t) {
            const std::size_t k = static_cast<std::size_t>(rng.uniform() * static_cast<double>(n_res));
            drawn[t * n + p] = static_cast<std::uint32_t>(std::min(k, n_res - 1));
            if (noisy) noise[t * n + p] = m.sigma_pb * rng.normal();
        }
    }
    double u_g[kBlock], u_pi[kBlock], u_r[kBlock], rate[kBlock], debt[kBlock], interest[kBlock], factor[kBlock];
    std::fill_n(u_g, n, m.u0[0]);
    std::fill_n(u_pi, n, m.u0[1]);
    std::fill_n(u_r, n, m.u0[2]);
    std::fill_n(rate, n, i0);
    std::fill_n(debt, n, d0);
    const double* A = m.A.data();
    const double keep = 1.0 - refinancing_share;
    for (std::size_t t = 0; t < years; ++t) {
        double e_g[kBlock], e_pi[kBlock], e_r[kBlock];
        for (std::size_t p = 0; p < n; ++p) {
            const double* e = &m.residuals[3 * static_cast<std::size_t>(drawn[t * n + p])];
            e_g[p] = e[0];
            e_pi[p] = e[1];
            e_r[p] = e[2];
        }
        const double growth = 1.0 + b.growth[t], inflation = 1.0 + b.inflation[t], market = b.market_rate[t];
        const double fixed = m.rho * d0 - b.primary_balance[t] + b.sfa[t];
        const double* z = noisy ? &noise[t * n] : noise.data();
        for (std::size_t p = 0; p < n; ++p) {
            const double g = A[0] * u_g[p] + A[1] * u_pi[p] + A[2] * u_r[p] + e_g[p];
            const double pi = A[3] * u_g[p] + A[4] * u_pi[p] + A[5] * u_r[p] + e_pi[p];
            const double r = A[6] * u_g[p] + A[7] * u_pi[p] + A[8] * u_r[p] + e_r[p];
            const double deflator = 1.0 / ((growth + g) * (inflation + pi));
            const double market_rate = market + r;
            u_g[p] = g;
            u_pi[p] = pi;
            u_r[p] = r;
            rate[p] = keep * rate[p] + refinancing_share * (market_rate > kRateFloor ? market_rate : kRateFloor);
            interest[p] = debt[p] * rate[p] * deflator;
            factor[p] = (1.0 + rate[p]) * deflator - m.rho;
            debt[p] = factor[p] * debt[p] + (fixed - m.epsilon * g - z[p]);
        }
        visit(t, static_cast<const double*>(debt), static_cast<const double*>(interest),
              static_cast<const double*>(factor));
    }
}

// Calls fn(first, n) for the blocks of the paths 0, ..., n_paths - 1, in parallel.
template <class Fn>
void for_each_block(std::size_t n_paths, int n_threads, Fn&& fn) {
    parallel_for((n_paths + kBlock - 1) / kBlock, n_threads, [&](std::size_t k) {
        fn(k * kBlock, std::min(kBlock, n_paths - k * kBlock));
    });
}

// Monte Carlo fan chart. `debt` and `interest` (interest / GDP) receive years x paths matrices in row-major
// order: the values of a year are contiguous, as its percentiles need.
inline void stochastic_dsa(double d0, double i0, double refinancing_share, const Baseline& b, const ShockModel& m,
                           long long n_paths, std::uint64_t seed, int n_threads, double* debt, double* interest) {
    b.validate();
    m.validate();
    if (n_paths < 1) throw std::invalid_argument("n_paths must be positive");
    const std::size_t N = static_cast<std::size_t>(n_paths);
    for_each_block(N, n_threads, [&](std::size_t first, std::size_t n) {
        simulate_block(d0, i0, refinancing_share, b, m, b.horizon(), first, n, seed,
                       [&](std::size_t t, const double* d, const double* i, const double*) {
                           std::copy_n(d, n, debt + t * N + first);
                           std::copy_n(i, n, interest + t * N + first);
                       });
    });
}

// Outcome of the fiscal plans on each path: a plan that improves the primary balance by x a year for
// plan_years[k] years, and keeps the improvement afterwards, leaves the debt ratio of year `target` above its
// reference if and only if excess[p] > x slope[k, p]. The reference is the ratio of year `reference` on the
// same path, or the starting ratio d0 if `reference` is -1. `slope` is a plans x paths row-major matrix.
inline void adjustment_paths(double d0, double i0, double refinancing_share, const Baseline& b, const ShockModel& m,
                             const std::vector<int>& plan_years, int reference, int target, long long n_paths,
                             std::uint64_t seed, int n_threads, double* excess, double* slope) {
    b.validate();
    m.validate();
    if (n_paths < 1) throw std::invalid_argument("n_paths must be positive");
    if (target < 0 || target >= static_cast<int>(b.horizon()) || reference < -1 || reference >= target)
        throw std::invalid_argument("invalid year indices");
    const std::size_t N = static_cast<std::size_t>(n_paths), plans = plan_years.size();
    for_each_block(N, n_threads, [&](std::size_t first, std::size_t n) {
        std::vector<double> effect(plans * n, 0.0), effect_ref(plans * n, 0.0), debt_ref(n, d0);
        simulate_block(
            d0, i0, refinancing_share, b, m, static_cast<std::size_t>(target) + 1, first, n, seed,
            [&](std::size_t t, const double* d, const double*, const double* factor) {
                const int year = static_cast<int>(t);
                for (std::size_t k = 0; k < plans; ++k) {  // S_t = m_t S_{t-1} + min(t, n), with t counted from 1
                    const double size = static_cast<double>(std::min(year + 1, plan_years[k]));
                    double* S = &effect[k * n];
                    for (std::size_t p = 0; p < n; ++p) S[p] = factor[p] * S[p] + size;
                }
                if (year == reference) {
                    std::copy_n(d, n, debt_ref.data());
                    effect_ref = effect;
                } else if (year == target) {
                    for (std::size_t p = 0; p < n; ++p) excess[first + p] = d[p] - debt_ref[p];
                    for (std::size_t k = 0; k < plans; ++k)
                        for (std::size_t p = 0; p < n; ++p)
                            slope[k * N + first + p] = effect[k * n + p] - effect_ref[k * n + p];
                }
            });
    });
}

}  // namespace pd_engine
