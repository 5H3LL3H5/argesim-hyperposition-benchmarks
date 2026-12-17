#include "mac_volume.hpp"
#include "../pressure_mac.hpp"
#include <iostream>

using namespace aufprall::geometry;
constexpr double dx=.125,dt=.03125;
constexpr Grid g{8,5,4,dx};
constexpr Dimensions dims{{8,5,4},{dx,dx,dx}};
Ledger bind(const Faces& s) {return volume_faces(dims,{s[0],s[1],s[2]},dt);}
int main() try {
    Field rho(g.n()),pressure(g.n());
    Faces exact{Field(g.n()),Field(g.n()),Field(g.n())};
    for(std::size_t i=0;i<g.n();++i){
        const auto x=static_cast<int>(i%g.nx),y=static_cast<int>(i/g.nx%g.ny),z=static_cast<int>(i/(g.nx*g.ny));
        rho[i]=x<g.nx/2?998.2:1.204;
        pressure[i]=.25*x-.375*y+.5*z+.125*(x%2)*(y%2);
        exact[0][i]=.125*(y-2);exact[1][i]=.0625*(z-1);exact[2][i]=-.03125*(x-3);
    }
    mean0(pressure);
    Faces star=exact;
    // Manufacture from independent face difference/average; do not rely on the
    // production mobility or pressure-gradient helper as an oracle.
    for(std::size_t i=0;i<g.n();++i)for(int a=0;a<3;++a){
        const auto k=g.neighbor(i,a,1);
        star[a][i]+=2.*dt*(pressure[k]-pressure[i])/(dx*(rho[i]+rho[k]));
    }
    const auto p=project(g,rho,star,dt);
    const auto ledger=bind(p.flux);
    require_fixed_incompressible(ledger,2e-12);
    const auto divergence=div(g,p.flux);
    double flux_error=0,pressure_error=0,relation_error=0;
    for(const auto& f:ledger.faces){
        const auto target=exact[f.axis][f.left]*dt*dx*dx;
        flux_error=std::max(flux_error,std::abs(f.carrier_m3-target));
    }
    for(std::size_t i=0;i<g.n();++i){
        pressure_error=std::max(pressure_error,std::abs(p.p[i]-pressure[i]));
        relation_error=std::max(relation_error,double(std::abs(
           ledger.outward_m3[i]-divergence[i]*dt*dx*dx*dx)));
    }
    if(maxabs(div(g,star))<=.1||maxabs(divergence)>2e-11||flux_error>1e-14||
       pressure_error>2e-8||relation_error>1e-18)
        throw std::runtime_error("projection/manufactured-volume mismatch");
    bool rejected=false;
    try{require_fixed_incompressible(bind(star),2e-12);}catch(const std::domain_error&){rejected=true;}
    if(!rejected)throw std::runtime_error("unprojected faces were accepted");
    auto stale=p.flux;stale[0][0]=star[0][0];
    rejected=false;
    try{require_fixed_incompressible(bind(stale),2e-12);}catch(const std::domain_error&){rejected=true;}
    if(!rejected)throw std::runtime_error("stale face was accepted");
    std::cout<<"M13 PASS: "<<ledger.faces.size()<<" post-projection face integrals, max volume error="
             <<flux_error<<" m3, max divergence="<<maxabs(divergence)
             <<" 1/s, GCL-div mismatch="<<relation_error<<" m3, pressure error="
             <<pressure_error<<" Pa; stale and unprojected faces rejected\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
