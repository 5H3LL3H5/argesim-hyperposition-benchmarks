#include "step.hpp"
#include <iostream>
using namespace tensor;
static void check(bool b,const char* s){if(!b)throw std::runtime_error(s);}
int main(){
    const Grid g({2,2,2},1.);
    const Tensor t(g);
    V u(g.edges.size(),.1),mu(g.size(),1.),rho(g.size(),7.);
    const auto probe=advance(t,u,rho,mu,.125);
    const auto safe=probe.dt_usable;
    check(safe>0&&static_cast<L>(safe)<=probe.dt_bound,"safe bound");
    check(advance(t,u,rho,mu,safe).after<probe.before,"operator admits advertised bound");
    check(usable_dt(2.L)==.5,"exact limit");
    if constexpr(std::numeric_limits<L>::digits>std::numeric_limits<double>::digits){
        const auto up=static_cast<double>(probe.dt_bound);
        check(up==0x1.2aaaaaaaaaaabp-1&&safe==std::nextafter(up,0.),"bracket 7/12");
        bool threw=false;
        try{(void)advance(t,u,rho,mu,up);}catch(const std::domain_error&){threw=true;}
        check(threw,"nearest rounding stays rejected");
    }
    for(L x:{-1.L,0.L,std::numeric_limits<L>::infinity(),std::numeric_limits<L>::quiet_NaN()}){
        bool threw=false;try{(void)usable_dt(x);}catch(const std::invalid_argument&){threw=true;}
        check(threw,"invalid stiffness accepted");
    }
    std::cout<<std::hexfloat<<"admitted_dt="<<safe<<" next="<<std::nextafter(safe,INFINITY)<<'\n';
}
