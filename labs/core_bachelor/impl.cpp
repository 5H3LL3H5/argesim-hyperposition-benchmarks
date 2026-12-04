// Pure C++20 RHS contract verification (zero-allocation stateless evaluation).
#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <span>

void rhs(double, std::span<const double, 1> y, std::span<double, 1> rate) {
    rate[0] = -2.0 * y[0];
}

int main() {
    std::array<double, 1> y{0.5};
    std::array<double, 1> rate{};
    rhs(0.25, y, rate);
    assert(rate[0] == -1.0 && y[0] == 0.5);
    // Verify RK4 single-step contract on dy/dt = -2y, y(0)=1 -> exp(-2)
    constexpr int steps = 100;
    constexpr double h = 1.0 / steps;
    double val = 1.0;
    for (int i = 0; i < steps; ++i) {
        std::array<double, 1> s{val}, k1{}, k2{}, k3{}, k4{};
        rhs(i * h, s, k1);
        s[0] = val + 0.5 * h * k1[0];
        rhs((i + 0.5) * h, s, k2);
        s[0] = val + 0.5 * h * k2[0];
        rhs((i + 0.5) * h, s, k3);
        s[0] = val + h * k3[0];
        rhs((i + 1.0) * h, s, k4);
        val += (h / 6.0) * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]);
    }
    assert(std::abs(val - std::exp(-2.0)) < 1.0e-9);
    std::cout << "core_bachelor_rhs_contract=PASS\n";
    return 0;
}
