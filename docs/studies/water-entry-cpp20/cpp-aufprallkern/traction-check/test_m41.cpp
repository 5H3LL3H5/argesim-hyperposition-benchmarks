#include "sphere_traction.hpp"
#include <vector>
#include <algorithm>
#include <iomanip>
#include <iostream>

using namespace cp2::traction;
namespace {
constexpr double grav=9.81,rw=998.2,ra=1.204;
struct Hydrostatic {
    int cells;double dz;std::vector<double> p;
    Hydrostatic(int n,double offset=0.):cells(n),dz(1./n),p(n+1){
        // Staggered hydrostatic finite-volume solve: fixed pressure at top,
        // per-cell gravity force balanced by the face pressure difference.
        p.back()=offset;
        for(int k=n;k-->0;)p[k]=p[k+1]+grav*dz*(k<n/2?rw:ra);
    }
    double at(double z)const{
        if(z<0.||z>1.)throw std::invalid_argument("out of pressure column");
        const int i=std::min(static_cast<int>(z/dz),cells-1);
        return std::lerp(p[i],p[i+1],std::clamp(z/dz-i,0.,1.));
    }
};
}
int main()try{
    constexpr double r=.13,vol=4.*std::numbers::pi_v<double>*r*r*r/3.;
    for(double center:{.25,.44,.5,.56,.75}){
        const auto cap=std::clamp(.5-(center-r),0.,2*r);
        const auto water=cap==2*r?vol:std::numbers::pi_v<double>*cap*cap*(r-cap/3.);
        const auto air=vol-water;
        const double ref=grav*(rw*water+ra*air);
        double errors[3]{};
        unsigned ntest=0;
        for(int n:{64,128,256}){
            const auto m=128<<(ntest);
            const Hydrostatic h(n);
            const auto result=integrate({.5,.5,center},r,m,80,{.12,.21,.33},.01,
                [&](Vec a,Vec){return Stress{h.at(a.z),{}};});
            const double tolerance=ref*2e-4;
            if(norm(result.pressure.force-Vec{0,0,ref})>tolerance||
               norm(result.viscous.force)>1e-14)
                throw std::runtime_error("analytic buoyancy reference mismatch");
            errors[ntest++]=std::abs(result.pressure.force.z-ref)/ref;
        }
        if(errors[2]>errors[0]||errors[2]>1e-5)throw std::runtime_error("buoyancy quadrature did not refine");
        if(center==.75&&!(ref>.1))throw std::runtime_error("air displacement control unavailable");
        std::cout<<std::setprecision(9)<<"center_z_m="<<center<<" water_kg="<<rw*water<<" air_kg="<<ra*air
                 <<" Archimedes_N="<<ref<<" relative_errors="<<errors[0]<<","<<errors[1]<<","<<errors[2]<<'\n';
    }
    std::cout<<"M41 PASS: hydrostatic FV pressure field and analytic air/water displacement; fully wet, partially wet and air-only\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
