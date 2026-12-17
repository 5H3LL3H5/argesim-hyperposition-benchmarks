#pragma once
#include "pressure_mac.hpp"

// Deterministic subcell quadrature of sphere geometry; this is prescribed
// volume fraction, not evolved VOF. Off-grid center exercises mixed cells.
inline Field sphere_fill(Grid g,double radius,int quad=10) {
    if(quad<1||quad>256||!std::isfinite(radius)||radius<=0) throw std::invalid_argument("invalid droplet fixture");
    Field alpha(g.n());
    const auto rs=radius*radius;
    const std::array<double,3> center{.493,.481,.517};
    for(int z=0;z<g.nz;++z) for(int y=0;y<g.ny;++y) for(int x=0;x<g.nx;++x) {
        const std::array<int,3> coord{x,y,z};
        double near=0,far=0;
        for(std::size_t d=0;d<3;++d){
            const auto lo=g.dx*coord[d]-center[d], hi=g.dx*(coord[d]+1)-center[d];
            const auto a=lo>0?lo:hi<0?-hi:0.;
            const auto b=std::max(std::abs(lo),std::abs(hi));
            near+=a*a;far+=b*b;
        }
        if(near>=rs)continue;
        if(far<=rs){alpha[g.id(x,y,z)]=1;continue;}
        double f=0;
        for(int j=0;j<quad;++j) for(int i=0;i<quad;++i) {
            const double X=g.dx*(x+(i+.5)/quad)-center[0],Y=g.dx*(y+(j+.5)/quad)-center[1];
            const double r=rs-X*X-Y*Y;
            if(r<=0) continue;
            const double h=std::sqrt(r);
            const double lo=g.dx*z-center[2],hi=g.dx*(z+1)-center[2];
            f+=std::max(0.,std::min(h,hi)-std::max(-h,lo))/g.dx;
        }
        alpha[g.id(x,y,z)]=std::clamp(f/(quad*quad),0.,1.); // sampling roundoff only
    }
    return alpha;
}
