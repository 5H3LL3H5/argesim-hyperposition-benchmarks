#pragma once
#include "../wall-pressure/sealed.hpp"
#include <limits>
namespace sealed {
inline V capillary(const Grid& g,const V& rho,const V& alpha,const V& k,double sigma,double dt){
    if(alpha.size()!=g.size()||k.size()!=g.edges.size()||!finite(alpha)||
       !std::isfinite(sigma)||sigma<0||!std::isfinite(dt)||dt<=0)
        throw std::invalid_argument("invalid capillary parameters");
    for(double a:alpha)if(a<0||a>1)throw std::invalid_argument("phase fraction out of bounds");
    const auto b=beta(g,rho);
    V u(k.size());
    for(std::size_t e=0;e<k.size();++e){
        const auto [i,j]=g.edges[e];
        const double da=alpha[j]-alpha[i];
        if(da==0||sigma==0)continue;
        if(!std::isfinite(k[e]))throw std::invalid_argument("unknown curvature at active interface");
        u[e]=dt*b[e]*sigma*k[e]*(da/g.h);
    }
    if(!finite(u))throw std::runtime_error("invalid capillary predictor");
    return u;
}
}
