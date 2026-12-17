#pragma once
#include "transport.hpp"
#include <cstdint>

namespace sealed {
struct Reconciled{V flux;L max_change;};
inline Reconciled reconcile_graph(const Grid& g,const V& in){
    if(in.size()!=g.edges.size()||!finite(in))throw std::invalid_argument("invalid graph input");
    constexpr int shift=60;
    constexpr L q=0x1p-60L,edge_limit=1e-12L;
    constexpr auto nil=std::numeric_limits<std::size_t>::max();
    std::vector<std::int64_t> flow(in.size()),r(g.size());
    std::vector<std::size_t> parent(g.size(),nil);
    std::vector<L> raw(g.size());
    for(std::size_t i=0;i<in.size();++i){
        auto [l,h]=g.edges[i];
        if(l>=h||h>=g.size()||std::abs(in[i])>.25)throw std::invalid_argument("unsupported graph or flux");
        flow[i]=std::llround(std::ldexp(static_cast<L>(in[i]),shift));
        r[l]-=flow[i];r[h]+=flow[i];
        raw[l]-=in[i];raw[h]+=in[i];
        if(parent[h]==nil)parent[h]=i;
    }
    for(std::size_t i=0;i<g.size();++i)
        if(std::abs(raw[i])>geometry_limit)throw std::domain_error("incoming residual exceeds geometry limit");
    for(std::size_t i=g.size()-1;i>0;--i){
        auto e=parent[i];
        if(e==nil)throw std::domain_error("disconnected graph");
        const auto d=r[i];
        flow[e]-=d;r[g.edges[e].l]+=d;r[i]=0;
    }
    if(r[0]!=0)throw std::logic_error("global integer residual");
    V out(in.size());L max_change=0.;
    std::fill(r.begin(),r.end(),0);
    for(std::size_t i=0;i<out.size();++i){
        out[i]=static_cast<double>(flow[i]*q);
        if(std::ldexp(static_cast<L>(out[i]),shift)!=flow[i])
            throw std::domain_error("integer flow not representable as output");
        max_change=std::max(max_change,std::abs(static_cast<L>(out[i])-in[i]));
        auto [l,h]=g.edges[i];r[l]-=flow[i];r[h]+=flow[i];
    }
    if(max_change>edge_limit||std::any_of(r.begin(),r.end(),[](auto n){return n!=0;}))
        throw std::domain_error("reconciled face adjustment or exact residual invalid");
    return {out,max_change};
}
}
