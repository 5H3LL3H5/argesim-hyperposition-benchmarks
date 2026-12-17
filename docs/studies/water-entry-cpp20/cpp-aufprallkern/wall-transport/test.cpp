#include "transport.hpp"
#include <iostream>
using namespace sealed;

template<class F> void reject(F fn){
    try{fn();}
    catch(const std::logic_error&){return;}
    throw std::runtime_error("invalid control was accepted");
}
int main(){
    const Grid g({4,3,3},.125);
    auto e=[&](std::size_t l,std::size_t r){
        for(std::size_t i=0;i<g.edges.size();++i)
            if(g.edges[i].l==l&&g.edges[i].r==r)return i;
        throw std::invalid_argument("not an interior face");
    };
    const auto a=g.id(0,0,0),b=g.id(1,0,0),c=g.id(1,1,0),d=g.id(0,1,0);
    V q(g.edges.size()),w(g.edges.size()),alpha(g.size(),.625);
    const auto ab=e(a,b),bc=e(b,c),dc=e(d,c),ad=e(a,d);
    for(const auto i:{ab,bc})q[i]=.125;
    for(const auto i:{dc,ad})q[i]=-.125;
    const auto same=upwind(g,alpha,q);
    if(same.alpha!=alpha||same.water_delta!=0||same.max_gcl!=0)throw std::runtime_error("constant phase");
    alpha[a]=1.;alpha[b]=.5;alpha[c]=0.;alpha[d]=.25;
    w[ab]=.125;w[bc]=.0625;w[dc]=0.;w[ad]=.03125;
    const auto X=transfer(g,alpha,q,w);
    if(X.alpha[a]!=.90625||X.alpha[b]!=.5625||X.alpha[c]!=.0625||X.alpha[d]!=.21875||
       X.water_delta!=0.||X.air_delta!=0.||X.max_gcl!=0.)throw std::runtime_error("exact four-cell balance");
    for(int k=0;k<200;++k){
        auto r=upwind(g,alpha,q);
        if(r.max_gcl!=0||std::abs(r.water_delta)>8e-16||std::abs(r.air_delta)>8e-16)
            throw std::runtime_error("repeated closed phase balance");
        alpha=r.alpha;
    }
    auto flip=q;for(auto& x:flip)x=-x;
    auto reverse=upwind(g,V(g.size(),.5),flip);
    if(reverse.alpha!=V(g.size(),.5))throw std::runtime_error("reverse face orientation");
    auto badq=q;badq[ab]+=.01;
    reject([&]{(void)upwind(g,alpha,badq);});
    badq=q;badq.push_back(.125);
    reject([&]{(void)upwind(g,alpha,badq);});
    auto badw=w;badw[ab]=.25;
    reject([&]{(void)transfer(g,alpha,q,badw);});
    auto over=q;for(auto& x:over)x*=10.;
    reject([&]{(void)upwind(g,V(g.size(),.5),over);});
    auto dry=V(g.size(),.5);dry[a]=0.;
    reject([&]{(void)transfer(g,dry,q,w);});
    const double dt=.002;
    V rho(g.size()),pressure(g.size());
    for(std::size_t i=0;i<rho.size();++i){rho[i]=(i%2)?998.2:1.204;pressure[i]=std::sin(.1*i);}
    auto perturb=grad(g,beta(g,rho),pressure);
    V predictor(q.size());
    for(std::size_t i=0;i<q.size();++i)predictor[i]=q[i]*g.h/dt+dt*perturb[i];
    auto solved=project(g,rho,predictor,dt);
    for(double& v:solved.flux)v*=dt/g.h;
    const auto probe=upwind(g,V(g.size(),.625),solved.flux);
    V err=probe.alpha;for(double& x:err)x-=.625;
    if(peak(err)>1e-14||probe.max_gcl>geometry_limit||std::abs(probe.water_delta)>1e-14)
        throw std::runtime_error("projection-to-transport coupling");
    std::cout<<"projected_gcl="<<double(probe.max_gcl)<<" uniform_error="<<peak(err)<<"\n";
    std::cout<<"PASS: closed shared-face phase ledger, exact cycle, 200 bounded-balance steps, GCL and donor/face/wall rejections\n";
}
