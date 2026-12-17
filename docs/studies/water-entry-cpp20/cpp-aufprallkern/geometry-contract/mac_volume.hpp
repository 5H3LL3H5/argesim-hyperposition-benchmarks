#pragma once
#include "../phase_transport.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <limits>
#include <span>
#include <stdexcept>
#include <vector>

namespace aufprall::geometry {
using Entry=std::array<double,3>;
struct Dimensions{
    std::array<std::size_t,3> cells;
    Entry widths_m;
};
struct VolumeFace{
    std::size_t left,right,axis;
    double carrier_m3;
};
struct Ledger{
    std::vector<VolumeFace> faces;
    std::vector<long double> outward_m3;
    double cell_volume_m3;
};
// Per cell/axis owner: the face on the positive side of that cell only.
// Velocity samples must already represent the TIME-AVERAGED normal MAC velocity.
inline Ledger volume_faces(Dimensions g,
                           const std::array<std::span<const double>,3>& positive_face_speed_m_s,
                           double dt_s){
    if(!std::isfinite(dt_s)||dt_s<=0)throw std::invalid_argument("invalid volume averaging interval");
    std::size_t count=1;
    double cell_v=1;
    for(std::size_t d=0;d<3;++d){
        if(g.cells[d]<3||g.cells[d]>1024||!std::isfinite(g.widths_m[d])||g.widths_m[d]<=0)
            throw std::invalid_argument("unsupported periodic volume geometry");
        count*=g.cells[d];cell_v*=g.widths_m[d];
    }
    if(!std::isfinite(cell_v)||cell_v<=0||count>10'000'000)throw std::invalid_argument("oversized or unrepresentable volume grid");
    for(const auto u:positive_face_speed_m_s)if(u.size()!=count)
        throw std::invalid_argument("one normal velocity per positive face required");
    Ledger out{{},std::vector<long double>(count,0),cell_v};
    out.faces.reserve(3*count);
    const auto nx=g.cells[0],ny=g.cells[1];
    const auto id=[nx,ny](const std::array<std::size_t,3>& q){return (q[2]*ny+q[1])*nx+q[0];};
    for(std::size_t i=0;i<count;++i)for(std::size_t d=0;d<3;++d){
        std::array<std::size_t,3> q{i%nx,(i/nx)%ny,(i/(nx*ny))};
        q[d]=(q[d]+1)%g.cells[d];
        const auto j=id(q);
        const auto a=g.widths_m[(d+1)%3]*g.widths_m[(d+2)%3];
        const auto volume=positive_face_speed_m_s[d][i]*a*dt_s;
        if(!std::isfinite(a)||a<=0||!std::isfinite(volume))
            throw std::domain_error("nonfinite or unrepresentable face volume");
        out.faces.push_back({i,j,d,volume});
        out.outward_m3[i]+=volume;
        out.outward_m3[j]-=volume;
    }
    return out;
}
inline void require_fixed_incompressible(const Ledger& l,double relative_tolerance){
    if(!std::isfinite(relative_tolerance)||relative_tolerance<0||relative_tolerance>1.e-6)
        throw std::invalid_argument("invalid geometric balance tolerance");
    const auto eps=l.cell_volume_m3*relative_tolerance;
    for(auto divergence:l.outward_m3)if(!std::isfinite(divergence)||std::abs(divergence)>eps)
        throw std::domain_error("local MAC geometric balance failed");
}
}
