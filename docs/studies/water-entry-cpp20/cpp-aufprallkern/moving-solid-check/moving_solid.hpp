#ifndef CP2_MOVING_SOLID_HPP
#define CP2_MOVING_SOLID_HPP

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <limits>
#include <stdexcept>
#include <vector>

namespace cp2::moving {

struct Vec {
    double x{}, y{}, z{};
    constexpr Vec operator+(Vec b) const { return {x + b.x, y + b.y, z + b.z}; }
    constexpr Vec operator-(Vec b) const { return {x - b.x, y - b.y, z - b.z}; }
    constexpr Vec operator-() const { return {-x, -y, -z}; }
    constexpr Vec operator*(double s) const { return {x * s, y * s, z * s}; }
};
inline double magnitude(Vec a) { return std::hypot(a.x, a.y, a.z); }
inline bool finite(Vec a) {
    return std::isfinite(a.x) && std::isfinite(a.y) && std::isfinite(a.z);
}

struct Grid {
    Vec lower{};
    double h{};
    std::size_t nx{}, ny{}, nz{};
    [[nodiscard]] std::size_t ic(std::size_t i, std::size_t j, std::size_t k) const {
        return (k * ny + j) * nx + i;
    }
    [[nodiscard]] std::size_t ix(std::size_t i, std::size_t j, std::size_t k) const {
        return (k * ny + j) * (nx + 1) + i;
    }
    [[nodiscard]] double cell_volume() const { return h*h*h; }
};
struct Sphere { Vec center{}; double radius{}; };

struct Cell { double old_fluid{}, new_fluid{}; };
struct Face {
    std::size_t i{}, j{}, k{};
    double solid{}, fluid{};  // time-integrated signed volumes, positive along +x
    Vec fluid_momentum{};     // manufactured advective transfer (not a traction)
};
struct Ledger {
    std::vector<Cell> cells;
    std::vector<Face> x_faces;
};

inline std::size_t product(std::size_t a, std::size_t b) {
    if (b != 0 && a > std::numeric_limits<std::size_t>::max() / b) {
        throw std::invalid_argument("unrepresentable grid size");
    }
    return a*b;
}

inline void validate_grid(const Grid& g) {
    if (!finite(g.lower) || !std::isfinite(g.h) || g.h <= 0 ||
        g.nx == 0 || g.ny == 0 || g.nz == 0 ||
        g.nx == std::numeric_limits<std::size_t>::max() ||
        !std::isfinite(g.cell_volume()) || g.cell_volume() <= 0) {
        throw std::invalid_argument("invalid Cartesian grid");
    }
    (void)product(product(g.nx + 1, g.ny), g.nz);
}

inline void validate_material(double density, Vec carrier) {
    if (!std::isfinite(density) || density <= 0 || !finite(carrier)) {
        throw std::invalid_argument("invalid manufactured density or carrier");
    }
}

namespace detail {
inline double signed_overlap(double l, double u, double a, double b) {
    // Exact 1D intersection length with sign from interval orientation. This
    // limits the geometry, not an updated fraction; no state is clipped.
    if (l > u) return -signed_overlap(u, l, a, b);
    return std::max(0.0, std::min(u, b) - std::max(l, a));
}

inline bool contained(double c, double r, double length) {
    return std::isfinite(c) && c-r >= 0.0 && c+r <= length;
}
} // namespace detail

// Translation along the x axis, without rotation. In each yz midpoint
// subcolumn, intersect its continuous exact sphere chord with the old/new x
// cell intervals. Independently compute the swept x-face slab at the old pose.
inline Ledger manufacture(const Grid& g, Sphere s, double shift,
                          std::size_t transverse_subdivisions,
                          double density, Vec carrier) {
    validate_grid(g);
    validate_material(density, carrier);
    if (!finite(s.center) || !std::isfinite(s.radius) || s.radius <= 0 ||
        !std::isfinite(shift) || transverse_subdivisions == 0) {
        throw std::invalid_argument("invalid translating sphere or quadrature");
    }
    const auto nn = product(transverse_subdivisions, transverse_subdivisions);
    const double n = static_cast<double>(transverse_subdivisions);
    const Vec c = (s.center - g.lower) * (1.0 / g.h);
    const double radius = s.radius / g.h;
    const double d = shift / g.h;
    if (!std::isfinite(radius) || radius <= 0 || !std::isfinite(d) ||
        !detail::contained(c.x, radius, static_cast<double>(g.nx)) ||
        !detail::contained(c.x+d, radius, static_cast<double>(g.nx)) ||
        !detail::contained(c.y, radius, static_cast<double>(g.ny)) ||
        !detail::contained(c.z, radius, static_cast<double>(g.nz))) {
        throw std::invalid_argument("sphere leaves the closed domain at an endpoint");
    }

    const double volume = g.cell_volume();
    const long double scale =
        static_cast<long double>(volume) / static_cast<long double>(nn);
    Ledger out;
    out.cells.resize(product(product(g.nx, g.ny), g.nz));
    out.x_faces.resize(product(product(g.nx+1, g.ny), g.nz));
    std::vector<long double> old_solid(g.nx), new_solid(g.nx), swept(g.nx+1);
    for (std::size_t k = 0; k < g.nz; ++k) {
        for (std::size_t j = 0; j < g.ny; ++j) {
            std::fill(old_solid.begin(), old_solid.end(), 0.0L);
            std::fill(new_solid.begin(), new_solid.end(), 0.0L);
            std::fill(swept.begin(), swept.end(), 0.0L);
            for (std::size_t v = 0; v < transverse_subdivisions; ++v) {
                const double z = static_cast<double>(k) + (static_cast<double>(v)+0.5)/n - c.z;
                for (std::size_t u = 0; u < transverse_subdivisions; ++u) {
                    const double y = static_cast<double>(j) + (static_cast<double>(u)+0.5)/n - c.y;
                    const double r2 = radius*radius - y*y - z*z;
                    if (r2 <= 0) continue;
                    const double half = std::sqrt(r2);
                    const double left = c.x-half, right = c.x+half;
                    for (std::size_t i = 0; i < g.nx; ++i) {
                        const double x = static_cast<double>(i);
                        old_solid[i] += detail::signed_overlap(x, x+1, left, right);
                        new_solid[i] += detail::signed_overlap(x, x+1, left+d, right+d);
                    }
                    for (std::size_t i = 0; i <= g.nx; ++i) {
                        const double face = static_cast<double>(i);
                        swept[i] += detail::signed_overlap(face-d, face, left, right);
                    }
                }
            }
            for (std::size_t i = 0; i < g.nx; ++i) {
                out.cells[g.ic(i,j,k)] = {
                    static_cast<double>((static_cast<long double>(nn)-old_solid[i])*scale),
                    static_cast<double>((static_cast<long double>(nn)-new_solid[i])*scale)
                };
            }
            for (std::size_t i = 0; i <= g.nx; ++i) {
                const double q_s = static_cast<double>(swept[i]*scale);
                const double q_f = -q_s; // manufactured zero-mixture-volume face flux
                out.x_faces[g.ix(i,j,k)] = {i,j,k,q_s,q_f,carrier*(density*q_f)};
            }
        }
    }
    return out;
}

struct Report {
    double max_local_volume_residual{};
    double max_local_mass_residual{};
    double max_local_momentum_residual{};
    double total_volume_change{};
    std::size_t changing{}, gaining{}, losing{}, changing_partial{};
    std::size_t exposed_from_solid{}, covered_to_solid{};
};

// Audits measured geometry against independently supplied face records.
// Original old/new volumes and fluxes are never overwritten, repaired or clipped.
inline Report audit(const Grid& g, const Ledger& l, double density, Vec carrier) {
    validate_grid(g);
    validate_material(density,carrier);
    const auto nc = product(product(g.nx,g.ny),g.nz);
    const auto nf = product(product(g.nx+1,g.ny),g.nz);
    const double v = g.cell_volume();
    const double eps = 128.0 * std::numeric_limits<double>::epsilon();
    if (l.cells.size() != nc || l.x_faces.size() != nf) {
        throw std::invalid_argument("incomplete cell or face ownership ledger");
    }
    std::vector<const Face*> index(nf,nullptr);
    for (const Face& f : l.x_faces) {
        if (f.i > g.nx || f.j >= g.ny || f.k >= g.nz ||
            !std::isfinite(f.fluid) || !std::isfinite(f.solid) || !finite(f.fluid_momentum)) {
            throw std::invalid_argument("invalid face record");
        }
        auto& current = index[g.ix(f.i,f.j,f.k)];
        if (current != nullptr) throw std::invalid_argument("duplicate x-face owner");
        current = &f;
        const double bound = eps*std::max({v,std::abs(f.solid),std::abs(f.fluid)});
        if (std::abs(f.solid + f.fluid) > bound) {
            throw std::invalid_argument("face volume flux is not complementary");
        }
        if ((f.i == 0 || f.i == g.nx) && (f.solid != 0 || f.fluid != 0)) {
            throw std::invalid_argument("nonzero boundary flux on closed domain");
        }
        const Vec expected = carrier*(density*f.fluid);
        if (!finite(expected) || magnitude(f.fluid_momentum-expected) >
            eps*std::max(density*v, magnitude(expected))) {
            throw std::invalid_argument("inconsistent manufactured face momentum");
        }
    }
    Report out;
    long double total = 0;
    for (std::size_t k=0;k<g.nz;++k) for (std::size_t j=0;j<g.ny;++j) {
        for (std::size_t i=0;i<g.nx;++i) {
            const Cell& c = l.cells[g.ic(i,j,k)];
            if (!std::isfinite(c.old_fluid) || !std::isfinite(c.new_fluid) ||
                c.old_fluid < 0 || c.new_fluid < 0 || c.old_fluid > v || c.new_fluid > v) {
                throw std::invalid_argument("fluid volume outside geometry bounds");
            }
            const auto& left = *index[g.ix(i,j,k)];
            const auto& right = *index[g.ix(i+1,j,k)];
            const double delta = c.new_fluid-c.old_fluid;
            const double residual = delta+right.fluid-left.fluid;
            const double mass = density*c.new_fluid - (density*c.old_fluid
                +density*left.fluid - density*right.fluid);
            const Vec p_new = carrier*(density*c.new_fluid);
            const Vec p_out = carrier*(density*c.old_fluid)+left.fluid_momentum-right.fluid_momentum;
            const Vec p = p_new-p_out;
            const double scale = std::max({v,std::abs(left.fluid),std::abs(right.fluid)});
            if (!std::isfinite(residual) || !std::isfinite(mass) || !finite(p) ||
                std::abs(residual) > eps*scale || std::abs(mass) > 4*eps*density*scale ||
                magnitude(p) > 4*eps*density*scale*std::max(1.0,magnitude(carrier))) {
                throw std::invalid_argument("local geometric conservation residual");
            }
            out.max_local_volume_residual = std::max(out.max_local_volume_residual,std::abs(residual));
            out.max_local_mass_residual = std::max(out.max_local_mass_residual,std::abs(mass));
            out.max_local_momentum_residual = std::max(out.max_local_momentum_residual,magnitude(p));
            const bool changing = std::abs(delta) > eps*v;
            const bool partial = (c.old_fluid > eps*v && c.old_fluid < v-eps*v) ||
                (c.new_fluid > eps*v && c.new_fluid < v-eps*v);
            out.changing += changing;
            out.changing_partial += changing && partial;
            out.gaining += delta > eps*v;
            out.losing += delta < -eps*v;
            out.exposed_from_solid += c.old_fluid == 0 && c.new_fluid > eps*v;
            out.covered_to_solid += c.old_fluid > eps*v && c.new_fluid == 0;
            total += delta;
        }
    }
    out.total_volume_change = static_cast<double>(total);
    if (std::abs(out.total_volume_change) > eps*v*static_cast<double>(nc)) {
        throw std::invalid_argument("closed-domain total fluid volume changed");
    }
    return out;
}

} // namespace cp2::moving

#endif
