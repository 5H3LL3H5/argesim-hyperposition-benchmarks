#include "stress.hpp"
#include <iostream>

using namespace aufprall::viscous;
static void check(bool b){if(!b)throw std::runtime_error("M18 stress oracle mismatch");}
int main()try{
    const auto normal=[](V x){return V{.75*x[0],-.75*x[1],0};};
    const auto mu_n=[](V x){return 1.+.25*x[0]+.5*x[1];};
    const auto shear=[](V x){return V{.5*x[1]+.125*x[1]*x[1],0,0};};
    const auto mu_s=[](V x){return 1.+.25*x[1];};
    unsigned numbers=0;
    for(double h:{.25,.125,.0625,.03125})
        for(double x:{.25,.375,.5,.75})for(double y:{.25,.375,.5,.75}){
            const auto q=V{x,y,.5};
            const auto normal_s=midpoint(q,h,normal,mu_n);
            const auto normal_d=divergence(q,h,normal,mu_n);
            check(normal_s[0][0]==1.5*mu_n(q)&&normal_s[1][1]==-1.5*mu_n(q));
            check(normal_s[0][1]==0.&&normal_s[1][0]==0.&&normal_s[2][2]==0.);
            check(normal_d==V{.375,-.75,0});
            const auto shear_s=midpoint(q,h,shear,mu_s);
            const auto shear_d=divergence(q,h,shear,mu_s);
            check(shear_s[0][1]==mu_s(q)*(.5+.25*y)&&shear_s[1][0]==shear_s[0][1]);
            check(shear_s[0][0]==0.&&shear_s[1][1]==0.&&shear_s[2][2]==0.);
            check(shear_d==V{.375+.125*y,0,0});
            numbers+=6;
        }
    // A rigid-body rotation has an antisymmetric velocity gradient and no
    // viscous stress; a raw gradient would produce nonzero shear traction.
    constexpr T rotation{{V{0,-1.,0},V{1.,0,0},V{0,0,0}}};
    check(cauchy(rotation,2.)==T{});
    bool bad=false;try{(void)cauchy(rotation,0.);}catch(const std::invalid_argument&){bad=true;}
    check(bad);
    std::cout<<"M18 PASS: "<<numbers<<" normal/shear stress oracles; rotation and invalid viscosity controls\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
