#pragma once
#include "moving_solid.hpp"
#include "../geometry-contract/mac_volume.hpp"

namespace aufprall::moving_gcl {
using geometry::Ledger;
inline Ledger couple(const cp2::moving::Grid& g,const Ledger& projected,
                     const cp2::moving::Ledger& displacement){
    cp2::moving::validate_grid(g);
    const auto count=cp2::moving::product(cp2::moving::product(g.nx,g.ny),g.nz);
    if(projected.faces.size()!=3*count||projected.outward_m3.size()!=count||
       displacement.cells.size()!=count||displacement.x_faces.size()!=(g.nx+1)*g.ny*g.nz||
       projected.cell_volume_m3!=g.cell_volume())
        throw std::invalid_argument("mismatched carrier and sweep grid");
    Ledger out=projected;
    std::fill(out.outward_m3.begin(),out.outward_m3.end(),0.);
    for(std::size_t z=0;z<g.nz;++z)for(std::size_t y=0;y<g.ny;++y){
        if(displacement.x_faces[g.ix(0,y,z)].fluid!=0.||
           displacement.x_faces[g.ix(g.nx,y,z)].fluid!=0.)
            throw std::invalid_argument("solid sweep crosses periodic seam");
        for(std::size_t x=0;x<g.nx;++x)for(unsigned j=0;j<3;++j) {
            const auto cell=g.ic(x,y,z);
            auto& f=out.faces[3*cell+j];
            const auto nb=g.ic((x+(j==0))%g.nx,(y+(j==1))%g.ny,(z+(j==2))%g.nz);
            if(f.axis!=j||f.left!=cell||f.right!=nb)throw std::invalid_argument("wrong shared face ordering");
            if(j==0)f.carrier_m3+=displacement.x_faces[g.ix(x+1,y,z)].fluid;
            if(!std::isfinite(f.carrier_m3))throw std::invalid_argument("unrepresentable combined carrier");
            out.outward_m3[cell]+=f.carrier_m3;
            out.outward_m3[nb]-=f.carrier_m3;
        }
    }
    return out;
}
inline double require_gcl(const Ledger& out,std::span<const cp2::moving::Cell> cells,double relative){
    if(cells.size()!=out.outward_m3.size()||!(relative>0.&&relative<=1.e-6))
        throw std::invalid_argument("invalid moving control-volume ledger");
    double max_defect=0.;
    for(std::size_t i=0;i<cells.size();++i){
        const auto [v0,v1]=cells[i];
        if(!(v0>=0.&&v0<=out.cell_volume_m3&&v1>=0.&&v1<=out.cell_volume_m3))
            throw std::invalid_argument("invalid cut-cell measures");
        const auto residual=static_cast<long double>(v1)-v0+out.outward_m3[i];
        if(!std::isfinite(residual)||std::abs(residual)>relative*out.cell_volume_m3)
            throw std::domain_error("moving control volume fails local GCL");
        max_defect=std::max(max_defect,static_cast<double>(std::abs(residual)));
    }
    return max_defect;
}
}
