#include "axis_transport.hpp"
#include "../pressure_mac.hpp"
#include <iostream>

double admitted_uniform_cfl(std::span<const double> face_velocity,double dt,double dx){
    if(face_velocity.empty()||!std::isfinite(dt)||dt<=0||!std::isfinite(dx)||dx<=0)
        throw std::invalid_argument("invalid uniform transport interface");
    const double u=face_velocity.front();
    for(auto w:face_velocity)
        if(!std::isfinite(w)||w!=u)
            throw std::domain_error("nonuniform projected face velocity requires general conservative VOF");
    const double c=u*dt/dx;
    if(!std::isfinite(c)||std::abs(c)>1.)throw std::domain_error("projected directional CFL outside contract");
    return c;
}
int main() try {
    constexpr int n=16;
    constexpr double dx=1./n,dt=.03125,a=.5,u=.125;
    const Grid m{n,n,n,dx};
    const aufprall::periodic_transport::Grid g{n};
    Field rho(m.n(),1.);
    Faces v{Field(m.n(),u),Field(m.n()),Field(m.n())};
    const auto p=project(m,rho,v,dt);
    const auto c=admitted_uniform_cfl(p.flux[0],dt,dx);
    if(c!=u*dt/dx)throw std::runtime_error("uniform projection changed CFL");
    // Pure planar slab with an oblique, separately tested counterpart.
    std::vector<aufprall::periodic_transport::State> s(g.count());
    for(std::size_t i=0;i<s.size();++i){
        double liquid=g.coord(i)[0]<n/2?1.:0.;
        s[i]={liquid,{u,0,0}};
    }
    const auto q=aufprall::periodic_transport::step_axis(g,s,0,c,1.,1.);
    if(q.cells[m.id(0,0,0)].a!=1-c||q.cells[m.id(n/2,0,0)].a!=c)
        throw std::runtime_error("projection-to-VOF flux handoff");
    // A genuinely divergence-free shear still requires spatially varying transport.
    for(std::size_t i=0;i<m.n();++i)v[0][i]=(g.coord(i)[1]<n/2?a:-a);
    const auto projected=project(m,rho,v,dt);
    if(maxabs(div(m,projected.flux))!=0)throw std::runtime_error("counterexample shear is not solenoidal");
    bool rejected=false;
    try{(void)admitted_uniform_cfl(projected.flux[0],dt,dx);}
    catch(const std::domain_error&){rejected=true;}
    if(!rejected)throw std::runtime_error("unsafe spatially nonuniform input admitted");
    std::cout<<"PASS: post-projection uniform CFL feeds actual VOF sweep; divergence-free nonuniform shear refused. No general coupling claim.\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
