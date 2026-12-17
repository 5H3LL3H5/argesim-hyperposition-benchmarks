#include "gather.hpp"
#include <iostream>
#include <cstdlib>
using namespace aufprall::departure;
namespace plic=aufprall::plic;
struct Errors{double velocity,energy,global_energy;};
// Independent postcondition: derive velocity from impulse and compare kinetic
// energy with a prediction from transported mass, not from volume fraction.
static Errors audit(const Gathered& r,V u){
    Errors e{};long double energy0=0.,energy1=0.;
    const auto exact_per_kg=.5*dot(u,u);
    for(const auto& [c,x]:r.receiver_state){
        const auto old=r.donor_state.at(c);
        energy0+=.5L*dot(old.momentum_kg_m_s,old.momentum_kg_m_s)/old.mass_kg;
        const auto measured=.5L*dot(x.momentum_kg_m_s,x.momentum_kg_m_s)/x.mass_kg;
        energy1+=measured;
        e.energy=std::max(e.energy,static_cast<double>(std::abs(measured-x.mass_kg*exact_per_kg)));
        for(unsigned j=0;j<3;++j)e.velocity=std::max(e.velocity,std::abs(x.momentum_kg_m_s[j]/x.mass_kg-u[j]));
    }
    e.global_energy=static_cast<double>(std::abs(energy1-energy0));
    return e;
}
int main(){
    const Cell period{4,1,1};const V u{.125,-.375,.5};
    constexpr double dv=.125,rw=998.2,rg=1.204;
    MixtureInput mix{rw,rg,dv,{}};
    std::map<Cell,plic::Plane> planes;
    std::vector<Route> routes;
    for(int x=0;x<4;++x){
        const Cell c{x,0,0};
        mix.velocity_m_s[c]=u;planes[c]=plic::reconstruct({1,0,0},x<2?1.:0.);
        const Extrusion footprint{{{x-.25,0},{x+.75,0},{x+.75,1},{x-.25,1}},0,1};
        routes.push_back({c,footprint,split_footprint(footprint,period)});
    }
    const auto r=gather(period,planes,routes,&mix);
    const auto e=audit(r,u);
    if(!(e.velocity<2e-15&&e.energy<1e-12&&e.global_energy<1e-11&&
         std::abs(r.receiver_state.at({2,0,0}).rho_kg_m3-(rw*.25+rg*.75))<1e-11))
         return 1;
    auto bad=r;
    // Leave all mass and phase data exactly unchanged, but transport volume-
    // weighted rather than mass-weighted impulse across one density jump.
    auto& p=bad.receiver_state.at({2,0,0}).momentum_kg_m_s;
    for(unsigned j=0;j<3;++j)p[j]=rg*dv*u[j];
    const auto broken=audit(bad,u);
    if(!(broken.velocity>.1&&broken.energy>1.&&broken.global_energy>1.))return 1;
    std::cout<<"M12 PASS: density-step uniform velocity error="<<e.velocity
             <<", kinetic J global defect="<<e.global_energy<<"; wrong impulse caught despite unchanged masses\n";
    return 0;
}
