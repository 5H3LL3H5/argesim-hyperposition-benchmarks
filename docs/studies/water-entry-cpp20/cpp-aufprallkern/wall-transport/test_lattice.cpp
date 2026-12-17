#include "lattice.hpp"
#include <iostream>
using namespace sealed;
int main(){
    const Grid g({6,5,4},.125);
    V a(g.size(),0.),u(g.edges.size()),r(g.size(),1.);
    for(std::size_t i=0;i<u.size();++i)u[i]=1e-5*std::sin(.771*i);
    auto p=project(g,r,u,.01);
    for(auto& q:p.flux)q*=.01/g.h;
    const auto fixed=reconcile_graph(g,p.flux);
    const auto state=upwind(g,a,fixed.flux);
    if(state.alpha!=a||state.max_gcl!=0.||state.air_delta!=0.||!(fixed.max_change>0.))
        throw std::runtime_error("exact gas control");
    std::fill(a.begin(),a.end(),1.);
    const auto liquid=upwind(g,a,fixed.flux);
    if(liquid.alpha!=a||liquid.max_gcl!=0.||liquid.water_delta!=0.)
        throw std::runtime_error("exact water control");
    auto wrong=p.flux;wrong[0]+=.01;
    try{(void)reconcile_graph(g,wrong);}
    catch(const std::domain_error&){
        std::cout<<"largest explicit face correction="<<double(fixed.max_change)<<" exact GCL="<<double(state.max_gcl)<<"\n";
        return 0;
    }
    throw std::runtime_error("bad unprojected flow accepted");
}
