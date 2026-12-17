#include "step.hpp"
#include <iostream>
#include <iomanip>
using namespace tensor;
int main(){
    const Grid g({6,5,4},.1);const Tensor t(g);
    V u(g.edges.size()),rho(g.size()),mu(g.size());
    for(std::size_t i=0;i<mu.size();++i){mu[i]=i%2?.001:.000018;rho[i]=i%2?998.2:1.204;}
    for(std::size_t i=0;i<u.size();++i)u[i]=.02*std::sin(.22*i);
    std::cout<<std::setprecision(12);
    auto first=advance(t,u,rho,mu,.001);
    for(double dt:{static_cast<double>(.9L*first.dt_bound),static_cast<double>(.45L*first.dt_bound)}){
        auto a=advance(t,u,rho,mu,dt);
        if(!(a.after<a.before&&a.physical_loss>0&&a.splitting_defect>0)||
           std::abs(a.closure)>1e-16*a.before)throw std::runtime_error("energy identity");
        std::cout<<"dt="<<dt<<" max_proved="<<double(a.dt_bound)<<" physical_loss="<<double(a.physical_loss)
                 <<" numerical_remainder="<<double(a.splitting_defect)<<" closure="<<double(a.closure)<<"\n";
    }
    bool threw=false;
    try{(void)advance(t,u,rho,mu,static_cast<double>(1.01L*first.dt_bound));}catch(const std::domain_error&){threw=true;}
    if(!threw)throw std::runtime_error("unstable step accepted");
}
