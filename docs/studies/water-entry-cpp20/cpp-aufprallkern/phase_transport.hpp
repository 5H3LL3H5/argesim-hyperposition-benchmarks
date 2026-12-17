#pragma once
#include <array>
#include <cmath>
#include <cstddef>
#include <span>
#include <stdexcept>
#include <vector>

namespace aufprall {
struct Cell {
    double vol, water;                      // Voll- und Wasserzellenvolumen [m³]
    std::array<double,3> momentum;           // Gespeicherter Impuls [kg m/s]
};
struct Face {
    std::size_t left, right;
    double carrier, liquid;                // Integrierte Volumenflüsse [m³], links -> rechts
    std::array<double,3> velocity;          // Transportierte Geschwindigkeit [m/s]
};

// Transportoperator für interne Flächen (inkl. periodische Links).
// Kein Druck, kein Kapillar-/Wandmodell, keine PLIC-Rekonstruktion.
inline std::vector<Cell> step(std::span<const Cell> cells, std::span<const double> next_volume,
    std::span<const Face> faces, double rho_w, double rho_a, double eps) {
    auto finite=[](double x){return std::isfinite(x);};
    if(cells.empty() || cells.size()!=next_volume.size() ||
       !finite(rho_w)||!finite(rho_a)||!(rho_w>0&&rho_a>0)||!finite(eps)||eps<0)
        throw std::invalid_argument("invalid phase state");
    std::vector<Cell> out(cells.begin(),cells.end());
    std::vector<double> geom(cells.size());
    std::vector<double> out_w(cells.size()),out_a(cells.size());
    for(std::size_t k=0;k<cells.size();++k) {
        const auto& c=cells[k];
        if(!finite(c.vol)||!finite(next_volume[k])||!(c.vol>0&&next_volume[k]>0)||
           !finite(c.water)||c.water<0||c.water>c.vol)
            throw std::invalid_argument("invalid cell volume");
        for(double x:c.momentum) if(!finite(x)) throw std::invalid_argument("nonfinite cell momentum");
        geom[k]=next_volume[k]-c.vol;
        out[k].vol=next_volume[k];
    }
    for(const auto& f:faces) {
        if(f.left>=cells.size()||f.right>=cells.size()||f.left==f.right||
           !finite(f.carrier)||!finite(f.liquid)) throw std::invalid_argument("invalid face");
        if(f.carrier>=0 ? (f.liquid<0||f.liquid>f.carrier):(f.liquid>0||f.liquid<f.carrier))
            throw std::invalid_argument("phase flux exceeds carrier or has opposite sign");
        geom[f.left]+=f.carrier; geom[f.right]-=f.carrier;
        out[f.left].water-=f.liquid; out[f.right].water+=f.liquid;
        const auto donor=f.carrier>=0?f.left:f.right;
        out_w[donor]+=std::abs(f.liquid);
        out_a[donor]+=std::abs(f.carrier-f.liquid);
        const double mass=rho_w*f.liquid+rho_a*(f.carrier-f.liquid);
        if(!finite(mass)) throw std::domain_error("nonfinite mass flux");
        for(std::size_t q=0;q<3;++q) {
            const double impulse=f.velocity[q]*mass;
            if(!finite(impulse)) throw std::invalid_argument("nonfinite momentum flux");
            out[f.left].momentum[q]-=impulse;
            out[f.right].momentum[q]+=impulse;
        }
    }
    for(std::size_t k=0;k<cells.size();++k) {
        if(!finite(geom[k])||std::abs(geom[k])>eps)
            throw std::domain_error("discrete geometric volume balance failed");
        if(!finite(out_w[k])||!finite(out_a[k])||out_w[k]>cells[k].water+eps||
           out_a[k]>cells[k].vol-cells[k].water+eps)
            throw std::domain_error("outgoing sweep exceeds old phase occupancy");
        if(!finite(out[k].water)||out[k].water < -eps || out[k].water > out[k].vol+eps)
            throw std::domain_error("phase boundedness failed; no clipping");
        for(double x:out[k].momentum) if(!finite(x)) throw std::domain_error("nonfinite updated momentum");
    }
    return out;
}
}
