#pragma once
#include "../transport-3d/axis_transport.hpp"

namespace aufprall::translated_remap {
using periodic_transport::Grid;
using periodic_transport::State;
using periodic_transport::V;
struct Step {std::vector<State> cells;std::size_t diagonal_pieces;std::size_t normal_fallbacks;};
// Exact geometric overlap of uniformly translated Cartesian donors. 8 disjoint
// pieces per donor, including edge and corner recipients. Not a general MAC
// spatial velocity map or a face-by-face momentum coupled method.
inline Step remap(const Grid& g,std::span<const State> s,V delta,double rho_w,double rho_a){
    if(s.size()!=g.count()||!std::isfinite(rho_w)||!std::isfinite(rho_a)||rho_w<=0||rho_a<=0)
        throw std::invalid_argument("invalid remap grid or density");
    for(double d:delta)if(!std::isfinite(d)||std::abs(d)>1.)
        throw std::invalid_argument("translation outside one-cell-per-axis support");
    struct Sum {long double w=0,a=0;std::array<long double,3> m{};};
    std::vector<Sum> incoming(s.size());
    Step out{};
    for(std::size_t i=0;i<s.size();++i){
        const auto v=s[i];
        if(!(v.a>=0&&v.a<=1)||!std::ranges::all_of(v.p,[](double a){return std::isfinite(a);}))
            throw std::invalid_argument("invalid remap donor state");
        const auto xyz=g.coord(i);
        std::optional<plic::Plane> plane;
        if(v.a>0&&v.a<1){
            auto n=plic::estimate_normal([&](int x,int y,int z){return s[g.id(xyz[0]+x,xyz[1]+y,xyz[2]+z)].a;},6);
            if(!n)throw std::domain_error("no orientation for mixed donor");
            out.normal_fallbacks+=n->method==plic::NormalMethod::centered;
            plane=plic::reconstruct(n->local,v.a);
        }
        long double outgoing_w=0,outgoing_a=0;
        for(unsigned bits=0;bits<8;++bits){
            V lo{0,0,0},hi{1,1,1};
            auto dst=xyz;
            unsigned crossings=0;
            long double volume=1;
            for(unsigned k=0;k<3;++k){
                const bool leave=(bits&(1u<<k))!=0;
                const auto d=delta[k];
                if(leave)++crossings;
                if(d>=0){
                    if(leave){lo[k]=1.-d;++dst[k];}else hi[k]=1.-d;
                }else{
                    if(leave){hi[k]=-d;--dst[k];}else lo[k]=-d;
                }
                volume*=static_cast<long double>(hi[k])-lo[k];
            }
            if(volume==0)continue;
            if(crossings>1)++out.diagonal_pieces;
            // Each parcel's air/water split integrates the same disjoint piece.
            const long double w=plane?plic::swept_volume(*plane,lo,hi):volume*v.a;
            constexpr long double tolerance=64*0x1p-52L;
            if(w<0||w>volume+tolerance)throw std::domain_error("invalid remap parcel partition");
            const auto part_w=std::min(w,volume); // parcel-volume rounding only
            const auto part_a=volume-part_w;
            outgoing_w+=part_w;outgoing_a+=part_a;
            auto& target=incoming[g.id(dst[0],dst[1],dst[2])];
            target.w+=part_w;target.a+=part_a;
            const auto mass=part_w*rho_w+part_a*rho_a;
            const auto donor=v.a*rho_w+(1.-v.a)*rho_a;
            for(std::size_t j=0;j<3;++j)target.m[j]+=mass*v.p[j]/donor;
        }
        constexpr long double tol=64*0x1p-52L;
        if(std::abs(outgoing_w-v.a)>tol||std::abs(outgoing_a-(1.-v.a))>tol)
            throw std::domain_error("outgoing water/air does not reproduce donor");
    }
    out.cells.reserve(s.size());
    for(const auto& v:incoming){
        if(std::abs(v.w+v.a-1.)>64*0x1p-52L||v.w<0||v.a<0)
            throw std::domain_error("arrival coverage/geometric conservation failed");
        // Use the minority phase near a pure cell. Equivalent by geometric
        // coverage; no clipping or redistribution of the updated state.
        const auto alpha=static_cast<double>(v.w<=v.a?v.w:1.-v.a);
        State x{alpha,{}};
        for(std::size_t j=0;j<3;++j){
            x.p[j]=static_cast<double>(v.m[j]);
            if(!std::isfinite(x.p[j]))throw std::domain_error("nonfinite remap momentum");
        }
        out.cells.push_back(x);
    }
    return out;
}
}
