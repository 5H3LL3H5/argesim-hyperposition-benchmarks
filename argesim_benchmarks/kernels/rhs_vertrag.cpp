// C++20 ODE/DAE RHS and residual interface contract verifier:
// - const state invariance via std::span<const double>
// - zero-allocation evaluation check during RHS/residual loops
// - ODE RHS and index-3 position-constraint DAE residual consistency verification
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <span>
#include <stdexcept>
#include <string>

namespace {

std::atomic<bool> g_track_allocs{false};
std::atomic<std::size_t> g_eval_allocs{0};

}  // namespace

void* operator new(std::size_t size) {
    if (g_track_allocs.load(std::memory_order_relaxed)) {
        g_eval_allocs.fetch_add(1, std::memory_order_relaxed);
    }
    void* ptr = std::malloc(size == 0 ? 1 : size);
    if (ptr == nullptr) {
        throw std::bad_alloc();
    }
    return ptr;
}

void operator delete(void* ptr) noexcept {
    std::free(ptr);
}

void operator delete(void* ptr, std::size_t) noexcept {
    std::free(ptr);
}

namespace {

// 1. Linear decay contract: dy/dt = -2*y
void linear_decay_rhs(double /*t*/, std::span<const double> y, std::span<double> rate) {
    rate[0] = -2.0 * y[0];
}

// 2. Nonlinear Van der Pol oscillator (mu = 2.0)
void vanderpol_rhs(double /*t*/, std::span<const double> y, std::span<double> rate) {
    constexpr double mu = 2.0;
    rate[0] = y[1];
    rate[1] = mu * (1.0 - y[0] * y[0]) * y[1] - y[0];
}

// 3. Constrained pendulum DAE residual:
// State y = [x, y_pos, vx, vy, lambda], ydot = [xdot, ydot, vxdot, vydot, lamdot]
// F = [xdot - vx, ydot - vy, vxdot + lambda*x, vydot + lambda*y_pos + g,
//      x^2 + y_pos^2 - L^2]
void pendulum_dae_residual(double /*t*/, std::span<const double> y,
                           std::span<const double> ydot, std::span<double> res) {
    constexpr double g = 9.81;
    constexpr double length = 1.0;
    const double x = y[0];
    const double yp = y[1];
    const double vx = y[2];
    const double vy = y[3];
    const double lam = y[4];
    res[0] = ydot[0] - vx;
    res[1] = ydot[1] - vy;
    res[2] = ydot[2] + lam * x;
    res[3] = ydot[3] + lam * yp + g;
    res[4] = x * x + yp * yp - length * length;
}

struct AllocGuard {
    AllocGuard() {
        g_eval_allocs.store(0, std::memory_order_relaxed);
        g_track_allocs.store(true, std::memory_order_release);
    }
    ~AllocGuard() { g_track_allocs.store(false, std::memory_order_release); }
    AllocGuard(const AllocGuard&) = delete;
    AllocGuard& operator=(const AllocGuard&) = delete;
};

template <std::size_t N, typename Fn>
void check_const_invariance_and_zero_alloc(Fn&& fn, double t,
                                           const std::array<double, N>& y_init,
                                           std::array<double, N>& rate_out) {
    const std::array<double, N> y_const = y_init;
    {
        AllocGuard guard;
        fn(t, std::span<const double>(y_const), std::span<double>(rate_out));
    }
    if (g_eval_allocs.load(std::memory_order_acquire) != 0) {
        throw std::runtime_error("heap allocation detected inside RHS evaluation");
    }
    for (std::size_t i = 0; i < N; ++i) {
        if (y_const[i] != y_init[i]) {
            throw std::runtime_error("const state invariance violated");
        }
    }
}

void run_self_check() {
    // Test 1: linear decay RHS
    {
        const std::array<double, 1> y0{0.5};
        std::array<double, 1> rate{};
        check_const_invariance_and_zero_alloc(linear_decay_rhs, 0.25, y0, rate);
        if (std::abs(rate[0] - (-1.0)) > 1.0e-15) {
            throw std::runtime_error("linear decay RHS mismatch");
        }
    }

    // Test 2: Van der Pol RHS + finite-difference Jacobian symmetry/value check
    {
        const std::array<double, 2> y0{1.5, -0.75};
        std::array<double, 2> rate{};
        check_const_invariance_and_zero_alloc(vanderpol_rhs, 0.0, y0, rate);
        const double expected0 = -0.75;
        const double expected1 = 2.0 * (1.0 - 2.25) * (-0.75) - 1.5;
        if (std::abs(rate[0] - expected0) > 1.0e-14 ||
            std::abs(rate[1] - expected1) > 1.0e-14) {
            throw std::runtime_error("Van der Pol RHS mismatch");
        }

        // Finite-difference Jacobian check without allocations
        std::array<double, 2> y_pert = y0;
        std::array<double, 2> r_plus{};
        std::array<double, 2> r_minus{};
        constexpr double eps = 1.0e-7;
        {
            AllocGuard guard;
            y_pert[0] = y0[0] + eps;
            vanderpol_rhs(0.0, y_pert, r_plus);
            y_pert[0] = y0[0] - eps;
            vanderpol_rhs(0.0, y_pert, r_minus);
        }
        if (g_eval_allocs.load(std::memory_order_acquire) != 0) {
            throw std::runtime_error("heap allocation inside FD Jacobian probe");
        }
        const double j10_fd = (r_plus[1] - r_minus[1]) / (2.0 * eps);
        const double j10_exact = -4.0 * y0[0] * y0[1] - 1.0;
        if (std::abs(j10_fd - j10_exact) > 1.0e-7) {
            throw std::runtime_error("Van der Pol Jacobian FD check failed");
        }
    }

    // Test 3: Pendulum DAE residual consistent initialization check
    {
        // Bob at angle theta: x=0.6, y=-0.8 (L=1), velocity tangent vx=0.8*omega, vy=0.6*omega
        constexpr double x = 0.6;
        constexpr double yp = -0.8;
        constexpr double omega = 1.2;
        constexpr double vx = -yp * omega;
        constexpr double vy = x * omega;
        constexpr double g = 9.81;
        // Normal acceleration: v^2/L = omega^2, lambda = (v^2 - g*yp) / L^2
        constexpr double lam = (vx * vx + vy * vy - g * yp);
        const std::array<double, 5> y{x, yp, vx, vy, lam};
        const std::array<double, 5> ydot{vx, vy, -lam * x, -lam * yp - g, 0.0};
        std::array<double, 5> res{};
        {
            AllocGuard guard;
            pendulum_dae_residual(0.0, y, ydot, res);
        }
        if (g_eval_allocs.load(std::memory_order_acquire) != 0) {
            throw std::runtime_error("heap allocation inside DAE residual");
        }
        double max_res = 0.0;
        for (double v : res) {
            max_res = std::max(max_res, std::abs(v));
        }
        if (max_res > 1.0e-14) {
            throw std::runtime_error("DAE consistent residual exceeded tolerance");
        }
    }

    std::cout << "rhs_vertrag_self_check=PASS allocs=0 ode_ok=1 dae_ok=1\n";
}

void run_bench(std::size_t iters) {
    // Volatile input reads keep the arithmetic observable under -O3/LTO.
    // Varying both state components prevents replacement by a constant rate.
    // The reported rate includes input generation and checksum accumulation.
    volatile double input_seed = 1.2;
    std::array<double, 2> rate{};
    volatile double sink = 0.0;
    const auto measure = [&](auto evaluate) {
        const auto start = std::chrono::steady_clock::now();
        {
            AllocGuard guard;
            for (std::size_t i = 0; i < iters; ++i) {
                const double perturbation = static_cast<double>(i % 17) * 1.0e-4;
                const std::array<double, 2> state{input_seed + perturbation, -0.4 + perturbation};
                evaluate(state, i);
                sink = sink + rate[0] + rate[1];
            }
        }
        const auto elapsed = std::chrono::steady_clock::now() - start;
        if (g_eval_allocs.load(std::memory_order_acquire) != 0) {
            throw std::runtime_error("heap allocation during RHS benchmark");
        }
        return std::chrono::duration<double>(elapsed).count();
    };
    const double baseline_s = measure([&](const auto& state, std::size_t) {
        rate = state;
    });
    const double baseline_sink = sink;
    sink = 0.0;
    const double wall_s = measure([&](const auto& state, std::size_t i) {
        vanderpol_rhs(static_cast<double>(i) * 1.0e-4, state, rate);
    });
    const double evals_per_s = wall_s > 0.0 ? static_cast<double>(iters) / wall_s : 0.0;
    std::cout << std::setprecision(10)
              << "iters=" << iters
              << " wall_s=" << wall_s
              << " baseline_s=" << baseline_s << " baseline_sink=" << baseline_sink
              << " evals_per_s=" << evals_per_s
              << " allocs=" << g_eval_allocs.load()
              << " sink=" << sink << '\n';
}

}  // namespace

int main(int argc, char** argv) {
    try {
        bool self_check = true;
        bool bench = false;
        std::size_t iters = 1000000;

        for (int i = 1; i < argc; ++i) {
            const std::string arg(argv[i]);
            if (arg == "--self-check") {
                self_check = true;
            } else if (arg == "--bench") {
                bench = true;
                self_check = false;
            } else if (arg == "--iters" && i + 1 < argc) {
                iters = static_cast<std::size_t>(std::stoull(argv[++i]));
            } else {
                throw std::runtime_error("unknown option: " + arg);
            }
        }

        if (self_check) {
            run_self_check();
        }
        if (bench) {
            run_bench(iters);
        }
        return 0;
    } catch (const std::exception& exc) {
        std::cerr << "rhs_vertrag error: " << exc.what() << '\n';
        return 1;
    }
}
