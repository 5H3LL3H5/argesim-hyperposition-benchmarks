#include "gather.hpp"
#include <iostream>
#include <cstdlib>
#include <iomanip>
using namespace aufprall::departure;
namespace plic=aufprall::plic;
static void insist(bool b){if(!b)throw std::runtime_error("M10 refinement/reversal test failed");}
static double v(double y){return 4.*y*(1.-y)*(2.*y-1.);}
static double forcing(double t){return 1.+t*t;}
static double interval(double x,double dx,double shift){
    double f=0.;
    for(int k=-2;k<=2;++k)
        f+=std::max(0.,std::min(x+dx,13./32+shift+k)-std::max(x,5./32+shift+k));
    return f/dx;
}
struct Errors{double geometric,upwind,geometric_return,upwind_return;};
static Errors test(int n,int steps){
    constexpr int q=2048;
    constexpr double T=.5, exact_time=T+T*T*T/3.;
    const Cell period{n,n,2};
    const double dt=T/steps;
    std::map<Cell,plic::Plane> planes;
    std::map<Cell,double> up;
    for(int z=0;z<2;++z)for(int y=0;y<n;++y)for(int x=0;x<n;++x){
        const Cell c{x,y,z};
        const auto f=interval(double(x)/n,1./n,0);
        const auto normal=(double(x)/n<.25)?-1.:1.;
        planes.emplace(c,plic::reconstruct({normal,0,0},f));
        up.emplace(c,f);
    }
    double s=0.;
    Errors e{};
    double terr=0.;
    for(int leg:{1,-1}){
        for(int k=0;k<steps;++k){
            const auto time=(leg==1?k:steps-1-k)*dt+.5*dt;
            const auto ds=leg*dt*forcing(time);
            s+=ds;
            auto next=up;
            for(const auto& [c,f]:up){
                const double a=n*ds*v((c[1]+.5)/n);
                auto d=c;d[0]+=a>=0.?-1:1;
                insist(std::abs(a)<=1.);
                next[c]=(1.-std::abs(a))*f+std::abs(a)*up.at(wrap(d,period));
            }
            up.swap(next);
        }
        if(leg==1){terr=std::abs(s-exact_time);insist(std::abs(terr-T*dt*dt/12.)<1e-14);} else insist(std::abs(s)<1e-14);
        // Characteristic front tracking maps original phase geometry through the
        // accumulated piecewise linear shear. It does not reconstruct each step.
        std::vector<Route> routes;
        for(const auto& [c,a]:up){
            (void)a;const auto [x,y,z]=c;
            const double b=x-n*s*v(double(y)/n),h=x-n*s*v((y+1.)/n);
            const Extrusion f{{{b,double(y)},{b+1.,double(y)},{h+1.,y+1.},{h,y+1.}},double(z),z+1.};
            routes.push_back({c,f,split_footprint(f,period)});
        }
        const auto g=gather(period,planes,routes);
        double eg=0.,eu=0.,volume_g=0.,volume_u=0.;
        for(const auto& [c,a]:g.water){
            double ex=0.;
            for(int j=0;j<q;++j){
                const double y=(c[1]+(j+.5)/q)/n;
                ex+=interval(double(c[0])/n,1./n,leg==1?exact_time*v(y):0.)/q;
            }
            eg+=std::abs(a-ex)/g.water.size();eu+=std::abs(up.at(c)-ex)/g.water.size();
            volume_g+=a/g.water.size();volume_u+=up.at(c)/g.water.size();
        }
        insist(std::abs(volume_g-.25)<1e-13&&std::abs(volume_u-.25)<1e-13);
        if(leg==1){e.geometric=eg;e.upwind=eu;}else {e.geometric_return=eg;e.upwind_return=eu;}
    }
    std::cout<<"N="<<n<<" dt="<<dt<<" geom="<<e.geometric<<" upwind="<<e.upwind
             <<" characteristic_time_error="<<terr<<" geom_return="<<e.geometric_return<<" upwind_return="<<e.upwind_return<<'\n';
    return e;
}
int main()try{
    std::cout<<std::scientific<<std::setprecision(9);
    const auto coarse=test(8,16),fine=test(16,16),fast=test(16,32);
    insist(fine.geometric<coarse.geometric/2.5);
    insist(std::abs(fast.geometric-fine.geometric)<.001);
    for(auto e:{coarse,fine,fast})
        insist(e.geometric<e.upwind&&e.geometric_return<1e-13&&e.upwind_return>1e-3);
    std::cout<<"M10 PASS: nonlinear signed shear, independent analytic characteristics, space/time and reversal comparisons\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
