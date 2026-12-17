#pragma once
#include "../plic.hpp"

namespace aufprall::donor_partition {
// Per donor, unit cube. Face order is x-, x+, y-, y+, z-, z+.
// All reported volumes are nonnegative magnitudes, not signed mesh fluxes.
struct Volume {
    double carrier{}, liquid{}, gas{};
    Volume& operator+=(const Volume& b){
        carrier+=b.carrier; liquid+=b.liquid; gas+=b.gas;
        return *this;
    }
};
inline Volume operator-(Volume a,Volume b){
    return {a.carrier-b.carrier,a.liquid-b.liquid,a.gas-b.gas};
}
struct Ledger {
    Volume available, requested, united, outside;
    Volume multiply_requested; // Once per spatial atom with multiplicity >= 2.
    Volume excess;             // Sum of requests minus union, counts multiplicity-1.
    Volume over_availability;  // Positive part of requested minus available.
    double sum_face_cfl{};
    // Index k records the region with exactly k covering faces, including k=0.
    std::array<Volume,7> multiplicity{};
    std::array<Volume,6> face_requested{}, face_assigned{}, face_removed{};
};
using Widths=std::array<double,6>;
using Priority=std::array<unsigned,6>;
inline constexpr Priority coordinate_order{0,1,2,3,4,5};

inline Ledger partition(plic::Plane plane, const Widths& widths, const Priority& priority){
    std::array<bool,6> seen{};
    for(auto k:priority){
        if(k>=6||seen[k]) throw std::invalid_argument("priority must be a face permutation");
        seen[k]=true;
    }
    const plic::V low{0.,0.,0.},high{1.,1.,1.};
    Ledger result;
    result.available={1.,plic::swept_volume(plane,low,high),0.};
    result.available.gas=1.-result.available.liquid;
    std::array<std::vector<double>,3> cuts;
    plic::V positive_start{};
    for(unsigned a=0;a<3;++a){
        const double left=widths[2*a],right=widths[2*a+1];
        if(!std::isfinite(left)||!std::isfinite(right)||left<0.||right<0.||left>1.||right>1.)
            throw std::invalid_argument("individual outgoing Courant widths must lie in [0,1]");
        result.sum_face_cfl+=left+right;
        positive_start[a]=1.-right;
        cuts[a]={0.,left,positive_start[a],1.};
        std::ranges::sort(cuts[a]);
        cuts[a].erase(std::unique(cuts[a].begin(),cuts[a].end()),cuts[a].end());
    }
    for(std::size_t x=1;x<cuts[0].size();++x)
      for(std::size_t y=1;y<cuts[1].size();++y)
        for(std::size_t z=1;z<cuts[2].size();++z){
            const plic::V lo{cuts[0][x-1],cuts[1][y-1],cuts[2][z-1]};
            const plic::V hi{cuts[0][x],cuts[1][y],cuts[2][z]};
            // The same wide arithmetic/order as swept_volume prevents a
            // nominally full atom producing a negative roundoff gas volume.
            long double box=1;
            for(unsigned a=0;a<3;++a) box*=static_cast<long double>(hi[a])-lo[a];
            const double b=static_cast<double>(box);
            const double l=plic::swept_volume(plane,lo,hi);
            const Volume bin{b,l,b-l};
            std::array<bool,6> covered{};
            unsigned count=0;
            for(unsigned a=0;a<3;++a){
                covered[2*a]=hi[a]<=widths[2*a];
                covered[2*a+1]=lo[a]>=positive_start[a];
            }
            for(unsigned f=0;f<6;++f) if(covered[f]){
                result.face_requested[f]+=bin;
                ++count;
            }
            result.multiplicity[count]+=bin;
            if(count==0){
                result.outside+=bin;
                continue;
            }
            result.united+=bin;
            if(count>1){
                result.multiply_requested+=bin;
                for(unsigned n=1;n<count;++n) result.excess+=bin;
            }
            for(auto f:priority) if(covered[f]){
                result.face_assigned[f]+=bin;
                for(unsigned k=0;k<6;++k) if(k!=f&&covered[k]) result.face_removed[k]+=bin;
                break;
            }
        }
    for(const auto& f:result.face_requested) result.requested+=f;
    const auto over=result.requested-result.available;
    result.over_availability={std::max(0.,over.carrier),std::max(0.,over.liquid),std::max(0.,over.gas)};
    return result;
}
}
