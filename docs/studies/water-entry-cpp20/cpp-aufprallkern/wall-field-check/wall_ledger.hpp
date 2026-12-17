#pragma once
#include <cmath>
#include <span>
#include <stdexcept>
#include <vector>

namespace aufprall::wall {
struct FluidCell {double filled,volume_m3;};
struct GeometryGhost {double filled;};
struct Mass {double water_kg,air_kg;};
inline void check_fraction(double a){
    if(!(a>=0.&&a<=1.))throw std::invalid_argument("invalid wall fraction");
}
// Ghosts have no volume or material mass in this interface.
inline Mass mass(std::span<const FluidCell> cells,double rho_water,double rho_air){
    if(!(rho_water>0.&&std::isfinite(rho_water)&&rho_air>0.&&std::isfinite(rho_air)))
        throw std::invalid_argument("invalid phase density");
    long double w=0.,a=0.;
    for(const auto& f:cells){
        check_fraction(f.filled);
        if(!(f.volume_m3>0.&&std::isfinite(f.volume_m3)))
            throw std::invalid_argument("invalid physical volume");
        w+=static_cast<long double>(f.volume_m3)*f.filled*rho_water;
        a+=static_cast<long double>(f.volume_m3)*(1.L-f.filled)*rho_air;
    }
    const Mass m{static_cast<double>(w),static_cast<double>(a)};
    if(!std::isfinite(m.water_kg)||!std::isfinite(m.air_kg))
        throw std::domain_error("mass not representable");
    return m;
}
inline std::vector<double> geometry_strip(std::span<const FluidCell> cells,std::span<const GeometryGhost> ghosts){
    std::vector<double> out;
    for(const auto& c:ghosts){check_fraction(c.filled);out.push_back(c.filled);}
    for(const auto& c:cells){check_fraction(c.filled);out.push_back(c.filled);}
    return out;
}
}
