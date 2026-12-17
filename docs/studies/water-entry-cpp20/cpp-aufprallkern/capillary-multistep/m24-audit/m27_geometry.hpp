#pragma once
#include "../../pressure_mac.hpp"

namespace m27_geometry {
inline constexpr double R=.20;
inline Field ellipsoid(const Grid& g,double e,int q){
    const double r_z=R*(1.+e),r_x=R/std::sqrt(1.+e);
    Field f(g.n());
    for(int k=0;k<g.nz;++k)for(int j=0;j<g.ny;++j)for(int i=0;i<g.nx;++i){
        long double piece=0.;
        for(int v=0;v<q;++v)for(int u=0;u<q;++u){
            const auto x=((i+(u+.5)/q)*g.dx-.493)/r_x;
            const auto y=((j+(v+.5)/q)*g.dx-.481)/r_x;
            const auto v2=1.-x*x-y*y;
            if(v2<=0.)continue;
            const auto hi=.517+r_z*std::sqrt(v2),lo=.517-r_z*std::sqrt(v2);
            const auto a=k*g.dx,b=a+g.dx;
            if(lo<=a&&hi>=b)piece+=1.L;
            else if(hi>a&&lo<b)piece+=(std::min(b,hi)-std::max(a,lo))/g.dx;
        }
        const auto value=piece/(q*q);
        if(value<0.||value>1.)throw std::runtime_error("invalid ellipsoid start without clipping");
        f[g.id(i,j,k)]=static_cast<double>(value);
    }
    return f;
}
inline double q2(const Grid& g,const Field& a){
    long double s=0.,r=0.;
    for(std::size_t i=0;i<a.size();++i){
        const auto x=((i%g.nx)+.5)*g.dx-.493,y=((i/g.nx%g.ny)+.5)*g.dx-.481,
                   z=((i/(g.nx*g.ny))+.5)*g.dx-.517;
        s+=a[i]*(2*z*z-x*x-y*y);
        r+=a[i]*(z*z+x*x+y*y);
    }
    if(!(r>0.))throw std::runtime_error("undefined quadrupole");
    return static_cast<double>(s/r);
}
}
