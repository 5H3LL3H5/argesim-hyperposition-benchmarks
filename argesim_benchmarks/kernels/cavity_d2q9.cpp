// C++20 D2Q9 BGK lid-driven cavity kernel with AoS/SoA layouts,
// half-way Bounce-Back walls, Zou-He moving top lid, and mass telemetry.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

constexpr std::array<int, 9> kCx{0, 1, 0, -1, 0, 1, -1, -1, 1};
constexpr std::array<int, 9> kCy{0, 0, 1, 0, -1, 1, 1, -1, -1};
constexpr std::array<int, 9> kOpp{0, 3, 4, 1, 2, 7, 8, 5, 6};
constexpr std::array<double, 9> kW{
    4.0 / 9.0, 1.0 / 9.0, 1.0 / 9.0, 1.0 / 9.0, 1.0 / 9.0,
    1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0};

enum class Layout { AoS, SoA };

struct CavitySummary {
    int n = 0;
    int steps = 0;
    Layout layout = Layout::SoA;
    double re = 100.0;
    double u_lid = 0.1;
    double omega = 1.0;
    double initial_mass = 0.0;
    double final_mass = 0.0;
    double mass_rel_err = 0.0;
    double min_rho = 0.0;
    double max_rho = 0.0;
    double kinetic_energy = 0.0;
    double u_center = 0.0;
    double v_center = 0.0;
    double wall_s = 0.0;
    double mlups = 0.0;
};

struct AoSBuffer {
    int n = 0;
    std::vector<double> data;

    explicit AoSBuffer(int grid_n)
        : n(grid_n), data(static_cast<std::size_t>(grid_n) * grid_n * 9, 0.0) {}

    double get(int x, int y, int k) const {
        const std::size_t idx =
            (static_cast<std::size_t>(y) * n + static_cast<std::size_t>(x)) * 9 +
            static_cast<std::size_t>(k);
        return data[idx];
    }

    void set(int x, int y, int k, double val) {
        const std::size_t idx =
            (static_cast<std::size_t>(y) * n + static_cast<std::size_t>(x)) * 9 +
            static_cast<std::size_t>(k);
        data[idx] = val;
    }
};

struct SoABuffer {
    int n = 0;
    std::size_t plane = 0;
    std::vector<double> data;

    explicit SoABuffer(int grid_n)
        : n(grid_n),
          plane(static_cast<std::size_t>(grid_n) * grid_n),
          data(plane * 9, 0.0) {}

    double get(int x, int y, int k) const {
        const std::size_t idx =
            static_cast<std::size_t>(k) * plane +
            static_cast<std::size_t>(y) * n + static_cast<std::size_t>(x);
        return data[idx];
    }

    void set(int x, int y, int k, double val) {
        const std::size_t idx =
            static_cast<std::size_t>(k) * plane +
            static_cast<std::size_t>(y) * n + static_cast<std::size_t>(x);
        data[idx] = val;
    }
};

template <typename Buffer>
void initialize_rest(Buffer& buf) {
    for (int y = 0; y < buf.n; ++y) {
        for (int x = 0; x < buf.n; ++x) {
            for (int k = 0; k < 9; ++k) {
                buf.set(x, y, k, kW[static_cast<std::size_t>(k)]);
            }
        }
    }
}

inline void bgk_collide(
    std::array<double, 9>& f, double omega, double& rho_out, double& u_out, double& v_out) {
    const double rho = f[0] + f[1] + f[2] + f[3] + f[4] + f[5] + f[6] + f[7] + f[8];
    const double inv_rho = 1.0 / rho;
    const double u = (f[1] + f[5] + f[8] - f[3] - f[6] - f[7]) * inv_rho;
    const double v = (f[2] + f[5] + f[6] - f[4] - f[7] - f[8]) * inv_rho;
    const double uu = u * u + v * v;
    const double base = 1.0 - 1.5 * uu;
    for (int k = 0; k < 9; ++k) {
        const std::size_t ks = static_cast<std::size_t>(k);
        const double cu = static_cast<double>(kCx[ks]) * u + static_cast<double>(kCy[ks]) * v;
        const double feq = kW[ks] * rho * (base + 3.0 * cu + 4.5 * cu * cu);
        f[ks] = f[ks] + omega * (feq - f[ks]);
    }
    rho_out = rho;
    u_out = u;
    v_out = v;
}

template <typename Buffer>
void step_d2q9(const Buffer& src, Buffer& dst, int n, double omega, double u_lid) {
    // Pull streaming + half-way Bounce-Back on bottom/left/right walls +
    // Zou-He velocity BC on top moving lid (y = n - 1, 0 < x < n - 1).
    for (int y = 0; y < n; ++y) {
        for (int x = 0; x < n; ++x) {
            std::array<double, 9> f{};
            for (int k = 0; k < 9; ++k) {
                const std::size_t ks = static_cast<std::size_t>(k);
                const int sx = x - kCx[ks];
                const int sy = y - kCy[ks];
                if (sx < 0 || sx >= n || sy < 0 || sy >= n) {
                    // Half-way wall bounce-back preserves mass on stationary walls.
                    f[ks] = src.get(x, y, kOpp[ks]);
                } else {
                    f[ks] = src.get(sx, sy, k);
                }
            }

            if (y == n - 1 && x > 0 && x < n - 1) {
                // Zou-He moving top lid (u = u_lid, v = 0):
                // known: f0, f1, f3 (on-lid), f2, f5, f6 (coming from interior).
                const double rho = f[0] + f[1] + f[3] + 2.0 * (f[2] + f[5] + f[6]);
                f[4] = f[2];
                f[7] = f[5] + 0.5 * (f[1] - f[3]) - 0.5 * rho * u_lid;
                f[8] = f[6] - 0.5 * (f[1] - f[3]) + 0.5 * rho * u_lid;
            } else if (y == n - 1 && (x == 0 || x == n - 1)) {
                // Top corners: stationary bounce-back / zero velocity.
                for (int k = 1; k < 9; ++k) {
                    const std::size_t ks = static_cast<std::size_t>(k);
                    const int sx = x - kCx[ks];
                    const int sy = y - kCy[ks];
                    if (sx < 0 || sx >= n || sy < 0 || sy >= n) {
                        f[ks] = src.get(x, y, kOpp[ks]);
                    }
                }
            }

            double rho = 0.0;
            double u = 0.0;
            double v = 0.0;
            bgk_collide(f, omega, rho, u, v);
            for (int k = 0; k < 9; ++k) {
                dst.set(x, y, k, f[static_cast<std::size_t>(k)]);
            }
        }
    }
}

template <typename Buffer>
void compute_diagnostics(const Buffer& buf, double& total_mass, double& min_rho,
                         double& max_rho, double& ke, double& u_c, double& v_c) {
    const int n = buf.n;
    total_mass = 0.0;
    min_rho = 1.0e300;
    max_rho = -1.0e300;
    ke = 0.0;
    const int cx_mid = n / 2;
    const int cy_mid = n / 2;
    u_c = 0.0;
    v_c = 0.0;

    for (int y = 0; y < n; ++y) {
        for (int x = 0; x < n; ++x) {
            double f[9]{};
            double rho = 0.0;
            for (int k = 0; k < 9; ++k) {
                f[k] = buf.get(x, y, k);
                rho += f[k];
            }
            if (!(rho > 0.0) || !std::isfinite(rho)) {
                throw std::runtime_error("non-positive or non-finite density");
            }
            const double u = (f[1] + f[5] + f[8] - f[3] - f[6] - f[7]) / rho;
            const double v = (f[2] + f[5] + f[6] - f[4] - f[7] - f[8]) / rho;
            total_mass += rho;
            min_rho = std::min(min_rho, rho);
            max_rho = std::max(max_rho, rho);
            ke += 0.5 * rho * (u * u + v * v);
            if (x == cx_mid && y == cy_mid) {
                u_c = u;
                v_c = v;
            }
        }
    }
}

template <typename Buffer>
CavitySummary run_cavity(int n, double re, double u_lid, int steps, Layout layout,
                         std::vector<double>* out_rho = nullptr) {
    const double nu = u_lid * static_cast<double>(n - 1) / re;
    const double tau = 0.5 + 3.0 * nu;
    const double omega = 1.0 / tau;

    Buffer a(n);
    Buffer b(n);
    initialize_rest(a);

    double init_mass = 0.0;
    double mn = 0.0;
    double mx = 0.0;
    double ke = 0.0;
    double uc = 0.0;
    double vc = 0.0;
    compute_diagnostics(a, init_mass, mn, mx, ke, uc, vc);

    const auto t0 = std::chrono::steady_clock::now();
    for (int s = 0; s < steps; ++s) {
        step_d2q9(a, b, n, omega, u_lid);
        std::swap(a.data, b.data);
    }
    const auto t1 = std::chrono::steady_clock::now();
    const double wall_s = std::chrono::duration<double>(t1 - t0).count();

    double final_mass = 0.0;
    compute_diagnostics(a, final_mass, mn, mx, ke, uc, vc);

    if (out_rho != nullptr) {
        out_rho->resize(static_cast<std::size_t>(n) * n);
        for (int y = 0; y < n; ++y) {
            for (int x = 0; x < n; ++x) {
                double rho = 0.0;
                for (int k = 0; k < 9; ++k) {
                    rho += a.get(x, y, k);
                }
                (*out_rho)[static_cast<std::size_t>(y) * n + static_cast<std::size_t>(x)] = rho;
            }
        }
    }

    CavitySummary summary;
    summary.n = n;
    summary.steps = steps;
    summary.layout = layout;
    summary.re = re;
    summary.u_lid = u_lid;
    summary.omega = omega;
    summary.initial_mass = init_mass;
    summary.final_mass = final_mass;
    summary.mass_rel_err = std::abs(final_mass - init_mass) / init_mass;
    summary.min_rho = mn;
    summary.max_rho = mx;
    summary.kinetic_energy = ke;
    summary.u_center = uc;
    summary.v_center = vc;
    summary.wall_s = wall_s;
    summary.mlups = wall_s > 0.0
        ? (static_cast<double>(n) * n * steps) / (wall_s * 1.0e6)
        : 0.0;
    return summary;
}

void print_summary(const CavitySummary& s) {
    std::cout << std::setprecision(10)
              << "layout=" << (s.layout == Layout::AoS ? "aos" : "soa")
              << " n=" << s.n
              << " steps=" << s.steps
              << " re=" << s.re
              << " omega=" << s.omega
              << " initial_mass=" << s.initial_mass
              << " final_mass=" << s.final_mass
              << " mass_rel_err=" << s.mass_rel_err
              << " min_rho=" << s.min_rho
              << " max_rho=" << s.max_rho
              << " ke=" << s.kinetic_energy
              << " u_center=" << s.u_center
              << " v_center=" << s.v_center
              << " wall_s=" << s.wall_s
              << " mlups=" << s.mlups << '\n';
}

}  // namespace

int main(int argc, char** argv) {
    try {
        Layout layout = Layout::SoA;
        int n = 33;
        double re = 100.0;
        double u_lid = 0.1;
        int steps = 200;
        bool bench = false;
        bool verify = false;

        for (int i = 1; i < argc; ++i) {
            const std::string arg(argv[i]);
            auto need_val = [&](const char* flag) -> std::string {
                if (i + 1 >= argc) {
                    throw std::runtime_error(std::string("missing value for ") + flag);
                }
                return std::string(argv[++i]);
            };
            if (arg == "--layout") {
                const std::string val = need_val("--layout");
                if (val == "aos") {
                    layout = Layout::AoS;
                } else if (val == "soa") {
                    layout = Layout::SoA;
                } else {
                    throw std::runtime_error("layout must be 'aos' or 'soa'");
                }
            } else if (arg == "--n") {
                n = std::stoi(need_val("--n"));
            } else if (arg == "--re") {
                re = std::stod(need_val("--re"));
            } else if (arg == "--u-lid") {
                u_lid = std::stod(need_val("--u-lid"));
            } else if (arg == "--steps") {
                steps = std::stoi(need_val("--steps"));
            } else if (arg == "--bench") {
                bench = true;
            } else if (arg == "--verify") {
                verify = true;
            } else {
                throw std::runtime_error("unknown option: " + arg);
            }
        }

        if (n < 5 || n > 4096 || steps < 1 || !(re > 0.0) || !(u_lid > 0.0 && u_lid < 0.4)) {
            throw std::runtime_error("invalid cavity simulation parameters");
        }

        if (verify) {
            std::vector<double> rho_aos;
            std::vector<double> rho_soa;
            const auto s_aos = run_cavity<AoSBuffer>(n, re, u_lid, steps, Layout::AoS, &rho_aos);
            const auto s_soa = run_cavity<SoABuffer>(n, re, u_lid, steps, Layout::SoA, &rho_soa);
            double max_diff = 0.0;
            for (std::size_t idx = 0; idx < rho_aos.size(); ++idx) {
                max_diff = std::max(max_diff, std::abs(rho_aos[idx] - rho_soa[idx]));
            }
            print_summary(s_aos);
            print_summary(s_soa);
            std::cout << "aos_soa_max_rho_diff=" << std::setprecision(10) << max_diff << '\n';
            if (max_diff > 1.0e-12) {
                throw std::runtime_error("AoS and SoA density fields diverged");
            }
            if (s_aos.mass_rel_err > 1.0e-2 || s_soa.mass_rel_err > 1.0e-2) {
                throw std::runtime_error("mass conservation error exceeded tolerance");
            }
            if (!(s_soa.kinetic_energy > 0.0)) {
                throw std::runtime_error("expected positive kinetic energy from moving lid");
            }
            return 0;
        }

        if (bench) {
            const auto s_aos = run_cavity<AoSBuffer>(n, re, u_lid, steps, Layout::AoS);
            const auto s_soa = run_cavity<SoABuffer>(n, re, u_lid, steps, Layout::SoA);
            print_summary(s_aos);
            print_summary(s_soa);
            return 0;
        }

        const auto summary = (layout == Layout::AoS)
            ? run_cavity<AoSBuffer>(n, re, u_lid, steps, Layout::AoS)
            : run_cavity<SoABuffer>(n, re, u_lid, steps, Layout::SoA);
        print_summary(summary);
        return 0;
    } catch (const std::exception& exc) {
        std::cerr << "cavity_d2q9 error: " << exc.what() << '\n';
        return 1;
    }
}
