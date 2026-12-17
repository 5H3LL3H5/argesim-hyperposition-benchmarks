#include "gather.hpp"
#include "../shear-transport/row_shear.hpp"
#include <iostream>
#include <cstdlib>

using namespace aufprall::departure;
namespace plic=aufprall::plic;
namespace row=aufprall::row_shear;
static void require(bool v,const char* s){if(!v){std::cerr<<s<<'\n';std::exit(1);}}
static double speed(int y,int z){return y<2?0.:y<4?.125:z<4?-.1875:.0625;}
static double exact(int x,int n,double shift){
    double f=0.;
    for(int k=-1;k<=1;++k)
        f+=std::max(0.,std::min(x+1.,3.25+shift+k*n)-std::max(double(x),1.25+shift+k*n));
    return f;
}
int main(){
    constexpr int n=8;
    constexpr int steps=8;
    const Cell period{n,n,n};
    const row::Grid g(n);
    std::vector<row::State> s(g.count());
    for(std::size_t i=0;i<g.count();++i)s[i]={exact(g.coord(i)[0],n,0.),{0,0,0}};
    auto baseline=s;
    double max_reference=0.,max_analytic=0.;
    for(int leg:{1,-1})for(int tick=1;tick<=steps;++tick){
        const auto time=leg==1?tick:steps-tick;
        std::vector<double> cfl(g.count());
        std::vector<Route> routes;
        std::map<Cell,plic::Plane> planes;
        for(std::size_t i=0;i<g.count();++i){
            const auto c=g.coord(i);const auto [x,y,z]=c;
            const auto v=cfl[i]=leg*speed(y,z);
            const auto left=s[g.neighbor(i,0,-1)].a;
            const auto right=s[g.neighbor(i,0,1)].a;
            if(s[i].a>0.&&s[i].a<1.)require(left!=right,"oracle orientation");
            const double nrm=left<right?-1.:1.;
            planes.emplace(c,plic::reconstruct({nrm,0,0},s[i].a));
            const auto grid=[&](Cell){
                return aufprall::local_mac::Field{{1,1,1},{v,0,0},{v,0,0}};
            };
            // Use the one-sided row field from its interior. At the two
            // transverse walls the tangential speed may jump to another row.
            const auto a=aufprall::mac_characteristics::backward(grid,{c,{0,.5,.5}},1.).point;
            const double l=a.cell[0]+a.xi[0];
            const Extrusion footprint{{{l,double(y)},{l+1.,double(y)},{l+1.,y+1.},{l,y+1.}},double(z),z+1.};
            routes.push_back({c,footprint,split_footprint(footprint,period)});
        }
        baseline=row::sweep(g,baseline,cfl,998.2,1.204);
        const auto result=gather(period,planes,routes);
        for(std::size_t i=0;i<g.count();++i){
            const auto c=g.coord(i);s[i].a=result.water.at(c);
            const auto r=std::abs(s[i].a-baseline[i].a);
            const auto a=std::abs(s[i].a-exact(c[0],n,time*speed(c[1],c[2])));
            max_reference=std::max(max_reference,r);max_analytic=std::max(max_analytic,a);
            require(r<2e-14&&a<2e-14,"row solver or independent shifted slab mismatch");
        }
    }
    std::cout<<"M9 PASS: "<<g.count()*2*steps
             <<" cell-steps, forward/reverse, both signs and zero; row error="
             <<max_reference<<", analytic error="<<max_analytic<<'\n';
    return 0;
}
