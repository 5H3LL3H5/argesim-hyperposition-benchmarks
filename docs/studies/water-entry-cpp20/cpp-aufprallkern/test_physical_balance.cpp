#include "physical_balance.hpp"
#include <iostream>
#include <limits>
using namespace aufprall::balance;

int main(){
    std::size_t n=0;
    const auto req=[&](bool v,const char* why){if(!v)throw std::runtime_error(why);++n;};
    const Tolerance t{1.e-12,1.e-12,1.e-12,1.e-12,1.e-12,1.e-12};
    const State a{6,1,{2,0,0},{0,1,0},4,4,0,20,2,-1};
    req(check(a,a,{},t).passed,"rest state");
    State b=a;
    b.body_translation_J+=1; b.gravity_J-=1; b.momentum[2]-=2;
    Exchange g{};g.momentum_in[2]=-2;
    req(check(a,b,g,t).passed,"gravity as potential and external impulse");
    g.exterior_work_in_J=1;
    req(!check(a,b,g,t).passed,"double-counted gravity work");
    b=a;b.fluid_kinetic_J-=1.5;b.body_rotation_J+=.25;b.liquid_air_surface_J+=.5;
    b.wetted_solid_surface_J-=.25;
    Exchange visc{};visc.viscous_loss_J=.75;visc.contact_line_loss_J=.25;
    req(check(a,b,visc,t).passed,"physical losses and surface energy");
    req(!check(a,b,{},t).passed,"missing dissipation");
    visc.contact_line_loss_J=0;
    req(!check(a,b,visc,t).passed,"missing contact-line work");
    b=a;b.water_kg-=1;b.air_kg+=.5;b.fluid_kinetic_J-=.75;b.gravity_J-=.25;
    b.momentum[0]-=.75;b.angular_momentum[1]+=.25;
    Exchange open{-1,.5,{-.75,0,0},{0,.25,0},-1,0,0,0};
    req(check(a,b,open,t).passed,"open energy and phase-specific fluxes");
    open.boundary_energy_in_J=1;
    req(!check(a,b,open,t).passed,"wrong boundary-flux sign");
    open.boundary_energy_in_J=-1;
    b.water_kg-=.01;b.air_kg+=.01;
    auto mass=check(a,b,open,t);
    req(!mass.passed&&mass.water_kg<0&&mass.air_kg>0,"total mass hides phase conversion");
    b=a;b.angular_momentum[2]+=.01;
    req(!check(a,b,{},t).passed,"unbooked angular impulse");
    b=a;b.momentum[1]+=.01;
    req(!check(a,b,{},t).passed,"unbooked impulse");
    b=a;b.gravity_J+=.125;
    req(!check(a,b,{},t).passed&&!check(b,a,{},t).passed,"opposite defects cannot cancel step acceptance");
    auto large=a;large.gravity_J=1.e12;
    b=large;b.fluid_kinetic_J+=.125;
    req(!check(large,b,{},t).passed,"potential datum cannot hide residual");
    b=a;b.body_translation_J+=.5;
    Exchange work{};work.exterior_work_in_J=.5;
    req(check(a,b,work,t).passed,"exterior work");
    const auto rejects=[&](auto fn){try{fn();}catch(const std::invalid_argument&){return true;}return false;};
    visc.viscous_loss_J=-1;
    req(rejects([&]{(void)check(a,a,visc,t);}),"negative dissipation");
    b=a;b.air_kg=-1;
    req(rejects([&]{(void)check(a,b,{},t);}),"negative phase mass");
    b=a;b.gravity_J=std::numeric_limits<double>::quiet_NaN();
    req(rejects([&]{(void)check(a,b,{},t);}),"NaN cannot pass");
    // Band I LB-01, m=2 kg, k=8 N/m, q0=.25 m, v0=0, h=.05 s.
    // Spring impulse is exterior to the moving mass; its energy store belongs
    // to the chosen oscillator system. Check the numerically produced states.
    constexpr double m=2,k=8,h=.05,q=.25;
    auto oscillator=[](double x,double v){
        State s{};
        s.body_translation_J=.5*m*v*v;
        s.other_reversible_J=.5*k*x*x;
        s.momentum={m*v,0,0};
        return s;
    };
    const auto start=oscillator(q,0);
    const auto euler=oscillator(q,-h*k*q/m);
    Exchange e_step{};e_step.momentum_in[0]=-h*k*q;
    const auto er=check(start,euler,e_step,t);
    req(!er.passed&&std::abs(er.mechanical_energy_J-.0025L)<1e-14L,"LB-01 Euler energy gain");
    const double factor=h*h*k/(4*m);
    const auto qm=q*(1-factor)/(1+factor);
    const auto vm=-h*k*q/(m*(1+factor));
    Exchange m_step{};m_step.momentum_in[0]=-.5*h*k*(q+qm);
    req(check(start,oscillator(qm,vm),m_step,t).passed,"LB-01 midpoint quadratic energy");
    std::cout<<"Physical energy, phase mass and momentum: "<<n<<" checks passed\n";
    return 0;
}
