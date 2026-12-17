#pragma once
#include "stress.hpp"
namespace tensor {
// Caller-facing binary64 limit. Use the same admission predicate as
// advance(), rather than trusting a nearest-rounded cast of the reciprocal.
inline double usable_dt(L spectral){
    if(!(spectral>0.L&&std::isfinite(spectral)))throw std::invalid_argument("invalid stress spectral bound");
    const L reciprocal=1.L/spectral;
    const L cap=std::min(reciprocal,L(std::numeric_limits<double>::max()));
    double dt=static_cast<double>(cap);
    while(dt>0.&&(L(dt)>cap||L(dt)*spectral>1.L))dt=std::nextafter(dt,0.);
    if(!(dt>0.))throw std::domain_error("no positive representable stress timestep");
    return dt;
}
struct Advance{V u;L before,after,physical_loss,splitting_defect,closure,dt_bound;double dt_usable;};
inline Advance advance(const Tensor& t,const V& u,const V& rho,const V& mu,double dt){
    const auto& g=t.g;
    if(rho.size()!=g.size()||!sealed::finite(rho)||!(std::isfinite(dt)&&dt>0.)||
       *std::min_element(rho.begin(),rho.end())<=0.)throw std::invalid_argument("invalid stress mass");
    auto f=assemble(t,u,mu);
    const L hv=static_cast<L>(g.h)*g.h*g.h;
    std::vector<L> m(u.size()),rowsum(u.size());
    for(std::size_t e=0;e<u.size();++e){
        auto [i,j]=g.edges[e];m[e]=(.5L*rho[i]+.5L*rho[j])*hv;
    }
    t.rows(mu,[&](const std::array<std::size_t,4>& row,L w){
        int n=0;for(auto i:row)if(i!=noface)++n;
        for(auto i:row)if(i!=noface)rowsum[i]+=n*w/m[i];
    });
    const auto spectral=*std::max_element(rowsum.begin(),rowsum.end());
    if(!std::isfinite(spectral)||!(spectral>0.)||!(dt*spectral<=1.L))
        throw std::domain_error("symmetric stress timestep not admitted");
    L old=0.,next=0.,numerical=0.;V v(u.size());
    for(std::size_t i=0;i<v.size();++i){
        const L d=dt*f.force[i]/m[i];v[i]=static_cast<double>(u[i]+d);
        old+=.5L*m[i]*u[i]*u[i];next+=.5L*m[i]*v[i]*v[i];numerical+=.5L*m[i]*d*d;
    }
    L loss=dt*f.dissipation;
    if(!sealed::finite(v)||!std::isfinite(old)||!std::isfinite(next)||!std::isfinite(loss)||!std::isfinite(numerical))
        throw std::runtime_error("nonfinite stress step");
    return {v,old,next,loss,numerical,next-old+loss-numerical,1.L/spectral,usable_dt(spectral)};
}
}
