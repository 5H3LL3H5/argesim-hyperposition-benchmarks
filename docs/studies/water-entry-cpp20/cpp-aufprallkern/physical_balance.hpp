#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>

namespace aufprall::balance {
using Vec=std::array<double,3>;
struct State {
    double water_kg, air_kg;                          // fluid masses in control volume
    Vec momentum, angular_momentum;                   // fluid + rigid body, about fixed origin
    double fluid_kinetic_J, body_translation_J, body_rotation_J;
    double gravity_J, liquid_air_surface_J, wetted_solid_surface_J;
    double other_reversible_J=0.;                     // e.g. spring in a qualification case
};
struct Exchange {
    double water_in_kg, air_in_kg;                     // signed net through exterior boundary
    Vec momentum_in, angular_momentum_in;             // signed external force + advective impulses
    double boundary_energy_in_J;                      // advected mechanical energy including gravity
    double exterior_work_in_J;                        // boundary traction, actuator, omitted body forces
    double viscous_loss_J, contact_line_loss_J;        // independently computed, never energy residual
};
struct Tolerance {
    double water_kg,air_kg,momentum,angular_momentum,energy_J;
    double relative;  // applied to the size of increments, not to an arbitrary total energy offset
};
struct Residual {
    long double water_kg,air_kg;
    std::array<long double,3> momentum,angular_momentum;
    long double mechanical_energy_J;
    bool passed;
};
namespace detail {
template<class T> void finite(T x) {
    if(!std::isfinite(x)) throw std::invalid_argument("nonfinite physical balance datum");
}
inline void nonnegative(double x) {
    finite(x);
    if(x<0) throw std::invalid_argument("negative mass, kinetic energy, capacity or physical loss");
}
inline void verify(const State& s) {
    for(double x:{s.water_kg,s.air_kg,s.fluid_kinetic_J,s.body_translation_J,s.body_rotation_J,s.liquid_air_surface_J})
        nonnegative(x);
    // Potentials may be negative depending on datum / eliminated solid-gas surface reference.
    finite(s.gravity_J);finite(s.wetted_solid_surface_J);finite(s.other_reversible_J);
    for(double x:s.momentum)finite(x);
    for(double x:s.angular_momentum)finite(x);
}
inline long double diff(double a,double b){return static_cast<long double>(b)-a;}
}
inline Residual check(const State& a,const State& b,const Exchange& ex,const Tolerance& t){
    detail::verify(a);detail::verify(b);
    for(double x:{t.water_kg,t.air_kg,t.momentum,t.angular_momentum,t.energy_J,t.relative,
                  ex.viscous_loss_J,ex.contact_line_loss_J}) detail::nonnegative(x);
    for(double x:{ex.water_in_kg,ex.air_in_kg,ex.boundary_energy_in_J,ex.exterior_work_in_J}) detail::finite(x);
    auto pass=[&](long double r,double abs,long double scale){
        detail::finite(r);detail::finite(scale);
        const long double bound=abs+static_cast<long double>(t.relative)*scale;
        detail::finite(bound);
        return std::abs(r)<=bound;
    };
    Residual out{};
    const auto scalar=[&](double initial,double final,double incoming,double abs,long double& r){
        detail::finite(incoming);
        auto d=detail::diff(initial,final);
        r=d-incoming;
        return pass(r,abs,std::max(std::abs(d),std::abs(static_cast<long double>(incoming))));
    };
    const bool wm=scalar(a.water_kg,b.water_kg,ex.water_in_kg,t.water_kg,out.water_kg);
    const bool am=scalar(a.air_kg,b.air_kg,ex.air_in_kg,t.air_kg,out.air_kg);
    bool ok=wm&&am;
    for(std::size_t j=0;j<3;++j) {
        const bool pm=scalar(a.momentum[j],b.momentum[j],ex.momentum_in[j],t.momentum,out.momentum[j]);
        const bool lm=scalar(a.angular_momentum[j],b.angular_momentum[j],ex.angular_momentum_in[j],t.angular_momentum,out.angular_momentum[j]);
        ok=ok&&pm&&lm;
    }
    const std::array<long double,7> storage{
        detail::diff(a.fluid_kinetic_J,b.fluid_kinetic_J),
        detail::diff(a.body_translation_J,b.body_translation_J),
        detail::diff(a.body_rotation_J,b.body_rotation_J),
        detail::diff(a.gravity_J,b.gravity_J),
        detail::diff(a.liquid_air_surface_J,b.liquid_air_surface_J),
        detail::diff(a.wetted_solid_surface_J,b.wetted_solid_surface_J),
        detail::diff(a.other_reversible_J,b.other_reversible_J)};
    const std::array<long double,4> transfers{-static_cast<long double>(ex.boundary_energy_in_J),
         -static_cast<long double>(ex.exterior_work_in_J),ex.viscous_loss_J,ex.contact_line_loss_J};
    long double r=0,scale=0;
    for(auto x:storage){r+=x;scale+=std::abs(x);}
    for(auto x:transfers){r+=x;scale+=std::abs(x);}
    out.mechanical_energy_J=r;
    const bool en=pass(r,t.energy_J,scale);
    out.passed=ok&&en;
    return out;
}
}
