// pybind11 bindings exposing the debt engine as public_debt._core.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <vector>

#include "debt_dynamics.hpp"

namespace py = pybind11;
using DoubleArray = py::array_t<double, py::array::c_style | py::array::forcecast>;

namespace {

std::vector<double> to_vector(const DoubleArray& a) {
    const auto buf = a.request();
    const double* ptr = static_cast<const double*>(buf.ptr);
    return std::vector<double>(ptr, ptr + buf.size);
}

py::array_t<double> to_array(const std::vector<double>& v) {
    py::array_t<double> out(v.size());
    std::copy(v.begin(), v.end(), out.mutable_data());
    return out;
}

// Uninitialised rows x cols matrix, filled in place by the engine.
py::array_t<double> new_matrix(std::size_t rows, long long cols) {
    return py::array_t<double>(std::vector<py::ssize_t>{static_cast<py::ssize_t>(rows), static_cast<py::ssize_t>(cols)});
}

pd_engine::Baseline make_baseline(const DoubleArray& g, const DoubleArray& pi, const DoubleArray& r, const DoubleArray& pb,
                                  const DoubleArray& sfa) {
    pd_engine::Baseline b{to_vector(g), to_vector(pi), to_vector(r), to_vector(pb), to_vector(sfa)};
    b.validate();
    return b;
}

pd_engine::ShockModel make_shocks(const DoubleArray& A, const DoubleArray& residuals, const DoubleArray& u0, double epsilon,
                                  double rho, double sigma_pb) {
    pd_engine::ShockModel m;
    m.A = to_vector(A);
    m.residuals = to_vector(residuals);
    m.u0 = to_vector(u0);
    m.epsilon = epsilon;
    m.rho = rho;
    m.sigma_pb = sigma_pb;
    m.validate();
    return m;
}

void check_paths(long long n_paths) {
    if (n_paths < 1) throw std::invalid_argument("n_paths must be positive");
}

}  // namespace

PYBIND11_MODULE(_core, m) {
    m.doc() = "C++ public debt dynamics and stochastic debt sustainability engine for public_debt.";

    m.def(
        "project",
        [](double d0, double i0, double refinancing_share, const DoubleArray& growth, const DoubleArray& inflation,
           const DoubleArray& market_rate, const DoubleArray& primary_balance, const DoubleArray& sfa) {
            const auto p = pd_engine::project(d0, i0, refinancing_share,
                                              make_baseline(growth, inflation, market_rate, primary_balance, sfa));
            py::dict d;
            d["debt"] = to_array(p.debt);
            d["effective_rate"] = to_array(p.effective_rate);
            d["interest"] = to_array(p.interest);
            d["snowball"] = to_array(p.snowball);
            return d;
        },
        py::arg("d0"), py::arg("i0"), py::arg("refinancing_share"), py::arg("growth"), py::arg("inflation"),
        py::arg("market_rate"), py::arg("primary_balance"), py::arg("sfa"),
        "Deterministic projection of the debt ratio with a gradually repricing effective interest rate.");

    m.def(
        "stochastic_dsa",
        [](double d0, double i0, double refinancing_share, const DoubleArray& growth, const DoubleArray& inflation,
           const DoubleArray& market_rate, const DoubleArray& primary_balance, const DoubleArray& sfa, const DoubleArray& A,
           const DoubleArray& residuals, const DoubleArray& u0, double epsilon, double rho, double sigma_pb,
           long long n_paths, std::uint64_t seed, int n_threads) {
            const auto b = make_baseline(growth, inflation, market_rate, primary_balance, sfa);
            const auto s = make_shocks(A, residuals, u0, epsilon, rho, sigma_pb);
            check_paths(n_paths);
            auto debt = new_matrix(b.horizon(), n_paths), interest = new_matrix(b.horizon(), n_paths);
            double *debt_out = debt.mutable_data(), *interest_out = interest.mutable_data();
            {
                py::gil_scoped_release release;
                pd_engine::stochastic_dsa(d0, i0, refinancing_share, b, s, n_paths, seed, n_threads, debt_out, interest_out);
            }
            py::dict d;
            d["debt"] = debt;
            d["interest"] = interest;
            return d;
        },
        py::arg("d0"), py::arg("i0"), py::arg("refinancing_share"), py::arg("growth"), py::arg("inflation"),
        py::arg("market_rate"), py::arg("primary_balance"), py::arg("sfa"), py::arg("A"), py::arg("residuals"),
        py::arg("u0"), py::arg("epsilon") = 0.0, py::arg("rho") = 0.0, py::arg("sigma_pb") = 0.0,
        py::arg("n_paths") = 100000, py::arg("seed") = 12345, py::arg("n_threads") = 0,
        "Monte Carlo fan chart of the debt ratio with bootstrapped VAR(1) macro shocks: years x paths matrices.");

    m.def(
        "adjustment_paths",
        [](double d0, double i0, double refinancing_share, const DoubleArray& growth, const DoubleArray& inflation,
           const DoubleArray& market_rate, const DoubleArray& primary_balance, const DoubleArray& sfa, const DoubleArray& A,
           const DoubleArray& residuals, const DoubleArray& u0, double epsilon, double rho, double sigma_pb,
           const std::vector<int>& plan_years, int reference, int target, long long n_paths, std::uint64_t seed,
           int n_threads) {
            const auto b = make_baseline(growth, inflation, market_rate, primary_balance, sfa);
            const auto s = make_shocks(A, residuals, u0, epsilon, rho, sigma_pb);
            check_paths(n_paths);
            py::array_t<double> excess(static_cast<py::ssize_t>(n_paths));
            auto slope = new_matrix(plan_years.size(), n_paths);
            double *excess_out = excess.mutable_data(), *slope_out = slope.mutable_data();
            {
                py::gil_scoped_release release;
                pd_engine::adjustment_paths(d0, i0, refinancing_share, b, s, plan_years, reference, target, n_paths, seed,
                                            n_threads, excess_out, slope_out);
            }
            return py::make_tuple(excess, slope);
        },
        py::arg("d0"), py::arg("i0"), py::arg("refinancing_share"), py::arg("growth"), py::arg("inflation"),
        py::arg("market_rate"), py::arg("primary_balance"), py::arg("sfa"), py::arg("A"), py::arg("residuals"),
        py::arg("u0"), py::arg("epsilon"), py::arg("rho"), py::arg("sigma_pb"), py::arg("plan_years"),
        py::arg("reference"), py::arg("target"), py::arg("n_paths") = 20000, py::arg("seed") = 12345,
        py::arg("n_threads") = 0,
        "Debt above its reference on each path (excess) and its fall per unit of annual improvement of the primary "
        "balance, for plans of different length (slope, plans x paths).");
}
