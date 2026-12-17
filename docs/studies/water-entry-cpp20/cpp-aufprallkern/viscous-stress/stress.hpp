#pragma once
#include <array>
#include <cmath>
#include <stdexcept>
#include <utility>

namespace aufprall::viscous {
using V=std::array<double,3>;
using T=std::array<V,3>; // gradient row i: component i, derivative column j
inline T cauchy(T grad,double mu){
    if(!(mu>0.&&std::isfinite(mu)))throw std::invalid_argument("invalid dynamic viscosity");
    T t{};
    for(unsigned i=0;i<3;++i)for(unsigned j=i;j<3;++j) {
        const double x=mu*(grad[i][j]+grad[j][i]);
        if(!std::isfinite(x))throw std::domain_error("nonfinite viscous stress");
        t[i][j]=t[j][i]=x;
    }
    return t;
}
template<class Velocity,class Viscosity>
T midpoint(V x,double h,const Velocity& u,const Viscosity& mu){
    if(!(h>0.&&std::isfinite(h)))throw std::invalid_argument("invalid stress stencil width");
    T g{};
    for(unsigned j=0;j<3;++j){
        auto lo=x,hi=x;lo[j]-=.5*h;hi[j]+=.5*h;
        const auto a=u(lo),b=u(hi);
        for(unsigned i=0;i<3;++i)g[i][j]=(b[i]-a[i])/h;
    }
    return cauchy(g,mu(x));
}
template<class Velocity,class Viscosity>
V divergence(V x,double h,const Velocity& u,const Viscosity& mu){
    if(!(h>0.&&std::isfinite(h)))throw std::invalid_argument("invalid divergence stencil width");
    V out{};
    for(unsigned j=0;j<3;++j){
        auto lo=x,hi=x;lo[j]-=.5*h;hi[j]+=.5*h;
        const auto a=midpoint(lo,h,u,mu),b=midpoint(hi,h,u,mu);
        for(unsigned i=0;i<3;++i)out[i]+=(b[i][j]-a[i][j])/h;
    }
    return out;
}
inline double harmonic_face(double a,double b){
    if(!(a>0.&&std::isfinite(a)&&b>0.&&std::isfinite(b)))throw std::invalid_argument("invalid layer viscosity");
    if(b<a)std::swap(a,b);
    return a*(2./(1.+a/b));
}
}
