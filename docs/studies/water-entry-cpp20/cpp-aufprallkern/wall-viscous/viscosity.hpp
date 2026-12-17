#pragma once
#include "../wall-pressure/sealed.hpp"
#include <limits>

namespace wall_viscous {
using sealed::V;
using sealed::Grid;
using L=long double;
using Walls=std::array<bool,6>; // -x,+x,-y,+y,-z,+z: stationary Dirichlet if true
struct Step{V u;L before,after,viscous_loss,time_residual,closure,largest_row_cfl;};
inline Step diffuse(const Grid& g,const V& u,const V& rho,const V& mu,const Walls& wall,double dt){
    if(u.size()!=g.size()||rho.size()!=g.size()||mu.size()!=g.size()||
       !sealed::finite(u)||!sealed::finite(rho)||!sealed::finite(mu)||!(std::isfinite(dt)&&dt>0.))
        throw std::invalid_argument("invalid diffusion input");
    std::vector<L> m(g.size()),net(g.size()),row(g.size());
    const L h=g.h,Vcell=h*h*h;
    L visc=0.,maxc=0.;
    for(std::size_t i=0;i<g.size();++i){
        if(rho[i]<=0.||mu[i]<=0.)throw std::invalid_argument("nonpositive material");
        m[i]=rho[i]*Vcell;
        if(!std::isfinite(m[i])||m[i]<=0.)throw std::invalid_argument("invalid mass");
        int x=int(i%g.n[0]),y=int(i/g.n[0]%g.n[1]),z=int(i/(std::size_t(g.n[0])*g.n[1]));
        const std::array<int,3> loc{x,y,z};
        for(int d=0;d<3;++d)for(int s=0;s<2;++s)if(wall[2*d+s]&&loc[d]==(s?g.n[d]-1:0)){
            const L k=2.L*mu[i]*h;
            row[i]+=k;net[i]-=k*u[i];visc+=k*static_cast<L>(u[i])*u[i];
        }
    }
    for(auto [i,j]:g.edges){
        const L k=(2.L/(1.L/mu[i]+1.L/mu[j]))*h;
        const L delta=static_cast<L>(u[j])-u[i];
        net[i]+=k*delta;net[j]-=k*delta;
        row[i]+=k;row[j]+=k;visc+=k*delta*delta;
    }
    L eb=0.,ea=0.,num=0.;
    V out(u.size());
    for(std::size_t i=0;i<u.size();++i){
        L c=dt*row[i]/m[i];
        if(!(c<=.5L))throw std::domain_error("diffusion step exceeds proven row budget");
        maxc=std::max(maxc,c);
        const L dx=dt*net[i]/m[i],v=u[i]+dx;
        eb+=.5L*m[i]*u[i]*u[i];out[i]=static_cast<double>(v);
        ea+=.5L*m[i]*out[i]*out[i];num+=.5L*m[i]*dx*dx;
    }
    if(!sealed::finite(out)||!std::isfinite(eb)||!std::isfinite(ea)||!std::isfinite(visc)||!std::isfinite(num))
        throw std::domain_error("diffusion energy overflow");
    return {out,eb,ea,dt*visc,num,ea-eb+dt*visc-num,maxc};
}
}
