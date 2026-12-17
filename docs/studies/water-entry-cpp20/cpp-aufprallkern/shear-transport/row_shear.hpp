#pragma once
#include "../transport-3d/axis_transport.hpp"

namespace aufprall::row_shear {
using periodic_transport::Grid;
using periodic_transport::State;
using periodic_transport::V;
// x-directed, exactly line-invariant CFL; it may vary across y and z,
// including changes of sign. Within each grid row the level sets are
// x-normal slabs. This is not a general multidimensional reconstruction.
inline std::vector<State> sweep(const Grid& g,std::span<const State> s,
       std::span<const double> forward_face_cfl,double rw,double ra){
    if(s.size()!=g.count()||forward_face_cfl.size()!=g.count()||
       !std::isfinite(rw)||!std::isfinite(ra)||rw<=0||ra<=0)
        throw std::invalid_argument("invalid shear transport state");
    for(std::size_t i=0;i<s.size();++i){
        const auto c=forward_face_cfl[i],a=s[i].a;
        if(!std::isfinite(c)||std::abs(c)>1||
           c!=forward_face_cfl[g.neighbor(i,0,-1)])
            throw std::domain_error("nonuniform longitudinal face CFL or invalid magnitude");
        if(!(a>=0&&a<=1)||!std::ranges::all_of(s[i].p,[](double p){return std::isfinite(p);}))
            throw std::invalid_argument("invalid donor state");
    }
    const auto mass=[&](double a){return rw*a+ra*(1-a);};
    std::vector<double> out(s.size());
    std::vector<V> out_p(s.size());
    for(std::size_t i=0;i<s.size();++i){
        const double c=forward_face_cfl[i],a=s[i].a;
        if(c==0)continue;
        const double carrier=std::abs(c);
        double liquid=carrier*a;
        if(a>0&&a<1){
            const auto left=s[g.neighbor(i,0,-1)].a,right=s[g.neighbor(i,0,1)].a;
            if(!((left==0&&right==1)||(left==1&&right==0)))
                throw std::domain_error("unresolved mixed donor in one-dimensional row");
            const auto orientation=left==1?1.:-1.;
            liquid=std::abs(plic::donor_flux({orientation,0,0},a,0,c));
        }
        out[i]=liquid;
        const auto fraction=(rw*liquid+ra*(carrier-liquid))/mass(a);
        for(std::size_t d=0;d<3;++d)out_p[i][d]=s[i].p[d]*fraction;
    }
    std::vector<State> t(s.begin(),s.end());
    for(std::size_t i=0;i<s.size();++i){
        const double c=forward_face_cfl[i];
        if(c==0)continue;
        const auto donor=g.neighbor(i,0,c>0?-1:1);
        t[i].a=(s[i].a-out[i])+out[donor];
        if(!(t[i].a>=0&&t[i].a<=1))
            throw std::domain_error("shear phase bound violated; no state clipping");
        for(std::size_t d=0;d<3;++d){
            t[i].p[d]=(s[i].p[d]-out_p[i][d])+out_p[donor][d];
            if(!std::isfinite(t[i].p[d]))throw std::domain_error("invalid transported momentum");
        }
    }
    return t;
}
}
