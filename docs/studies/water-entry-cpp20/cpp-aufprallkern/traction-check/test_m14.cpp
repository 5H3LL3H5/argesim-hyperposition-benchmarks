#include "sphere_traction.hpp"
#include "../pressure_mac.hpp"
#include <iostream>

using namespace cp2::traction;
int main() try {
    constexpr double r=.0286,dt=.01;constexpr Vec shift{.8,-1.2,.3},center{.3,-.25,.78};
    const auto body=[&](double p0){
        return integrate(center,r,48,96,{-1,1,1},dt,[&](Vec,Vec local){
            return Stress{p0+dot(shift,local),{}};
        });
    };
    const auto ref=body(0.);
    const auto actual=body(128.);
    const auto rest=integrate(center,r,48,96,{-1,1,1},dt,[](Vec,Vec){return Stress{128.,{}};});
    const auto exact=shift*(-4.*std::numbers::pi_v<double>*r*r*r/3.);
    const double b=norm(actual.pressure.force-ref.pressure.force);
    if(b>1e-14||norm(rest.pressure.force)>1e-14||norm(ref.pressure.force-exact)>4e-8||
       norm(actual.body.angular_about_origin-ref.body.angular_about_origin)>1e-15)
        throw std::runtime_error("pressure gauge changed closed body wrench");
    constexpr Grid g{5,4,3,.125};
    Field rho(g.n()),p(g.n()),pp(g.n());
    for(std::size_t i=0;i<g.n();++i){
        rho[i]=i%2?998.2:1.204;
        p[i]=static_cast<double>(i%7)*.25;pp[i]=p[i]+128.;
    }
    const auto beta=mobility(g,rho);
    const auto a=grad_flux(g,beta,p),c=grad_flux(g,beta,pp);
    double d=0.;for(unsigned j=0;j<3;++j)for(std::size_t i=0;i<g.n();++i)
        d=std::max(d,std::abs(a[j][i]-c[j][i]));
    if(d!=0.||maxabs(a[0])==0.)throw std::runtime_error("nontrivial MAC gauge invariance failed");
    // Open/one-sided patch is not a closed body: on the upper hemisphere
    // integral n_z dA = pi r^2. The offset alone therefore changes its force.
    double upper=0.;constexpr int n=48;
    for(int i=0;i<n;++i)upper-=128.*(i+.5)/n*(2.*std::numbers::pi_v<double>*r*r/n);
    if(std::abs(upper+128.*std::numbers::pi_v<double>*r*r)>1e-15||std::abs(upper)<.1)
        throw std::runtime_error("open patch negative control failed");
    std::cout<<"M14 PASS: MAC interface gradient offset defect "<<d
             <<", closed sphere force defect "<<b<<" N; open hemisphere change "<<upper<<" N\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
