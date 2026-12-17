#include "gather.hpp"
#include <iostream>
#include <cstdlib>
using namespace aufprall::departure;
namespace plic=aufprall::plic;
void require(bool v,const char* s){if(!v){std::cerr<<s<<'\n';std::exit(1);}}
template<class F> void reject(F f,const char* msg){
    try{f();}catch(const std::invalid_argument&){return;} require(false,msg);
}
int main(){
    const Cell period{4,2,2};
    const std::vector<double> fill{0.,.25,.75,1.};
    std::map<Cell,plic::Plane> planes;
    std::vector<Route> routes;
    for(int z=0;z<2;++z)for(int y=0;y<2;++y)for(int x=0;x<4;++x){
        const Cell c{x,y,z};
        planes.emplace(c,plic::reconstruct({1,0,0},fill[x]));
        const double a=x-.25,b=y;
        const Extrusion footprint{{{a,b},{a+1,b},{a+1,b+1},{a,b+1}},double(z),z+1.};
        routes.push_back({c,footprint,split_footprint(footprint,period)});
    }
    const auto g=gather(period,planes,routes);
    double total=0.;
    for(const auto& [c,v]:g.water){
        const int x=c[0],prev=(x+3)%4;
        const double expected=std::max(0.,fill[prev]-.75)+std::min(.75,fill[x]);
        require(std::abs(expected-v)<1e-14,"independent translated cell fill");
        require(std::abs(v+g.gas.at(c)-1.)<1e-14,"target phases");
        total+=v;
    }
    require(std::abs(total-8.)<1e-14,"global water volume");
    auto bad=routes;
    bad[1].footprint=bad[0].footprint;bad[1].slices=bad[0].slices;
    reject([&]{gather(period,planes,bad);},"equal-volume duplicated donor");
    bad=routes;bad[0].slices.pop_back();
    reject([&]{gather(period,planes,bad);},"absent donor slice");
    bad=routes;bad[1].target=bad[0].target;
    reject([&]{gather(period,planes,bad);},"duplicate receiver");
    auto missing=planes;missing.erase(Cell{0,0,0});
    reject([&]{gather(period,missing,routes);},"missing donor plane");
    std::cout<<"M8 PASS: 16 periodic target fills, water volume "<<total
             <<", four malformed exchanges rejected, no state clipping\n";
    return 0;
}
