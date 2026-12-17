#include "sphere_traction.hpp"

#include <algorithm>
#include <array>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numbers>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {
using namespace cp2::traction;

constexpr Vec center{1.3, -0.5, 0.9};
constexpr Vec origin{-0.4, 0.7, -0.1};
constexpr double r0 = 0.37;
constexpr double dt = 0.013;
constexpr double pi = std::numbers::pi_v<double>;
constexpr double area = 4.0 * pi * r0 * r0;
constexpr double volume = area * r0 / 3.0;
constexpr Vec g{0.6, -0.25, 1.8}; // prescribed pressure gradient
constexpr Vec omega{0.7, 0.4, -1.1};
constexpr double eta = 0.29;
constexpr double a = 0.8;
constexpr double roundoff = 3e-13;

void check(bool pass, std::string_view what) {
    if (!pass) throw std::runtime_error(std::string(what));
}

void vector_close(Vec actual, Vec wanted, double tol, std::string_view what) {
    if (!(norm(actual - wanted) <= tol)) {
        std::cerr << what << ": actual=[" << actual.x << ',' << actual.y << ',' << actual.z
                  << "] expected=[" << wanted.x << ',' << wanted.y << ',' << wanted.z
                  << "] error=" << norm(actual - wanted) << " tolerance=" << tol << '\n';
        throw std::runtime_error(std::string(what));
    }
}

constexpr Tensor isotropic(double s) { return {Vec{s, 0, 0}, Vec{0, s, 0}, Vec{0, 0, s}}; }

constexpr Tensor swirl_stress(Vec r) {
    const Vec rotation = cross(omega, r);
    // u = a |r|^2 (omega x r); tau = eta (grad u + grad u^T).
    return {(r * rotation.x + rotation * r.x) * (2 * eta * a),
            (r * rotation.y + rotation * r.y) * (2 * eta * a),
            (r * rotation.z + rotation * r.z) * (2 * eta * a)};
}

Result run(std::size_t n, auto sampler, Vec reference = origin, double step = dt) {
    return integrate(center, r0, n, 2*n, reference, step, sampler);
}

void zero_test(std::string_view label, Stress uniform) {
    const Result x = run(12, [=](Vec, Vec) { return uniform; });
    check(std::abs(x.area - area) <= roundoff, "sphere surface area");
    vector_close(x.pressure.force, {}, roundoff, "zero pressure resultant");
    vector_close(x.viscous.force, {}, roundoff, "zero viscous resultant");
    vector_close(x.pressure.torque_about_center, {}, roundoff, "zero pressure torque");
    vector_close(x.viscous.torque_about_center, {}, roundoff, "zero viscous torque");
    vector_close(x.body.linear, {}, roundoff, "zero body impulse");
    vector_close(x.body.angular_about_origin, {}, roundoff, "zero body angular impulse");
    vector_close(x.fluid.linear, {}, roundoff, "zero fluid impulse");
    vector_close(x.fluid.angular_about_origin, {}, roundoff, "zero fluid angular impulse");
    std::cout << label << " PASS\n";
}

double observed_order(double previous, double current) { return std::log2(previous / current); }

void test() {
    zero_test("uniform_pressure", {7.0, {}});
    zero_test("constant_isotropic_viscous_tensor", {0.0, isotropic(2.4)});
    constexpr Tensor shear = {Vec{1, 0.6, -0.2}, Vec{0.6, 2, 0.9}, Vec{-0.2, 0.9, -0.1}};
    double prior_shear = 0.0;
    for (const std::size_t n : {8u, 16u, 32u, 64u, 128u}) {
        const Result x = run(n, [](Vec, Vec) { return Stress{0.0, shear}; });
        vector_close(x.viscous.force, {}, roundoff, "constant symmetric shear zero net force");
        const double inv_n2 = 1.0 / static_cast<double>(n*n);
        const Vec quadrature_oracle = Vec{shear[1].z, -shear[0].z, 0.0} *
            (r0 * area * 0.5 * inv_n2);
        vector_close(x.viscous.torque_about_center, quadrature_oracle, roundoff,
                     "constant shear quadrature error from anisotropic second moments");
        const double error = norm(x.viscous.torque_about_center);
        if (prior_shear > 0) {
            check(std::abs(observed_order(prior_shear, error) - 2.0) < 0.02,
                  "constant symmetric shear torque converges to zero at second order");
        }
        prior_shear = error;
    }
    std::cout << "constant_symmetric_shear_exact_force_zero_analytic_torque_zero PASS"
              << " finest_torque_error=" << prior_shear << '\n';
    const Vec force_ref = g * (-volume);
    const Vec torque_ref = omega * ((16.0*pi/3.0) * eta * a * std::pow(r0, 5));
    std::cout << "pressure_force_oracle " << force_ref.x << ' ' << force_ref.y << ' ' << force_ref.z << '\n';
    std::cout << "viscous_torque_oracle " << torque_ref.x << ' ' << torque_ref.y << ' ' << torque_ref.z << '\n';
    std::cout << "n_mu,n_phi,n_samples,abs_pressure_force_error,order_force,"
                 "abs_viscous_torque_error,order_torque,linear_pair_residual,angular_pair_residual\n";
    double prior_force = 0, prior_torque = 0;
    for (const std::size_t n : {8u, 16u, 32u, 64u, 128u}) {
        const auto mixed = [](Vec point, Vec r) {
            return Stress{3.0 + dot(g, point - center), swirl_stress(r)};
        };
        const Result x = run(n, mixed);
        const Vec force = x.pressure.force + x.viscous.force;
        const Vec torque_c = x.pressure.torque_about_center + x.viscous.torque_about_center;
        const Vec moment_o = torque_c + cross(center - origin, force);
        const double e_f = norm(x.pressure.force - force_ref);
        const double e_t = norm(x.viscous.torque_about_center - torque_ref);
        vector_close(x.pressure.torque_about_center, {}, roundoff, "pressure torque is zero centerwise");
        vector_close(x.viscous.force, {}, roundoff, "odd viscous net force cancels");
        vector_close(x.body.linear, force * dt, roundoff, "body impulse equals numerical force times dt");
        vector_close(x.body.angular_about_origin, moment_o * dt, roundoff, "shifted body angular impulse");
        vector_close(x.fluid.linear, -force * dt, roundoff, "fluid impulse sign");
        vector_close(x.fluid.angular_about_origin, -moment_o * dt, roundoff, "fluid angular impulse sign");
        vector_close(x.body.linear + x.fluid.linear, {}, roundoff, "paired linear balance");
        vector_close(x.body.angular_about_origin + x.fluid.angular_about_origin, {},
                     roundoff, "paired angular balance around common origin");

        const Result pressure_only = run(n, [](Vec point, Vec) {
            return Stress{17.25 + dot(g, point - center), {}};
        });
        vector_close(x.pressure.force, pressure_only.pressure.force, roundoff, "pressure gauge offset");
        const Result viscous_only = run(n, [](Vec, Vec r) { return Stress{0.0, swirl_stress(r)}; });
        vector_close(x.viscous.torque_about_center, viscous_only.viscous.torque_about_center,
                     roundoff, "separated pressure/viscous channels");

        std::cout << n << ',' << 2*n << ',' << 2*n*n << ',' << e_f << ',';
        if (prior_force > 0) std::cout << observed_order(prior_force, e_f);
        std::cout << ',' << e_t << ',';
        if (prior_torque > 0) std::cout << observed_order(prior_torque, e_t);
        std::cout << ',' << norm(x.body.linear + x.fluid.linear) << ','
                  << norm(x.body.angular_about_origin + x.fluid.angular_about_origin) << '\n';
        if (prior_force > 0) {
            check(std::abs(observed_order(prior_force, e_f) - 2.0) < 0.02,
                  "linear pressure force second order");
            check(std::abs(observed_order(prior_torque, e_t) - 2.0) < 0.02,
                  "viscous torque second order");
        }
        prior_force = e_f;
        prior_torque = e_t;
    }
    check(prior_force / norm(force_ref) < 8e-5, "finest pressure force accuracy");
    check(prior_torque / norm(torque_ref) < 8e-5, "finest viscous torque accuracy");
    const auto linear = [](Vec, Vec r) { return Stress{dot(g,r), {}}; };
    const Result at_center = run(32, linear, center);
    const Result elsewhere = run(32, linear);
    vector_close(at_center.body.angular_about_origin, {}, roundoff, "radial pressure center torque");
    vector_close(elsewhere.body.angular_about_origin,
                 cross(center - origin, elsewhere.body.linear), roundoff, "analytic origin shift");
    const Result translated = integrate(center + Vec{2.1, 4.2, -3.1}, r0, 32, 64,
                                        origin + Vec{2.1, 4.2, -3.1}, dt, linear);
    vector_close(elsewhere.body.angular_about_origin, translated.body.angular_about_origin,
                 roundoff, "common-origin translation invariance");

    const Result no_step = run(16, linear, origin, 0.0);
    vector_close(no_step.pressure.force, run(16, linear).pressure.force, roundoff, "zero dt preserves force");
    vector_close(no_step.body.linear, {}, 0.0, "zero dt gives exact zero linear impulse");
    vector_close(no_step.fluid.angular_about_origin, {}, 0.0, "zero dt gives exact zero angular impulse");
    bool rejected = false;
    try {
        (void)run(8, [](Vec, Vec) {
            return Stress{std::numeric_limits<double>::quiet_NaN(), {}};
        });
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    check(rejected, "nonfinite stress rejected");
    rejected = false;
    try {
        (void)integrate(center, 0.0, 8, 16, origin, dt, linear);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    check(rejected, "degenerate sphere rejected");
    std::cout << "ALL analytic sphere traction and impulse controls PASS\n";
}
} // namespace

int main() {
    try {
        std::cout << std::scientific << std::setprecision(10);
        test();
        return EXIT_SUCCESS;
    } catch (const std::exception& e) {
        std::cerr << "FAIL: " << e.what() << '\n';
        return EXIT_FAILURE;
    }
}
