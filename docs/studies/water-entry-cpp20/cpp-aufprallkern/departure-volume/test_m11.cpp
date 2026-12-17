#include "gather.hpp"
#include <iostream>
#include <cstdlib>

using namespace aufprall::departure;
namespace plic=aufprall::plic;
void close(double a,double b){if(std::abs(a-b)>2e-13*std::max(1.,std::abs(b)))std::exit(1);}
int main(){
    const Cell period{4,1,1};
    const std::array<double,4> f{0.,.25,.875,1.};
    const std::array<V,4> u{{{1,-2,.25},{-2,3,.125},{.5,-1,1},{4,0,-2}}};
    constexpr double dv=.125,rw=998.2,rg=1.204;
    MixtureInput mix{rw,rg,dv,{}};
    std::map<Cell,plic::Plane> planes;
    std::vector<Route> routes;
    for(int x=0;x<4;++x){
        const Cell c{x,0,0};
        mix.velocity_m_s[c]=u[x];planes[c]=plic::reconstruct({1,0,0},f[x]);
        const Extrusion footprint{{{x-.25,0},{x+.75,0},{x+.75,1},{x-.25,1}},0,1};
        routes.push_back({c,footprint,split_footprint(footprint,period)});
    }
    const auto result=gather(period,planes,routes,&mix);
    V p0{},p1{};
    const auto mass=[](double w,double total){return dv*(rw*w+rg*(total-w));};
    for(int x=0;x<4;++x){
        const auto prev=(x+3)%4;
        const Cell c{x,0,0};
        const auto donor=result.donor_state.at(c),receiver=result.receiver_state.at(c);
        const auto ml=mass(std::max(0.,f[prev]-.75),.25);
        const auto mr=mass(std::min(.75,f[x]),.75);
        close(donor.rho_kg_m3,mass(f[x],1.)/dv);
        close(receiver.rho_kg_m3,(ml+mr)/dv);
        close(receiver.mass_kg,ml+mr);
        for(unsigned j=0;j<3;++j){
            close(receiver.momentum_kg_m_s[j],ml*u[prev][j]+mr*u[x][j]);
            p0[j]+=donor.momentum_kg_m_s[j];
            p1[j]+=receiver.momentum_kg_m_s[j];
        }
    }
    for(unsigned j=0;j<3;++j)close(p0[j],p1[j]);
    bool bad=false;mix.velocity_m_s.begin()->second[0]=INFINITY;
    try{(void)gather(period,planes,routes,&mix);}catch(const std::invalid_argument&){bad=true;}
    if(!bad)return 1;
    std::cout<<"M11 PASS: four donor/receiver SI masses and densities, each impulse component, total impulse, nonfinite-velocity rejection\n";
    return 0;
}
