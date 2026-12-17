#include "rigid_sphere.hpp"
#include <algorithm>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <string>
#include <string_view>

using namespace aufprall;
static int checks=0;
static void check(bool truth,std::string_view message){
    ++checks; if(!truth)throw std::runtime_error(std::string(message));
}

int main() {
    Sphere b{.2,.03,{0,0,0},{.4,-.1,.2},{0,0,0}};
    const auto dv0=b.velocity;
    const auto x=contact_impulse(b,{0,.02,0},{.01,0,0});
    for(std::size_t k=0;k<3;++k) {
        check(std::abs(x.body[k]+x.fluid[k])<1e-14,"action/reaction");
        check(std::abs(x.body_torque[k]+x.fluid_torque_about_centre[k])<1e-14,"angular ledger about same origin");
        check(std::abs(b.mass*(b.velocity[k]-dv0[k])-x.body[k])<1e-14,"translation impulse");
        check(std::abs(b.inertia()*b.omega[k]-x.body_torque[k])<1e-14,"angular impulse");
    }
    const double period=2*std::numbers::pi/std::abs(b.omega[2]);
    advance_pose(b,period/2);
    check(std::abs(b.orientation[0])<1e-14&&std::abs(std::abs(b.orientation[3])-1.)<1e-14,"half revolution");
    bool badtime=false;
    try{advance_pose(b,-1);}catch(const std::invalid_argument&){badtime=true;}
    check(badtime,"reject negative time");

    // Reduced hydrostatic check: flat undeformed interface; no dynamic drag.
    constexpr double D=.0572,R=D/2,uw=1.72,g=9.80665,rw=998.2,ra=1.204,rs=1740.,pi=std::numbers::pi;
    constexpr double V=4*pi*R*R*R/3,m=rs*V,k=(rw-ra)*g,W=(rs-ra)*V*g;
    const auto acceleration=[=](double h){
        const double a=std::clamp(h,0.,D);
        return (W-k*pi*a*a*(R-a/3))/m;
    };
    const auto potential=[=](double h){
        const double a=std::clamp(h,0.,D);
        return -W*h+k*(pi*(R*a*a*a/3-a*a*a*a/12)+V*std::max(h-D,0.));
    };
    double h=-D/4,u=std::sqrt(uw*uw+2*W*h/m);
    const double E0=.5*m*u*u+potential(h);
    constexpr double dt=1.e-5;
    double contact=-1.,fully=-1.,uc=0.,drift=0.;
    std::ofstream out("hydrostatik_cpp.csv");if(!out)throw std::runtime_error("cannot open CSV");
    out<<"time_from_initial_s,bottom_depth_m,speed_m_s,energy_J\n"<<std::setprecision(15);
    for(int i=1;i<=10000;++i){
        const double oldh=h,oldu=u;
        u+=.5*dt*acceleration(h);h+=dt*u;u+=.5*dt*acceleration(h);
        if(contact<0 && oldh<0&&h>=0){const double f=(0-oldh)/(h-oldh);contact=(i-1+f)*dt;uc=oldu+f*(u-oldu);}
        if(fully<0&&oldh<D&&h>=D)fully=(i-1+(D-oldh)/(h-oldh))*dt;
        const double E=.5*m*u*u+potential(h);
        drift=std::max(drift,std::abs((E-E0)/E0));
        if(i%20==0)out<<i*dt<<','<<h<<','<<u<<','<<E<<'\n';
    }
    check(contact>0&&fully>contact,"ordered geometry events");
    check(std::abs(uc-uw)<2e-8,"known first contact speed");
    check(std::abs((fully-contact)*1000-30.973908456)<.00001,"hydrostatic quadrature cross-check");
    check(drift<1e-7,"hydrostatic energy balance");
    std::cout<<std::setprecision(12)<<"contact_m_s="<<uc<<" full_immersion_relative_ms="<<(fully-contact)*1000
             <<" max_rel_energy_drift="<<drift<<"\nPASS: "<<checks<<" assertions\n";
    return 0;
}
