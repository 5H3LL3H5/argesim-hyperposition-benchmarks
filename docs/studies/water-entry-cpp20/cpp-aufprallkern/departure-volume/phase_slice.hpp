#pragma once
#include "shear_slices.hpp"
#include "../plic.hpp"

namespace aufprall::departure {
struct Phases {double water,gas,carrier;};

inline long double integrate_halfspace(const plic::detail::Poly& xy,
                                      std::array<long double,3> n,long double t,
                                      long double dz){
    using plic::detail::P;
    using plic::detail::clip;
    using plic::detail::integrate;
    if(n[2]<0){t-=n[2];n[2]=-n[2];} // z reflection on normalized extrusion
    const auto [a,b,d]=n;
    if(d==0.)return dz*integrate(clip(xy,a,b,t),[](P){return 1.L;});
    const auto full=clip(xy,a,b,t-d);
    const auto ramp=clip(clip(xy,a,b,t),-a,-b,d-t);
    return dz*(integrate(full,[](P){return 1.L;})+
               integrate(ramp,[&](P p){return (t-a*p.x-b*p.y)/d;}));
}

inline Phases phases(const Slice& piece,plic::Plane plane){
    if(!plic::detail::valid(plane.n)||!std::isfinite(plane.c))
        throw std::invalid_argument("invalid phase plane");
    const auto carrier=volume(piece.shape);
    if(!(carrier>0.))throw std::invalid_argument("empty phase slice");
    const auto z0=static_cast<long double>(piece.shape.z0)-piece.image[2];
    const auto z1=static_cast<long double>(piece.shape.z1)-piece.image[2];
    if(z0<0.||z1>1.)throw std::invalid_argument("slice outside donor z");
    plic::detail::Poly p;
    for(const auto a:piece.shape.base){
        const auto x=static_cast<long double>(a[0])-piece.image[0];
        const auto y=static_cast<long double>(a[1])-piece.image[1];
        if(!(x>=0.&&x<=1.&&y>=0.&&y<=1.))throw std::invalid_argument("slice outside donor plane");
        p.push_back({x,y});
    }
    const auto dz=z1-z0;
    const auto max=std::max({std::abs(plane.n[0]),std::abs(plane.n[1]),std::abs(plane.n[2])});
    std::array<long double,3> n{};
    for(unsigned j=0;j<3;++j)n[j]=static_cast<long double>(plane.n[j])/max;
    const auto t=static_cast<long double>(plane.c)/max-n[2]*z0;
    n[2]*=dz;
    const auto w=integrate_halfspace(p,n,t,dz);
    for(auto& k:n)k=-k;
    const auto g=integrate_halfspace(p,n,-t,dz);
    const auto tol=256.L*std::numeric_limits<double>::epsilon()*carrier;
    if(!std::isfinite(w)||!std::isfinite(g)||w < -tol||g < -tol||
       w>carrier+tol||g>carrier+tol||std::abs(w+g-carrier)>tol)
        throw std::domain_error("phase quadratures fail carrier closure");
    return {static_cast<double>(w),static_cast<double>(g),carrier};
}
}
