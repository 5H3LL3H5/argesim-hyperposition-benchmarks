#include "../wall-pressure/sealed.hpp"
#include <iostream>
using namespace sealed;
int main(){
    const Grid g({6,5,4},.1);
    V rho(g.size());
    for(std::size_t i=0;i<rho.size();++i)rho[i]=i%3?998.2:1.204;
    auto b=beta(g,rho);
    V u(b.size());
    double ratio=0.;
    for(unsigned mask=0;mask<64;++mask){
        for(int i=0;i<6;++i)u[(17*i+5)%u.size()]=(mask&(1u<<i)?1.:-1.)*(i+1)*1e-6;
        auto p=project(g,rho,u,.002);
        double E0=0.,E1=0.;
        for(std::size_t i=0;i<u.size();++i){E0+=u[i]*u[i]/b[i];E1+=p.flux[i]*p.flux[i]/b[i];}
        if(E1>E0*(1.+1e-10)||p.divmax>1e-12)throw std::runtime_error("Hodge nonexpansion failure");
        ratio=std::max(ratio,E1/E0);
    }
    std::cout<<"checked sign vertices=64 maximum weighted energy ratio="<<ratio<<"\n";
}
