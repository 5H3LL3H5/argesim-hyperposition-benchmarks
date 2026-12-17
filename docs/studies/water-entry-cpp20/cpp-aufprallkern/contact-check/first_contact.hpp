#pragma once
#include <cmath>
#include <optional>
#include <stdexcept>

namespace water_entry {
using real = long double;  // SI; z positive upwards; time relative to analytic launch.
enum class kind { no_contact, entering, entering_from_rest, grazing, already_immersed, latched };
struct hit { real time_s, normal_velocity_m_s; };
struct result { kind status; std::optional<hit> event; };

// Sphere and infinite horizontal plane before any liquid response. Positive normal
// velocity separates; g>=0 is the magnitude of the downward normal acceleration.
struct flight {
    real centre_z_m, radius_m, plane_z_m, vz_m_s, g_m_s2;
};

class first_contact {
    result prediction_;
    real last_t_{0};
    bool terminal_{false};

    static result predict(const flight& f) {
        const auto [z, r, plane, v, g] = f;
        if (!std::isfinite(z) || !std::isfinite(r) || !std::isfinite(plane) ||
            !std::isfinite(v) || !std::isfinite(g) || r <= 0 || g < 0)
            throw std::invalid_argument("invalid flight; expected SI, R>0, g>=0");
        const real d = (z - plane) - r;
        if (!std::isfinite(d)) throw std::overflow_error("unrepresentable initial gap");
        if (d < 0) return {kind::already_immersed, {}}; // cannot infer first touch
        if (d == 0 && v < 0) return {kind::entering, hit{0,v}};
        if (d == 0 && v == 0) {
            // g>0: zero-speed contact followed immediately by entry, not a skim.
            return {g > 0 ? kind::entering_from_rest : kind::grazing, hit{0,0}};
        }
        real t{}, speed{};
        if (g == 0) {
            if (v >= 0) return {kind::no_contact, {}};
            speed = -v; t = d/speed;
        } else {
            // d+v*t-g*t^2/2=0: select descending root, not root at takeoff.
            speed = std::sqrt(std::fma(2*g,d,v*v));
            t = v > 0 ? v/g + speed/g : d/(speed/2 - v/2);  // no cancellation
        }
        if (!std::isfinite(speed) || !std::isfinite(t) || t <= 0)
            throw std::overflow_error("contact outside representable positive time/speed");
        return {kind::entering, hit{t,-speed}};
    }
public:
    explicit first_contact(const flight& f) : prediction_(predict(f)) {}

    // Accepted, chronological sampling endpoints. After loss/retry at the same
    // endpoint no duplicate notification. Save first nontrivial return in caller.
    result advance_to(real t) {
        if (!std::isfinite(t) || t < last_t_)
            throw std::invalid_argument("end time must be finite and nondecreasing");
        last_t_ = t;
        if (terminal_) return {kind::latched, {}};
        if (prediction_.status == kind::already_immersed) {
            terminal_ = true;
            return prediction_;
        }
        if (!prediction_.event || prediction_.event->time_s > t)
            return {kind::no_contact, {}};
        terminal_ = true;
        return prediction_;
    }
};
}
