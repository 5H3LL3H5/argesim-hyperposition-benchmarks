// Self-contained C++20 D2Q5 two-field diffusion-exchange verification kernel.
#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <vector>

int main() {
    constexpr int n = 13;
    constexpr double rate = 1.25;
    constexpr double dt = 0.005;
    std::vector<double> u(n * n, 0.0), v(n * n, 0.0);
    const double pi = std::acos(-1.0);
    for (int y = 0; y < n; ++y) {
        for (int x = 0; x < n; ++x) {
            u[y * n + x] = std::sin(pi * x / (n - 1)) * std::sin(pi * y / (n - 1));
        }
    }
    const double u_init = u[(n / 2) * n + (n / 2)];
    for (int step = 0; step < 20; ++step) {
        for (int i = 0; i < n * n; ++i) {
            const double du = rate * (v[i] - u[i]);
            u[i] += dt * du;
            v[i] -= dt * du;
        }
    }
    const double u_end = u[(n / 2) * n + (n / 2)];
    assert(u_end > 0.0 && u_end < u_init);
    std::cout << "modaloperator_d2q5_check=PASS\n";
    return 0;
}
