// Pure C++20 exact integer-scaled residual goal interval check (dependency-free).
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    // 1D discrete Dirichlet stencil K = I + (m/d) L on interior nodes
    // For field = {100, 200, 100}, L*field = {0, 200, 0}, so (I + 1/4 L) field = {100, 250, 100}.
    constexpr std::int64_t m = 1, d = 4;
    const std::vector<std::int64_t> field{100, 200, 100};
    const std::vector<std::int64_t> rhs{100, 250, 100};
    std::int64_t max_res = 0;
    for (std::size_t i = 0; i < field.size(); ++i) {
        const std::int64_t left = (i > 0) ? field[i - 1] : 0;
        const std::int64_t right = (i + 1 < field.size()) ? field[i + 1] : 0;
        const std::int64_t lap = 2 * field[i] - left - right;
        const std::int64_t lhs_scaled = d * field[i] + m * lap;
        const std::int64_t rhs_scaled = d * rhs[i];
        const std::int64_t diff = lhs_scaled >= rhs_scaled ? (lhs_scaled - rhs_scaled) : (rhs_scaled - lhs_scaled);
        if (diff > max_res) max_res = diff;
    }
    assert(max_res == 0);
    std::cout << "physik_residual_exact_check=PASS max_res=" << max_res << "\n";
    return 0;
}
