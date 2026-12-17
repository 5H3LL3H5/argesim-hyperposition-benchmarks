#ifndef CP2_SPHERE_TRACTION_HPP
#define CP2_SPHERE_TRACTION_HPP

#include <array>
#include <cmath>
#include <cstddef>
#include <numbers>
#include <stdexcept>

namespace cp2::traction {

struct Vec {
    double x{}, y{}, z{};
    constexpr Vec operator+(Vec b) const { return {x + b.x, y + b.y, z + b.z}; }
    constexpr Vec operator-(Vec b) const { return {x - b.x, y - b.y, z - b.z}; }
    constexpr Vec operator-() const { return {-x, -y, -z}; }
    constexpr Vec operator*(double s) const { return {x * s, y * s, z * s}; }
};
constexpr double dot(Vec a, Vec b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
constexpr Vec cross(Vec a, Vec b) {
    return {a.y*b.z - a.z*b.y, a.z*b.x - a.x*b.z, a.x*b.y - a.y*b.x};
}
inline double norm(Vec a) { return std::hypot(a.x, a.y, a.z); }
inline bool finite(Vec a) {
    return std::isfinite(a.x) && std::isfinite(a.y) && std::isfinite(a.z);
}

using Tensor = std::array<Vec, 3>; // rows
constexpr Vec matvec(Tensor a, Vec n) { return {dot(a[0], n), dot(a[1], n), dot(a[2], n)}; }

struct Stress {
    double pressure{};
    Tensor viscous{};
};

struct Wrench {
    Vec force{};
    Vec torque_about_center{};
};
struct Impulse {
    Vec linear{};
    Vec angular_about_origin{};
};
struct Result {
    double area{};
    Wrench pressure{};
    Wrench viscous{};
    Impulse body{};
    Impulse fluid{};
};

namespace detail {
template<class T> struct CompensatedSum {
    T sum{}, correction{};
    void add(T x) {
        const T adjusted = x - correction;
        const T next = sum + adjusted;
        correction = (next - sum) - adjusted;
        sum = next;
    }
};
} // namespace detail

// sample(position, displacement_from_center) returns prescribed physical stress.
// Body normal points out of the solid into the fluid; the fluid-volume normal
// at the same interface is its negative. Both angular impulses use one origin.
template<class Sampler>
Result integrate(Vec center, double radius, std::size_t n_mu, std::size_t n_phi,
                 Vec origin, double dt, Sampler sample) {
    if (!finite(center) || !finite(origin) || !std::isfinite(radius) || radius <= 0 ||
        n_mu < 2 || n_phi < 3 || !std::isfinite(dt) || dt < 0) {
        throw std::invalid_argument("invalid sphere, quadrature or time increment");
    }
    const double d_mu = 2.0 / static_cast<double>(n_mu);
    const double d_phi = 2.0 * std::numbers::pi_v<double> / static_cast<double>(n_phi);
    const double weight = radius * radius * d_mu * d_phi;
    const Vec arm_center = center - origin;
    if (!std::isfinite(weight) || weight <= 0 || !finite(arm_center)) {
        throw std::overflow_error("unrepresentable area weight or origin offset");
    }
    detail::CompensatedSum<double> area;
    detail::CompensatedSum<Vec> fp, fv, tp, tv, jb, jf, lb, lf;
    for (std::size_t i = 0; i < n_mu; ++i) {
        const double mu = -1.0 + (static_cast<double>(i) + 0.5) * d_mu;
        const double sine = std::sqrt((1.0 - mu) * (1.0 + mu));
        for (std::size_t j = 0; j < n_phi; ++j) {
            const double phi = (static_cast<double>(j) + 0.5) * d_phi;
            const Vec n{sine * std::cos(phi), sine * std::sin(phi), mu};
            const Vec r = n * radius;
            const Vec position = center + r;
            const Vec arm = arm_center + r;
            if (!finite(position) || !finite(arm)) {
                throw std::overflow_error("unrepresentable sample position or lever arm");
            }
            const Stress stress = sample(position, r);
            if (!std::isfinite(stress.pressure) || !finite(stress.viscous[0]) ||
                !finite(stress.viscous[1]) || !finite(stress.viscous[2])) {
                throw std::invalid_argument("nonfinite stress sample");
            }
            const Vec pressure_piece = n * (-stress.pressure * weight);
            const Vec viscous_piece = matvec(stress.viscous, n) * weight;
            const Vec tm_pressure = cross(r, pressure_piece);
            const Vec tm_viscous = cross(r, viscous_piece);
            const Vec body_piece = (pressure_piece + viscous_piece) * dt;
            const Vec fluid_normal = -n;
            const Vec fluid_piece =
                (fluid_normal * (-stress.pressure * weight) +
                 matvec(stress.viscous, fluid_normal) * weight) * dt;
            const Vec body_angular = cross(arm, body_piece);
            const Vec fluid_angular = cross(arm, fluid_piece);
            if (!finite(pressure_piece) || !finite(viscous_piece) ||
                !finite(tm_pressure) || !finite(tm_viscous) ||
                !finite(body_piece) || !finite(fluid_piece) ||
                !finite(body_angular) || !finite(fluid_angular)) {
                throw std::overflow_error("unrepresentable traction or impulse increment");
            }
            area.add(weight);
            fp.add(pressure_piece);
            fv.add(viscous_piece);
            tp.add(tm_pressure);
            tv.add(tm_viscous);
            jb.add(body_piece);
            jf.add(fluid_piece);
            lb.add(body_angular);
            lf.add(fluid_angular);
        }
    }
    if (!std::isfinite(area.sum) || !finite(fp.sum) || !finite(fv.sum) ||
        !finite(tp.sum) || !finite(tv.sum) || !finite(jb.sum) || !finite(jf.sum) ||
        !finite(lb.sum) || !finite(lf.sum)) {
        throw std::overflow_error("unrepresentable integrated result");
    }
    return {area.sum, {fp.sum, tp.sum}, {fv.sum, tv.sum}, {jb.sum, lb.sum}, {jf.sum, lf.sum}};
}

} // namespace cp2::traction

#endif
