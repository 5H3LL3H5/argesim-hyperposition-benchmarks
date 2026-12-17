#pragma once
#include "lattice.hpp"
#include "../plic.hpp"
#include <optional>

namespace sealed {
using Plane=aufprall::plic::Plane;
using N=aufprall::plic::V;
struct SharpResult{Transport t;std::size_t limited,fallback;L max_minor;};
inline L slab(const Plane& p,int axis,int sign,L c){
    std::array<L,3> n{p.n[0],p.n[1],p.n[2]};L offset=p.c;
    if(sign>0)offset-=n[axis]*(1.L-c);
    n[axis]*=c;
    return aufprall::plic::detail::fraction(n,offset);
}
inline SharpResult sharp(const Grid& g,const V& a,const V& q,double cw){
    if(q.size()!=g.edges.size()||a.size()!=g.size()||!(std::abs(cw)<1.)||!finite(q)||!finite(a))
        throw std::invalid_argument("invalid closed PLIC inputs");
    using Exit=std::array<std::size_t,6>;
    std::vector<Exit> out(a.size());
    std::vector<int> counts(a.size());
    auto coords=[&](std::size_t i){return std::array<int,3>{int(i%g.n[0]),int(i/g.n[0]%g.n[1]),int(i/(g.n[0]*g.n[1]))};};
    for(std::size_t e=0;e<q.size();++e)if(q[e]!=0.){
        auto [i,j]=g.edges[e];
        auto d=q[e]>0?i:j;
        if(std::abs(q[e])>1.||counts[d]>=6)throw std::domain_error("invalid donor incidence");
        out[d][counts[d]++]=e;
    }
    V water(q.size());
    std::size_t limited=0,fallback=0;L max_minor=0.;
    for(std::size_t i=0;i<a.size();++i){
        if(a[i]<0.||a[i]>1.)throw std::invalid_argument("invalid phase");
        if(!counts[i])continue;
        const L ai=a[i];
        const auto x=coords(i);
        std::optional<Plane> pl;
        if(ai>0.&&ai<1.){
            N n{};
            for(int d=0;d<3;++d){
                auto l=x,h=x;
                if(l[d]>0)--l[d];
                if(h[d]+1<g.n[d])++h[d];
                n[d]=(a[g.id(l[0],l[1],l[2])]-a[g.id(h[0],h[1],h[2])])/(h[d]-l[d]);
            }
            const auto v=std::hypot(n[0],n[1],n[2]);
            const auto horizontal=std::hypot(n[0],n[1]);
            if(v>geometry_limit&&(x[2]!=0||horizontal>geometry_limit)){
                for(double& z:n)z/=v;
                if(x[2]==0){const double f=std::sqrt(1-cw*cw)*v/horizontal;n[0]*=f;n[1]*=f;n[2]=cw;}
                pl=aufprall::plic::reconstruct(n,a[i]);
            }else{
                const L minor=std::min(ai,1.L-ai);
                if(minor>geometry_limit)throw std::domain_error("unresolved sealed donor "+std::to_string(i));
                ++fallback;max_minor=std::max(max_minor,minor);
            }
        }
        L sum=0.,raw=0.;
        std::array<L,6> wc{};
        for(int k=0;k<counts[i];++k){
            const auto e=out[i][k];auto [l,r]=g.edges[e];
            const auto y=coords(q[e]>0?r:l);int d=0;
            while(d<3&&y[d]==x[d])++d;
            if(d==3)throw std::logic_error("invalid sealed edge");
            const L c=std::abs(q[e]),w=c*(pl?slab(*pl,d,q[e]>0?1:-1,c):ai);
            if(!(w>=0&&w<=c))throw std::domain_error("invalid slab fraction");
            wc[k]=w;sum+=c;raw+=w;
        }
        if(sum>1.)throw std::domain_error("oversubscribed donor");
        const L base=sum*ai,lo=sum-(1.L-ai);
        L theta=1.;
        if(raw>ai)theta=(ai-base)/(raw-base);
        if(raw<lo)theta=(base-lo)/(base-raw);
        if(!(theta>=0&&theta<=1))throw std::logic_error("invalid donor blend");
        if(theta<1.){++limited;theta*=1.-64*std::numeric_limits<double>::epsilon();}
        for(int k=0;k<counts[i];++k){
            const auto e=out[i][k];
            water[e]=static_cast<double>(theta*wc[k]+(1.L-theta)*std::abs(q[e])*ai);
        }
    }
    return {transfer(g,a,q,water),limited,fallback,max_minor};
}
}
