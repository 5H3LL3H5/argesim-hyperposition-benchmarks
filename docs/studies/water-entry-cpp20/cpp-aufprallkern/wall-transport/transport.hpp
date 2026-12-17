#pragma once
#include "../wall-pressure/sealed.hpp"
#include <limits>
namespace sealed {
using L=long double;
constexpr L geometry_limit=32.L*std::numeric_limits<double>::epsilon();
struct Transport{V alpha;L water_delta,air_delta,max_gcl;};
inline Transport transfer(const Grid& g,const V& alpha,const V& carrier,const V& water){
    if(alpha.size()!=g.size()||carrier.size()!=g.edges.size()||water.size()!=g.edges.size()||
       !finite(alpha)||!finite(carrier)||!finite(water))
        throw std::invalid_argument("invalid phase transport sizes");
    std::vector<L> O(g.size()),I(g.size()),ow(g.size()),iw(g.size()),og(g.size()),ig(g.size());
    for(double a:alpha)if(a<0.||a>1.)throw std::invalid_argument("invalid phase amount");
    for(std::size_t e=0;e<carrier.size();++e){
        auto [l,r]=g.edges[e];
        const auto v=std::abs(static_cast<L>(carrier[e]));
        const auto w=static_cast<L>(water[e]);
        if(w<0.||w>v)throw std::invalid_argument("face volume is not partitioned");
        if(carrier[e]<0.)std::swap(l,r);
        O[l]+=v;I[r]+=v;
        ow[l]+=w;iw[r]+=w;og[l]+=v-w;ig[r]+=v-w;
    }
    V a(alpha.size());L dw=0.,dg=0.,gcl=0.;
    for(std::size_t i=0;i<a.size();++i){
        const auto ai=static_cast<L>(alpha[i]), gas=1.L-ai;
        const L residual=I[i]-O[i];
        gcl=std::max(gcl,std::abs(residual));
        if(std::abs(residual)>geometry_limit)
            throw std::domain_error("local fluid volume mismatch");
        if(O[i]>1.L||ow[i]>ai||og[i]>gas)
            throw std::domain_error("donor phase budget exceeded");
        const L wn=(ai-ow[i])+iw[i], gn=(gas-og[i])+ig[i];
        if(!(wn>=0.L&&wn<=1.L&&gn>=0.L&&gn<=1.L))
            throw std::domain_error("fixed-volume bounds failed; no adjustment applied");
        a[i]=static_cast<double>(wn);
        dw+=static_cast<L>(a[i])-ai;dg+=gn-gas;
    }
    return {a,dw,dg,gcl};
}
inline Transport upwind(const Grid& g,const V& a,const V& q){
    if(a.size()!=g.size()||q.size()!=g.edges.size())throw std::invalid_argument("face size");
    V w(q.size());
    for(std::size_t e=0;e<w.size();++e){
        auto [i,j]=g.edges[e];
        w[e]=std::abs(q[e])*a[q[e]<0.?j:i];
    }
    return transfer(g,a,q,w);
}
}
