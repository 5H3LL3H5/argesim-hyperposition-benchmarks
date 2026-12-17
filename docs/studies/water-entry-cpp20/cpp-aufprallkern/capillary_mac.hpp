#pragma once
#include "pressure_mac.hpp"

namespace aufprall::capillary {
inline Faces predictor(const Grid& g,const Field& rho,const Field& alpha,
    const Faces& old_velocity,const Faces& curvature,double sigma,double dt) {
    if(g.nx<3||g.ny<3||g.nz<3||!std::isfinite(g.dx)||g.dx<=0||
       !std::isfinite(sigma)||sigma<0||!std::isfinite(dt)||dt<=0)
        throw std::invalid_argument("invalid capillary model parameters");
    if(alpha.size()!=g.n()||!std::ranges::all_of(alpha,[](double f){return std::isfinite(f)&&f>=0&&f<=1;}))
        throw std::invalid_argument("invalid capillary volume fractions");
    auto beta=mobility(g,rho);
    Faces star=old_velocity;
    for(int d=0;d<3;++d) {
        if(curvature[d].size()!=g.n()||star[d].size()!=g.n())
            throw std::invalid_argument("invalid capillary face shape");
        for(std::size_t i=0;i<g.n();++i) {
            if(!std::isfinite(curvature[d][i])||!std::isfinite(star[d][i]))
                throw std::invalid_argument("nonfinite capillary face datum");
            const auto delta=alpha[g.neighbor(i,d,1)]-alpha[i];
            star[d][i] += dt*beta[d][i]*(sigma*curvature[d][i])*(delta/g.dx);
            if(!std::isfinite(star[d][i])) throw std::domain_error("nonfinite capillary predictor");
        }
    }
    return star;
}
}
