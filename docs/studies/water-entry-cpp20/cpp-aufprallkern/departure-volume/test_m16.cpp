#include "gather.hpp"
#include <iostream>

using namespace aufprall::departure;
namespace plic=aufprall::plic;
int main()try {
    const Cell period{4,1,1};
    const V u{.125,-.25,.5};
    const double rw=998.2,rg=1.204,dv=.125;
    MixtureInput mix{rw,rg,dv,{}};
    std::vector<Route> routes;
    for(int x=0;x<4;++x){
        const Cell c{x,0,0};mix.velocity_m_s[c]=u;
        const Extrusion f{{{x-.25,0},{x+.75,0},{x+.75,1},{x-.25,1}},0,1};
        routes.push_back({c,f,split_footprint(f,period)});
    }
    double v_error=0.,max_relative=0.;long double p_error=0.,e_error=0.;
    std::map<Cell,plic::Plane> planes;
    for(int k:{12,24,40,48,52}){
        const double tiny=std::ldexp(1.,-k);
        const std::array<double,4> phase{tiny,1.-tiny,0.,1.};
        for(int x=0;x<4;++x)planes[{x,0,0}]=plic::reconstruct({1,0,0},phase[x]);
        const auto sol=gather(period,planes,routes,&mix);
        for(int x=0;x<4;++x){
            const Cell c{x,0,0};
            const long double prev=phase[(x+3)%4],cur=phase[x];
            const auto v=std::max(0.L,prev-.75L)+std::min(.75L,cur);
            const auto m=dv*(v*rw+(1.L-v)*rg);
            const auto got=sol.receiver_state.at(c);
            const auto err=std::abs(static_cast<long double>(sol.water.at(c))-v);
            v_error=std::max(v_error,static_cast<double>(err));
            if(x==0&&sol.water.at(c)<=.25)throw std::runtime_error("small liquid contribution lost too soon");
            if(x==1&&!(sol.gas.at(c)>=.25))throw std::runtime_error("gas complement unavailable");
            for(unsigned j=0;j<3;++j) p_error=std::max(p_error,
                std::abs(got.momentum_kg_m_s[j]-m*u[j]));
            const auto& p=got.momentum_kg_m_s;
            const auto kin=.5L*(static_cast<long double>(p[0])*p[0]+static_cast<long double>(p[1])*p[1]+static_cast<long double>(p[2])*p[2])/got.mass_kg;
            e_error=std::max(e_error,std::abs(kin-.5L*m*dot(u,u)));
        }
        // Verify minority volume itself, not just near-unity bulk mass.
        const Slice unit{{0,0,0},{0,0,0},{{{0,0},{1,0},{1,1},{0,1}},0,1}};
        const auto low=phases(unit,planes.at({0,0,0}));
        const auto high=phases(unit,planes.at({1,0,0}));
        const auto err=std::max(std::abs(low.water-tiny),std::abs(high.gas-tiny));
        max_relative=std::max(max_relative,err/tiny);
        if(err>std::ldexp(1.,-78)+tiny*1e-14)
            throw std::runtime_error("minority phase precision loss above absolute envelope");
    }
    if(v_error>3e-16||p_error>2e-14L||e_error>1e-14L)
        throw std::runtime_error("precision envelope failed");
    const Slice unit{{0,0,0},{0,0,0},{{{0,0},{1,0},{1,1},{0,1}},0,1}};
    const double tiny=std::ldexp(1.,-90);
    const auto unresolved=phases(unit,plic::reconstruct({1,0,0},tiny));
    if(unresolved.water/tiny<2.)throw std::runtime_error("resolution-limit negative control no longer applies");
    bool refused=false;
    for(auto& [cell,u1]:mix.velocity_m_s){(void)cell;u1[0]=1e308;}
    try{(void)gather(period,planes,routes,&mix);}catch(const std::domain_error&){refused=true;}
    if(!refused)throw std::runtime_error("double-representation overflow accepted");
    std::cout<<"M16 PASS: phases down to 2^-52, volume error "<<v_error<<", momentum error "
             <<p_error<<" kg m/s, energy error "<<e_error<<" J, minority relative error "<<max_relative
             <<"; 2^-90 fit ratio "<<unresolved.water/tiny<<"; overflow refused\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
