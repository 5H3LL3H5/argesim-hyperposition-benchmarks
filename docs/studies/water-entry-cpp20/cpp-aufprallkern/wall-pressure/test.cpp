#include "sealed.hpp"
#include <iostream>
#include <iomanip>
#include <limits>
#include <numbers>

using namespace sealed;
int main(){
    const Grid g({11,9,7},.1);
    auto index=[&](std::size_t a,std::size_t b){
        for(std::size_t i=0;i<g.edges.size();++i)if(g.edges[i].l==a&&g.edges[i].r==b)return i;
        throw std::invalid_argument("not an interior face");
    };
    bool invalid=false;
    try{(void)index(g.id(10,3,3),g.id(0,3,3));}catch(const std::invalid_argument&){invalid=true;}
    if(!invalid)throw std::runtime_error("periodic connection");
    if(g.edges.size()!=10*9*7+11*8*7+11*9*6)throw std::runtime_error("face count");
    V base(g.edges.size()),dx(g.size()),p(g.size());
    auto a=g.id(0,0,0),b=g.id(1,0,0),c=g.id(1,1,0),d=g.id(0,1,0);
    base[index(a,b)]=.017;base[index(b,c)]=.017;base[index(d,c)]=-.017;base[index(a,d)]=-.017;
    if(peak(div(g,base))!=0)throw std::runtime_error("loop oracle not divergence free");
    constexpr double dt=.01;
    std::cout<<std::setprecision(12);
    for(double ratio:{1.,998.2/1.204}){
        V rho(g.size());
        for(int z=0;z<g.n[2];++z)for(int y=0;y<g.n[1];++y)for(int x=0;x<g.n[0];++x){
            auto i=g.id(x,y,z);
            const auto pi=std::numbers::pi_v<double>;
            p[i]=.2*std::cos(pi*(x+.5)/g.n[0])*std::cos(pi*(y+.5)/g.n[1])+.1*std::cos(pi*(z+.5)/g.n[2]);
            rho[i]=x<g.n[0]/2?ratio:1.;
        }
        mean0(p);auto f=grad(g,beta(g,rho),p),u=base;
        for(std::size_t i=0;i<u.size();++i)u[i]+=dt*f[i];
        auto res=project(g,rho,u,dt);
        auto pe=res.pressure,ue=res.flux;
        for(std::size_t i=0;i<p.size();++i)pe[i]-=p[i];
        for(std::size_t i=0;i<base.size();++i)ue[i]-=base[i];
        auto in=div(g,u),out=div(g,res.flux);
        auto sum=std::abs(std::accumulate(in.begin(),in.end(),0.));
        if(peak(in)<.001||sum>3e-15||res.divmax>1e-10||peak(pe)>1e-8||peak(ue)>1e-10)
            throw std::runtime_error("projection verification");
        std::cout<<"density_ratio="<<ratio<<" it="<<res.it<<" div_before="<<peak(in)<<" div_after="<<peak(out)
                 <<" p_error="<<peak(pe)<<" u_error="<<peak(ue)<<" global_div="<<sum<<"\n";
        // Positive-normal wall face cannot be smuggled in via an extra slot.
        u.push_back(.002);bool rejected=false;
        try{(void)project(g,rho,u,dt);}catch(const std::invalid_argument&){rejected=true;}
        if(!rejected)throw std::runtime_error("wall flux slot accepted");
        u.pop_back();rho[a]=std::numeric_limits<double>::quiet_NaN();rejected=false;
        try{(void)project(g,rho,u,dt);}catch(const std::invalid_argument&){rejected=true;}
        if(!rejected)throw std::runtime_error("invalid density accepted");
    }
}
