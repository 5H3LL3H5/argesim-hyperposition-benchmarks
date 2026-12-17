#include "physical_geometry.hpp"
#include <iostream>

using namespace aufprall::plic;
int main()try{
    // ∂x/∂y=.2, ∂x/∂z=-.1, ∂²x/∂y²=4 m^-1,
    // ∂²x/∂z²=-1 m^-1, ∂²x/∂y∂z=.5 m^-1 at origin.
    const auto graph=[](V w,bool flip){
        return [=](int x,int y,int z){
            constexpr double a=.28867513459481288225;
            double f=0.;
            for(double s:{-a,a})for(double t:{-a,a}){
                const auto Y=(y+s)*w[1],Z=(z+t)*w[2];
                const auto H=.125*w[0]+.2*Y-.1*Z+2.*Y*Y-.5*Z*Z+.5*Y*Z;
                f+=std::clamp(H/w[0]-x+.5,0.,1.)*.25;
            }
            return flip?1.-f:f;
        };
    };
    const auto expected=-((1.+.01)*4.-2.*.2*(-.1)*.5+(1.+.04)*(-1.))/std::pow(1.05,1.5);
    double maxcurv=0.,maxang=0.,badscale=0.,badangle=0.;
    for(V w:{V{.025,.0125,.05},V{.0125,.025,.01875},V{.01,.003125,.00625}}){
        for(bool flip:{false,true}){
            const auto n=estimate_normal(graph(w,flip),5);
            if(!n||n->axis!=0||!n->curvature_times_dx)throw std::runtime_error("graph stencil unresolved");
            const auto p=physical_geometry(*n,w);
            if(!p.curvature_m_inv)throw std::runtime_error("physical curvature missing");
            maxcurv=std::max(maxcurv,std::abs(*p.curvature_m_inv-(flip?-expected:expected)));
            badscale=std::max(badscale,std::abs(*n->curvature_times_dx/w[0]-(flip?-expected:expected)));
        }
        for(const auto deg:{68.,120.}){
            const auto a=deg*std::numbers::pi_v<double>/180.;
            const V physical{std::sin(a),std::cos(a),0};
            const V lattice{w[0]*physical[0],w[1]*physical[1],0};
            const NormalEstimate n{lattice,NormalMethod::centered,0,std::nullopt,std::nullopt};
            const auto p=physical_geometry(n,w);
            if(p.curvature_m_inv)throw std::runtime_error("invented fallback curvature");
            maxang=std::max(maxang,std::abs(through_liquid_angle(p.unit_normal,{0,1,0})-deg));
            badangle=std::max(badangle,std::abs(through_liquid_angle(lattice,{0,1,0})-deg));
        }
    }
    if(maxcurv>5e-12||maxang>1e-12||badscale<.5||badangle<5.)
        throw std::runtime_error("SI geometry or negative scaling control failed");
    bool failed=false;
    try{(void)physical_geometry({{1,0,0},NormalMethod::centered,0,std::nullopt,std::nullopt},{1,0,1});}
    catch(const std::invalid_argument&){failed=true;}
    if(!failed)throw std::runtime_error("zero width accepted");
    std::cout<<"M21 PASS: curvature error "<<maxcurv<<" 1/m, angle error "<<maxang
             <<" deg; isotropic shortcut errors "<<badscale<<" 1/m and "<<badangle<<" deg\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
