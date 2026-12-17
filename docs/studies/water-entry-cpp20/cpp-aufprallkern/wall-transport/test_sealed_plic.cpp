#include "sealed-plic.hpp"
#include <iostream>
using namespace sealed;
int main(){
    for(double wall:{.374606593415912,-.5}){
        const auto p=aufprall::plic::reconstruct({1.,0.,0.},.5);
        if(slab(p,0,-1,.125)!=1.||slab(p,0,1,.125)!=0.||std::abs(slab(p,1,1,.125)-.5)>1e-14)
            throw std::runtime_error("analytic slab flux");
        const Grid g({5,5,4},.125);
        V a(g.size()),q(g.edges.size());
        for(int z=0;z<4;++z)for(int y=0;y<5;++y)for(int x=0;x<5;++x)
            a[g.id(x,y,z)]=x<2?1.:x>2?0.:.5;
        auto edge=[&](std::size_t a,std::size_t b){
            for(std::size_t e=0;e<g.edges.size();++e)if(g.edges[e].l==a&&g.edges[e].r==b)return e;
            throw std::logic_error("edge");
        };
        auto i=g.id(1,1,0),j=g.id(2,1,0),k=g.id(2,2,0),l=g.id(1,2,0);
        q[edge(i,j)]=q[edge(j,k)]=.125;q[edge(l,k)]=q[edge(i,l)]=-.125;
        auto r=sharp(g,a,q,wall);
        if(std::abs(r.t.water_delta)>2e-15||std::abs(r.t.air_delta)>2e-15||
           r.t.max_gcl!=0.||r.fallback||r.t.alpha==a)
            throw std::runtime_error("wall loop not conservative");
        auto unbalanced=q;unbalanced[edge(i,j)]=0.;
        bool rejected=false;try{(void)sharp(g,a,unbalanced,wall);}catch(const std::domain_error&){rejected=true;}
        if(!rejected)throw std::runtime_error("non-solenoidal input");
    }
    std::cout<<"PASS: analytic PLIC slabs, two wetting wall loops, separate balanced phases and GCL rejection\n";
}
