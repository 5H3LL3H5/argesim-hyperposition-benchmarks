// C++20 grouped QSS3/QSS4 vorticity-streamfunction kernel with AoS/SoA layouts
// and self-contained orthonormal 2D DST-I discrete Poisson solver.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

enum class Layout { AoS, SoA };

class DiscretePoissonSolver {
public:
    int n = 0;
    int m = 0;
    double re = 100.0;
    double ih = 1.0;
    double h = 1.0;

    DiscretePoissonSolver(int grid_n, double reynolds)
        : n(grid_n),
          m(grid_n - 2),
          re(reynolds),
          ih(static_cast<double>(grid_n - 1)),
          h(1.0 / static_cast<double>(grid_n - 1)),
          dst_(static_cast<std::size_t>(m) * m, 0.0),
          inv_eig_(static_cast<std::size_t>(m) * m, 0.0),
          work_(static_cast<std::size_t>(m) * m, 0.0),
          spec_(static_cast<std::size_t>(m) * m, 0.0) {
        if (n < 5 || !(re > 0.0)) {
            throw std::runtime_error("invalid grid size or Reynolds number");
        }
        const double pi = std::acos(-1.0);
        const double scale = std::sqrt(2.0 / ih);
        for (int r = 0; r < m; ++r) {
            for (int c = 0; c < m; ++c) {
                dst_[static_cast<std::size_t>(r) * m + c] =
                    scale * std::sin(pi * static_cast<double>((r + 1) * (c + 1)) / ih);
            }
        }
        for (int p = 0; p < m; ++p) {
            const double sp = std::sin(static_cast<double>(p + 1) * pi / (2.0 * ih));
            for (int q = 0; q < m; ++q) {
                const double sq = std::sin(static_cast<double>(q + 1) * pi / (2.0 * ih));
                const double eig = 4.0 * ih * ih * (sp * sp + sq * sq);
                inv_eig_[static_cast<std::size_t>(p) * m + q] = 1.0 / eig;
            }
        }
    }

    void solve_poisson(const double* z_full, double* psi_full) const {
        // Interior m x m DST-I forward: work = DST * Z_int, spec = work * DST^T.
        for (int r = 0; r < m; ++r) {
            for (int c = 0; c < m; ++c) {
                double acc = 0.0;
                for (int k = 0; k < m; ++k) {
                    const double zval = z_full[static_cast<std::size_t>(k + 1) * n + (c + 1)];
                    acc += dst_[static_cast<std::size_t>(r) * m + k] * zval;
                }
                work_[static_cast<std::size_t>(r) * m + c] = acc;
            }
        }
        for (int r = 0; r < m; ++r) {
            for (int c = 0; c < m; ++c) {
                double acc = 0.0;
                for (int k = 0; k < m; ++k) {
                    acc += work_[static_cast<std::size_t>(r) * m + k] *
                           dst_[static_cast<std::size_t>(c) * m + k];
                }
                const std::size_t idx = static_cast<std::size_t>(r) * m + c;
                spec_[idx] = acc * inv_eig_[idx];
            }
        }
        // Inverse DST-I (S is symmetric & orthogonal).
        for (int r = 0; r < m; ++r) {
            for (int c = 0; c < m; ++c) {
                double acc = 0.0;
                for (int k = 0; k < m; ++k) {
                    acc += dst_[static_cast<std::size_t>(r) * m + k] *
                           spec_[static_cast<std::size_t>(k) * m + c];
                }
                work_[static_cast<std::size_t>(r) * m + c] = acc;
            }
        }
        std::fill_n(psi_full, static_cast<std::size_t>(n) * n, 0.0);
        for (int r = 0; r < m; ++r) {
            for (int c = 0; c < m; ++c) {
                double acc = 0.0;
                for (int k = 0; k < m; ++k) {
                    acc += work_[static_cast<std::size_t>(r) * m + k] *
                           dst_[static_cast<std::size_t>(c) * m + k];
                }
                psi_full[static_cast<std::size_t>(r + 1) * n + (c + 1)] = acc;
            }
        }
    }

    double poisson_max_residual(const double* z_full, const double* psi_full) const {
        double max_res = 0.0;
        const double ih2 = ih * ih;
        for (int y = 1; y < n - 1; ++y) {
            for (int x = 1; x < n - 1; ++x) {
                const std::size_t i = static_cast<std::size_t>(y) * n + x;
                const double neg_lap =
                    (4.0 * psi_full[i] - psi_full[i - 1] - psi_full[i + 1] -
                     psi_full[i - n] - psi_full[i + n]) *
                    ih2;
                max_res = std::max(max_res, std::abs(neg_lap - z_full[i]));
            }
        }
        return max_res;
    }

private:
    std::vector<double> dst_;
    std::vector<double> inv_eig_;
    mutable std::vector<double> work_;
    mutable std::vector<double> spec_;
};

struct QssSummary {
    int n = 0;
    int order = 3;
    Layout layout = Layout::SoA;
    double re = 100.0;
    double quantum = 1.0e-4;
    double t_end = 0.1;
    std::size_t segments = 0;
    double max_band_defect = 0.0;
    double peak_vorticity = 0.0;
    double max_poisson_residual = 0.0;
    double wall_s = 0.0;
};

struct SoAQssSolver {
    DiscretePoissonSolver grid;
    int order = 3;
    std::vector<std::vector<double>> z;
    std::vector<std::vector<double>> psi;
    std::vector<std::vector<double>> zx;
    std::vector<std::vector<double>> zy;
    std::vector<std::vector<double>> u;
    std::vector<std::vector<double>> v;

    SoAQssSolver(int n, double re, int p)
        : grid(n, re),
          order(p),
          z(static_cast<std::size_t>(p) + 1,
            std::vector<double>(static_cast<std::size_t>(n) * n, 0.0)),
          psi(static_cast<std::size_t>(p),
              std::vector<double>(static_cast<std::size_t>(n) * n, 0.0)),
          zx(psi),
          zy(psi),
          u(psi),
          v(psi) {}

    double expand(double& max_poisson_res) {
        const int n = grid.n;
        const double ih = grid.ih;
        const double ih2 = ih * ih;
        const double diff_coef = ih2 / grid.re;
        double highest = 0.0;

        for (int k = 0; k < order; ++k) {
            const std::size_t ks = static_cast<std::size_t>(k);
            grid.solve_poisson(z[ks].data(), psi[ks].data());
            if (k == 0) {
                max_poisson_res = std::max(
                    max_poisson_res,
                    grid.poisson_max_residual(z[0].data(), psi[0].data()));
            }
            const double lid = (k == 0) ? 1.0 : 0.0;
            // Thom vorticity wall boundary conditions.
            for (int a = 1; a < n - 1; ++a) {
                const std::size_t ua = static_cast<std::size_t>(a);
                const std::size_t un = static_cast<std::size_t>(n);
                z[ks][ua] = -2.0 * ih2 * psi[ks][un + ua];
                z[ks][(un - 1) * un + ua] =
                    -2.0 * ih2 * psi[ks][(un - 2) * un + ua] - 2.0 * ih * lid;
                z[ks][ua * un] = -2.0 * ih2 * psi[ks][ua * un + 1];
                z[ks][ua * un + (un - 1)] =
                    -2.0 * ih2 * psi[ks][ua * un + (un - 2)];
            }

            for (int y = 1; y < n - 1; ++y) {
                for (int x = 1; x < n - 1; ++x) {
                    const std::size_t i = static_cast<std::size_t>(y) * n + x;
                    u[ks][i] = (psi[ks][i + n] - psi[ks][i - n]) * (0.5 * ih);
                    v[ks][i] = -(psi[ks][i + 1] - psi[ks][i - 1]) * (0.5 * ih);
                    zx[ks][i] = (z[ks][i + 1] - z[ks][i - 1]) * (0.5 * ih);
                    zy[ks][i] = (z[ks][i + n] - z[ks][i - n]) * (0.5 * ih);

                    double rhs =
                        (z[ks][i + n] + z[ks][i - n] + z[ks][i + 1] + z[ks][i - 1] -
                         4.0 * z[ks][i]) *
                        diff_coef;
                    for (int j = 0; j <= k; ++j) {
                        const std::size_t js = static_cast<std::size_t>(j);
                        const std::size_t kms = static_cast<std::size_t>(k - j);
                        rhs -= u[js][i] * zx[kms][i] + v[js][i] * zy[kms][i];
                    }
                    const double next_coeff = rhs / static_cast<double>(k + 1);
                    if (!std::isfinite(next_coeff)) {
                        throw std::runtime_error("non-finite QSS Taylor coefficient");
                    }
                    z[ks + 1][i] = next_coeff;
                    if (k + 1 == order) {
                        highest = std::max(highest, std::abs(next_coeff));
                    }
                }
            }
        }
        return highest;
    }

    double eval_at(std::size_t idx, double h) const {
        double val = z[static_cast<std::size_t>(order)][idx];
        for (int k = order - 1; k >= 0; --k) {
            val = val * h + z[static_cast<std::size_t>(k)][idx];
        }
        return val;
    }

    void advance(double h) {
        const int n = grid.n;
        for (int y = 1; y < n - 1; ++y) {
            for (int x = 1; x < n - 1; ++x) {
                const std::size_t i = static_cast<std::size_t>(y) * n + x;
                z[0][i] = eval_at(i, h);
            }
        }
    }

    std::vector<double> extract_z0() const { return z[0]; }
};

struct CellJet {
    double z[5]{};
    double psi[4]{};
    double zx[4]{};
    double zy[4]{};
    double u[4]{};
    double v[4]{};
};

struct AoSQssSolver {
    DiscretePoissonSolver grid;
    int order = 3;
    std::vector<CellJet> cells;
    std::vector<double> z_scratch;
    std::vector<double> psi_scratch;

    AoSQssSolver(int n, double re, int p)
        : grid(n, re),
          order(p),
          cells(static_cast<std::size_t>(n) * n),
          z_scratch(static_cast<std::size_t>(n) * n, 0.0),
          psi_scratch(static_cast<std::size_t>(n) * n, 0.0) {}

    double expand(double& max_poisson_res) {
        const int n = grid.n;
        const double ih = grid.ih;
        const double ih2 = ih * ih;
        const double diff_coef = ih2 / grid.re;
        const std::size_t total = static_cast<std::size_t>(n) * n;
        double highest = 0.0;

        for (int k = 0; k < order; ++k) {
            for (std::size_t idx = 0; idx < total; ++idx) {
                z_scratch[idx] = cells[idx].z[k];
            }
            grid.solve_poisson(z_scratch.data(), psi_scratch.data());
            for (std::size_t idx = 0; idx < total; ++idx) {
                cells[idx].psi[k] = psi_scratch[idx];
            }
            if (k == 0) {
                max_poisson_res = std::max(
                    max_poisson_res,
                    grid.poisson_max_residual(z_scratch.data(), psi_scratch.data()));
            }
            const double lid = (k == 0) ? 1.0 : 0.0;
            for (int a = 1; a < n - 1; ++a) {
                const std::size_t ua = static_cast<std::size_t>(a);
                const std::size_t un = static_cast<std::size_t>(n);
                cells[ua].z[k] = -2.0 * ih2 * cells[un + ua].psi[k];
                cells[(un - 1) * un + ua].z[k] =
                    -2.0 * ih2 * cells[(un - 2) * un + ua].psi[k] - 2.0 * ih * lid;
                cells[ua * un].z[k] = -2.0 * ih2 * cells[ua * un + 1].psi[k];
                cells[ua * un + (un - 1)].z[k] =
                    -2.0 * ih2 * cells[ua * un + (un - 2)].psi[k];
            }

            for (int y = 1; y < n - 1; ++y) {
                for (int x = 1; x < n - 1; ++x) {
                    const std::size_t i = static_cast<std::size_t>(y) * n + x;
                    CellJet& c = cells[i];
                    c.u[k] = (cells[i + n].psi[k] - cells[i - n].psi[k]) * (0.5 * ih);
                    c.v[k] = -(cells[i + 1].psi[k] - cells[i - 1].psi[k]) * (0.5 * ih);
                    c.zx[k] = (cells[i + 1].z[k] - cells[i - 1].z[k]) * (0.5 * ih);
                    c.zy[k] = (cells[i + n].z[k] - cells[i - n].z[k]) * (0.5 * ih);

                    double rhs =
                        (cells[i + n].z[k] + cells[i - n].z[k] +
                         cells[i + 1].z[k] + cells[i - 1].z[k] - 4.0 * c.z[k]) *
                        diff_coef;
                    for (int j = 0; j <= k; ++j) {
                        rhs -= c.u[j] * c.zx[k - j] + c.v[j] * c.zy[k - j];
                    }
                    const double next_coeff = rhs / static_cast<double>(k + 1);
                    if (!std::isfinite(next_coeff)) {
                        throw std::runtime_error("non-finite QSS Taylor coefficient");
                    }
                    c.z[k + 1] = next_coeff;
                    if (k + 1 == order) {
                        highest = std::max(highest, std::abs(next_coeff));
                    }
                }
            }
        }
        return highest;
    }

    double eval_at(std::size_t idx, double h) const {
        const CellJet& c = cells[idx];
        double val = c.z[order];
        for (int k = order - 1; k >= 0; --k) {
            val = val * h + c.z[k];
        }
        return val;
    }

    void advance(double h) {
        const int n = grid.n;
        for (int y = 1; y < n - 1; ++y) {
            for (int x = 1; x < n - 1; ++x) {
                const std::size_t i = static_cast<std::size_t>(y) * n + x;
                cells[i].z[0] = eval_at(i, h);
            }
        }
    }

    std::vector<double> extract_z0() const {
        std::vector<double> out(cells.size());
        for (std::size_t idx = 0; idx < cells.size(); ++idx) {
            out[idx] = cells[idx].z[0];
        }
        return out;
    }
};

template <typename Solver>
QssSummary run_qss(int n, double re, int order, double quantum, double t_end,
                   Layout layout, std::vector<double>* out_z = nullptr) {
    Solver solver(n, re, order);
    double now = 0.0;
    std::size_t segments = 0;
    double max_band_defect = 0.0;
    double max_poisson_res = 0.0;

    const auto t0 = std::chrono::steady_clock::now();
    while (now < t_end) {
        const double peak = solver.expand(max_poisson_res);
        const double remaining = t_end - now;
        const double step = peak > 0.0
            ? std::min(remaining, std::pow(quantum / peak, 1.0 / static_cast<double>(order)))
            : remaining;
        if (!(now + step > now)) {
            throw std::runtime_error("QSS time step underflowed machine resolution");
        }
        const double defect = peak * std::pow(step, static_cast<double>(order));
        max_band_defect = std::max(max_band_defect, defect);
        if (defect > quantum * (1.0 + 1.0e-12)) {
            throw std::runtime_error("QSS quantization band exceeded");
        }
        solver.advance(step);
        now = (step == remaining) ? t_end : (now + step);
        ++segments;
    }
    const auto t1 = std::chrono::steady_clock::now();

    const std::vector<double> z_final = solver.extract_z0();
    double peak_vort = 0.0;
    for (int y = 1; y < n - 1; ++y) {
        for (int x = 1; x < n - 1; ++x) {
            peak_vort = std::max(
                peak_vort, std::abs(z_final[static_cast<std::size_t>(y) * n + x]));
        }
    }
    if (out_z != nullptr) {
        *out_z = z_final;
    }

    QssSummary s;
    s.n = n;
    s.order = order;
    s.layout = layout;
    s.re = re;
    s.quantum = quantum;
    s.t_end = t_end;
    s.segments = segments;
    s.max_band_defect = max_band_defect;
    s.peak_vorticity = peak_vort;
    s.max_poisson_residual = max_poisson_res;
    s.wall_s = std::chrono::duration<double>(t1 - t0).count();
    return s;
}

void print_summary(const QssSummary& s) {
    std::cout << std::setprecision(10)
              << "layout=" << (s.layout == Layout::AoS ? "aos" : "soa")
              << " order=" << s.order
              << " n=" << s.n
              << " re=" << s.re
              << " quantum=" << s.quantum
              << " t_end=" << s.t_end
              << " segments=" << s.segments
              << " max_band_defect=" << s.max_band_defect
              << " peak_vorticity=" << s.peak_vorticity
              << " max_poisson_res=" << s.max_poisson_residual
              << " wall_s=" << s.wall_s << '\n';
}

}  // namespace

int main(int argc, char** argv) {
    try {
        Layout layout = Layout::SoA;
        int order = 3;
        int n = 17;
        double re = 100.0;
        double quantum = 1.0e-4;
        double t_end = 0.1;
        bool self_check = false;
        bool bench = false;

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
            } else if (arg == "--order") {
                order = std::stoi(need_val("--order"));
            } else if (arg == "--n") {
                n = std::stoi(need_val("--n"));
            } else if (arg == "--re") {
                re = std::stod(need_val("--re"));
            } else if (arg == "--quantum") {
                quantum = std::stod(need_val("--quantum"));
            } else if (arg == "--t-end") {
                t_end = std::stod(need_val("--t-end"));
            } else if (arg == "--self-check") {
                self_check = true;
            } else if (arg == "--bench") {
                bench = true;
            } else {
                throw std::runtime_error("unknown option: " + arg);
            }
        }

        if (n < 5 || (order != 3 && order != 4) || !(re > 0.0) ||
            !(quantum > 0.0) || !(t_end > 0.0)) {
            throw std::runtime_error("invalid gruppen_qss34 parameters");
        }

        if (self_check) {
            for (int p : {3, 4}) {
                std::vector<double> z_aos;
                std::vector<double> z_soa;
                const auto s_aos = run_qss<AoSQssSolver>(
                    n, re, p, quantum, t_end, Layout::AoS, &z_aos);
                const auto s_soa = run_qss<SoAQssSolver>(
                    n, re, p, quantum, t_end, Layout::SoA, &z_soa);
                double max_diff = 0.0;
                for (int y = 1; y < n - 1; ++y) {
                    for (int x = 1; x < n - 1; ++x) {
                        const std::size_t idx = static_cast<std::size_t>(y) * n + x;
                        max_diff = std::max(max_diff, std::abs(z_aos[idx] - z_soa[idx]));
                    }
                }
                print_summary(s_aos);
                print_summary(s_soa);
                std::cout << "qss" << p << "_aos_soa_max_diff=" << max_diff << '\n';
                if (max_diff > 1.0e-12) {
                    throw std::runtime_error("AoS and SoA QSS solutions diverged");
                }
                if (s_aos.max_poisson_residual > 1.0e-10 ||
                    s_soa.max_poisson_residual > 1.0e-10) {
                    throw std::runtime_error("Poisson residual exceeded tolerance");
                }
            }
            return 0;
        }

        if (bench) {
            print_summary(run_qss<AoSQssSolver>(n, re, order, quantum, t_end, Layout::AoS));
            print_summary(run_qss<SoAQssSolver>(n, re, order, quantum, t_end, Layout::SoA));
            return 0;
        }

        const auto summary = (layout == Layout::AoS)
            ? run_qss<AoSQssSolver>(n, re, order, quantum, t_end, Layout::AoS)
            : run_qss<SoAQssSolver>(n, re, order, quantum, t_end, Layout::SoA);
        print_summary(summary);
        return 0;
    } catch (const std::exception& exc) {
        std::cerr << "gruppen_qss34 error: " << exc.what() << '\n';
        return 1;
    }
}
