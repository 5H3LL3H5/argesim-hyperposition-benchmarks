#include "sphere_traction.hpp"
#include <iostream>

using namespace cp2::traction;
namespace {
constexpr Vec center{.437,.512,.387},origin{.1,.2,.3};
constexpr double R=.20,dt=.125;
Stress exact(Vec x){
    const auto a=x-center;
    return {12.+3.*a.x+200.*a.x*a.x*a.x,
           {{Vec{500.*a.x*a.y*a.y*a.y,0,0},Vec{},Vec{}}}};
}
Stress sample(Vec x,double h){
    if(h==0.)return exact(x);
    const std::array<double,3> s{x.x/h,x.y/h,x.z/h};
    std::array<double,3> lo{},f{};
    for(unsigned j=0;j<3;++j){lo[j]=std::floor(s[j]);f[j]=s[j]-lo[j];}
    Stress accum{};
    for(unsigned i=0;i<8;++i){
        Vec q{(lo[0]+(i&1))*h,(lo[1]+((i>>1)&1))*h,(lo[2]+((i>>2)&1))*h};
        const auto w=(i&1?f[0]:1.-f[0])*(i&2?f[1]:1.-f[1])*(i&4?f[2]:1.-f[2]);
        const auto value=exact(q);
        accum.pressure+=w*value.pressure;
        accum.viscous[0].x+=w*value.viscous[0].x;
    }
    return accum;
}
struct W {Vec force,moment;};
W integrate_profile(int n,double h){
    const auto v=integrate(center,R,n,2*n,origin,dt,[&](Vec x,Vec){return sample(x,h);});
    const auto force=v.pressure.force+v.viscous.force;
    const auto torque=v.pressure.torque_about_center+v.viscous.torque_about_center;
    const auto about_origin=torque+cross(center-origin,force);
    if(norm(v.body.angular_about_origin-about_origin*dt)>2e-14)
        throw std::runtime_error("inconsistent angular reference point");
    return {force,about_origin};
}
}
int main()try{
    constexpr double V=4.*std::numbers::pi_v<double>*R*R*R/3.;
    const Vec force{-V*(3.+600.*R*R/5.),0,0};
    const auto m=cross(center-origin,force)+Vec{0,0,-500.*V*3.*std::pow(R,4)/35.};
    double f0=10.,m0=10.;
    for(auto n:{12,24,48,96}){
        const auto w=integrate_profile(n,0.);
        const auto ef=norm(w.force-force),em=norm(w.moment-m);
        if(ef>=f0||em>=m0)throw std::runtime_error("quadrature refinement failure");
        f0=ef;m0=em;
        std::cout<<"surface_points="<<2*n*n<<" force_error_N="<<ef<<" moment_error_Nm="<<em<<'\n';
    }
    const auto hi=integrate_profile(192,0.);
    if(norm(hi.force-force)>1e-5||norm(hi.moment-m)>1e-5)
        throw std::runtime_error("reference quadrature error too large");
    f0=m0=10.;
    for(double h:{.125,.0625,.03125}){
        const auto w=integrate_profile(192,h);
        const auto ef=norm(w.force-hi.force),em=norm(w.moment-hi.moment);
        if(ef>=f0||em>=m0)throw std::runtime_error("interpolation refinement failure");
        f0=ef;m0=em;
        std::cout<<"grid_h_m="<<h<<" interpolation_force_error_N="<<ef<<" interpolation_moment_error_Nm="<<em<<'\n';
    }
    if(norm(cross(center-origin,force))<.01)
        throw std::runtime_error("moment origin negative control unavailable");
    std::cout<<"M43 PASS: separate quadrature/interpolation refinement with force and moment about common origin\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
