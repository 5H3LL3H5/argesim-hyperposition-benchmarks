#pragma once
#include "../plic_normals.hpp"
#include <numbers>

namespace aufprall::plic {
struct GeometrySI {V unit_normal;std::optional<double> curvature_m_inv;};
inline GeometrySI physical_geometry(const NormalEstimate& n,V width_m) {
    for(const double w:width_m)if(!(w>0.&&std::isfinite(w)))
        throw std::invalid_argument("invalid Cartesian width in metres");
    if(n.axis>2)throw std::invalid_argument("invalid graph axis");
    V p{};
    for(unsigned j=0;j<3;++j)p[j]=n.local[j]/width_m[j];
    const auto mag=std::hypot(p[0],p[1],p[2]);
    if(!(mag>0.&&std::isfinite(mag)))throw std::domain_error("unrepresentable physical normal");
    for(auto& d:p)d/=mag;
    if(!n.height_jet)return {p,std::nullopt};
    const auto a=n.axis,j=(a+1)%3,k=(a+2)%3;
    const auto h=*n.height_jet;
    const double dj=h.j*width_m[a]/width_m[j],dk=h.k*width_m[a]/width_m[k];
    const double djj=h.jj*width_m[a]/width_m[j]/width_m[j];
    const double dkk=h.kk*width_m[a]/width_m[k]/width_m[k];
    const double djk=h.jk*width_m[a]/width_m[j]/width_m[k];
    const double w=std::hypot(1.,dj,dk);
    const double curv=-((1+dk*dk)*djj-2*dj*dk*djk+(1+dj*dj)*dkk)/(w*w*w);
    if(!std::isfinite(curv))throw std::domain_error("unrepresentable physical curvature");
    return {p,curv};
}
// wall_to_fluid points into the liquid/air domain. The liquid-to-gas
// interface normal gives the through-liquid angle under this convention.
inline double through_liquid_angle(V normal,V wall_to_fluid) {
    const auto mag=[](V x){return std::hypot(x[0],x[1],x[2]);};
    const auto a=mag(normal),b=mag(wall_to_fluid);
    if(!(a>0.&&std::isfinite(a)&&b>0.&&std::isfinite(b)))
        throw std::invalid_argument("invalid contact-angle vector");
    double c=0.;
    for(unsigned j=0;j<3;++j)c+=(normal[j]/a)*(wall_to_fluid[j]/b);
    return std::acos(std::clamp(c,-1.,1.))*180./std::numbers::pi_v<double>;
}
}
