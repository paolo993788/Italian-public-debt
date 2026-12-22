// Micro-benchmarks of the C++ debt engine at the sizes used by the notebooks.
//
//   core_bench           full sizes, 9 repeats per kernel (build with CMAKE_BUILD_TYPE=Release)
//   core_bench --quick   small sizes, 1 repeat (a smoke test for CI; the timings are not meaningful)
//
// Each kernel is timed with std::chrono::steady_clock and the median of the repeats is reported, on one thread and
// on all hardware threads. The scenario has round numbers close to the Italian ones, and 29 made-up residual vectors
// stand for the 29 years of the estimated model. A checksum of each result is printed so that the work cannot be
// optimised away and runs can be compared.

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <functional>
#include <numeric>
#include <string>
#include <thread>
#include <vector>

#include "debt_dynamics.hpp"
#include "parallel.hpp"

namespace {

double median_ms(int repeats, const std::function<double()>& run, double& checksum) {
    std::vector<double> ms;
    for (int r = 0; r < repeats; ++r) {
        const auto start = std::chrono::steady_clock::now();
        checksum = run();
        const auto stop = std::chrono::steady_clock::now();
        ms.push_back(std::chrono::duration<double, std::milli>(stop - start).count());
    }
    std::sort(ms.begin(), ms.end());
    return ms[ms.size() / 2];
}

void row(const char* kernel, const std::string& size, int threads, double ms, double checksum) {
    std::printf("| %-16s | %-46s | %7d | %10.3f | %+.6e |\n", kernel, size.c_str(), threads, ms, checksum);
}

pd_engine::Baseline scenario(std::size_t years) {
    pd_engine::Baseline b;
    b.growth.assign(years, 0.007);
    b.inflation.assign(years, 0.02);
    b.market_rate.assign(years, 0.036);
    b.primary_balance.assign(years, 0.008);
    b.sfa.assign(years, 0.0);
    return b;
}

pd_engine::ShockModel shocks(double sigma_pb) {
    pd_engine::ShockModel m;
    m.A = {-0.1, 0.4, -0.4, 0.2, 0.5, 0.0, 0.1, 0.0, 0.7};
    for (int year = 0; year < 29; ++year) {
        m.residuals.push_back(0.03 * std::sin(1.0 + 2.1 * year));
        m.residuals.push_back(0.01 * std::sin(2.0 + 1.3 * year));
        m.residuals.push_back(0.01 * std::sin(3.0 + 0.7 * year));
    }
    m.u0 = {0.0, 0.0, 0.0};
    m.epsilon = 0.5;
    m.sigma_pb = sigma_pb;
    return m;
}

}  // namespace

int main(int argc, char** argv) {
    const bool quick = argc > 1 && std::strcmp(argv[1], "--quick") == 0;
    const int repeats = quick ? 1 : 9;
    const int all = pd_engine::resolve_threads(0);
    const std::vector<int> thread_counts = all > 1 ? std::vector<int>{1, all} : std::vector<int>{1};
    std::printf("hardware threads: %u; %s\n\n", std::thread::hardware_concurrency(), quick ? "quick mode" : "full sizes");
    std::printf("| %-16s | %-46s | %7s | %10s | %-13s |\n", "kernel", "size", "threads", "median ms", "checksum");
    std::printf("|%s|%s|%s|%s|%s|\n", std::string(18, '-').c_str(), std::string(48, '-').c_str(),
                std::string(9, '-').c_str(), std::string(12, '-').c_str(), std::string(15, '-').c_str());

    const std::size_t years = 10;
    const pd_engine::Baseline b = scenario(years);
    const std::size_t many = quick ? 1000 : 100000, fewer = quick ? 1000 : 20000;
    double checksum = 0.0, ms = 0.0;

    std::vector<double> debt(years * many), interest(years * many);
    for (const double sigma_pb : {0.0, 0.005}) {
        const pd_engine::ShockModel m = shocks(sigma_pb);
        const std::string size = std::to_string(many) + " paths x 10 years" + (sigma_pb > 0.0 ? ", noisy primary balance" : "");
        for (int threads : thread_counts) {
            ms = median_ms(repeats, [&] {
                pd_engine::stochastic_dsa(1.37, 0.029, 0.15, b, m, static_cast<long long>(many), 1, threads, debt.data(),
                                          interest.data());
                return std::accumulate(debt.end() - static_cast<std::ptrdiff_t>(many), debt.end(), 0.0);
            }, checksum);
            row("stochastic_dsa", size, threads, ms, checksum);
        }
    }
    const std::vector<int> plan_years = {4, 7};
    std::vector<double> excess(fewer), slope(plan_years.size() * fewer);
    for (int threads : thread_counts) {
        ms = median_ms(repeats, [&] {
            pd_engine::adjustment_paths(1.37, 0.029, 0.15, b, shocks(0.0), plan_years, -1, static_cast<int>(years) - 1,
                                        static_cast<long long>(fewer), 1, threads, excess.data(), slope.data());
            return std::accumulate(excess.begin(), excess.end(), 0.0) + std::accumulate(slope.begin(), slope.end(), 0.0);
        }, checksum);
        row("adjustment_paths", std::to_string(fewer) + " paths x 10 years, plans of 4 and 7 years", threads, ms, checksum);
    }
    return 0;
}
