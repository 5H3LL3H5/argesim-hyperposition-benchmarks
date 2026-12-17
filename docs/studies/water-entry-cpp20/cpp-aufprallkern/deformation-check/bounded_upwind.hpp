#pragma once
#include "../transport-3d/axis_transport.hpp"

namespace aufprall::deformation {
using periodic_transport::Grid;
using periodic_transport::State;
using periodic_transport::V;
using Carrier=std::array<std::vector<double>,3>; // signed integrated geometric volumes in unit-cell coordinates
// First-order reference (not geometric VOF). Shared face flux and donor bound,
// for fixed volumes and discrete incompressibility.
inline std::vector<State> update(const Grid& g,std::span<const State> s,const Carrier& c,double rw,double ra){
    if(s.size()!=g.count()||!std::isfinite(rw)||!std::isfinite(ra)||rw<=0||ra<=0)
        throw std::invalid_argument("invalid donor state");
    for(const auto& f:c)if(f.size()!=s.size())throw std::invalid_argument("invalid face array");
    for(const auto& cell:s){
        if(!(cell.a>=0&&cell.a<=1)||!std::ranges::all_of(cell.p,[](double x){return std::isfinite(x);}))
            throw std::invalid_argument("invalid phase or momentum");
    }
    const auto density=[&](double a){return rw*a+ra*(1-a);};
    std::vector<State> out(s.size());
    for(std::size_t i=0;i<s.size();++i){
        double leaving=0,incoming=0,liquid_in=0;
        V incoming_p{};
        for(std::size_t d=0;d<3;++d)for(int side:{-1,1}){
            const auto neighbor=g.neighbor(i,d,side);
            const auto f=side>0?c[d][i]:-c[d][neighbor];
            if(!std::isfinite(f))throw std::invalid_argument("nonfinite carrier flux");
            if(f>=0)leaving+=f;
            else{
                incoming-=f;
                liquid_in-=f*s[neighbor].a;
                // Donor face mass = carrier × donor mixture density. Applied here
                // to donor velocity p/rho; the product simplifies to carrier × p.
                for(std::size_t k=0;k<3;++k)incoming_p[k]-=f*s[neighbor].p[k];
            }
        }
        if(!(leaving<=1.)||std::abs(leaving-incoming)>32*0x1p-52)
            throw std::domain_error("multi-face donor capacity or geometric balance");
        auto& next=out[i];
        next.a=(1.-leaving)*s[i].a+liquid_in;
        if(!(next.a>=0&&next.a<=1))throw std::domain_error("phase bounds, no clipping");
        for(std::size_t k=0;k<3;++k){
            next.p[k]=(1.-leaving)*s[i].p[k]+incoming_p[k];
            if(!std::isfinite(next.p[k]))throw std::domain_error("nonfinite updated momentum");
        }
        if(!std::isfinite(density(next.a)))throw std::domain_error("nonfinite updated density");
    }
    return out;
}
}
