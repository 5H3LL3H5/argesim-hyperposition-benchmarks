#include "fluid_gcl.hpp"
#include "../traction-check/sphere_traction.hpp"
#include <iostream>

using cp2::traction::Vec;
using cp2::traction::norm;
static double pressure(Vec x){
    // Affine + bilinear manufactured pressure, written on a stationary
    // Cartesian lattice. The volume integral of grad p equals sphere volume
    // times grad p(center). The cross term makes force vary with translation.
    return 17.+.5*x.x-.75*x.y+.25*x.z+2.*x.x*x.y;
}
struct Lattice{
    double h;
    double sample(Vec x,bool nearest)const{
        const std::array<double,3> c{x.x/h,x.y/h,x.z/h};
        std::array<int,3> lo{};std::array<double,3> f{};
        for(unsigned j=0;j<3;++j){
            lo[j]=static_cast<int>(std::floor(c[j]));f[j]=c[j]-lo[j];
        }
        if(nearest){
            return pressure({std::round(c[0])*h,std::round(c[1])*h,std::round(c[2])*h});
        }
        double p=0.;
        for(int i=0;i<8;++i){
            Vec a{(lo[0]+(i&1))*h,(lo[1]+((i>>1)&1))*h,(lo[2]+((i>>2)&1))*h};
            const double w=(i&1?f[0]:1.-f[0])*(i&2?f[1]:1.-f[1])*(i&4?f[2]:1.-f[2]);
            p+=w*pressure(a); // sensor values on the fixed lattice only
        }
        return p;
    }
};
int main()try{
    constexpr double R=.219,rho=998.2,dt=.03125;
    constexpr double vol=4.*std::numbers::pi_v<double>*R*R*R/3.;
    double force_error=0.,max_jump=0.,nearest_jump=0.,mass_defect=0.;
    unsigned changes=0;
    for(double h:{.125,.0625}){
        const int n=static_cast<int>(1./h);
        const cp2::moving::Grid g{{0,0,0},h,static_cast<std::size_t>(n),static_cast<std::size_t>(n),static_cast<std::size_t>(n)};
        const auto f=[&](double x,bool nearest){
            return cp2::traction::integrate({x,.4375,.5},R,48,100,{0,0,0},dt,
                [&](Vec a,Vec){return cp2::traction::Stress{Lattice{h}.sample(a,nearest),{}};}).pressure.force;
        };
        const auto ref=[](double x){return Vec{.5+2.*.4375,-.75+2.*x,.25}*(-vol);};
        // Include ordinary translation steps and near-identical offsets across
        // a grid plane. For nearest sampling, pick a crossing of a surface
        // quadrature point, not just the sphere centre.
        constexpr double eps=1.e-10;
        for(const auto x:{.375,.5,.625}){
            const auto v0=f(x-eps,false),v1=f(x+eps,false);
            force_error=std::max(force_error,norm(v0-ref(x-eps)));
            max_jump=std::max(max_jump,norm(v1-v0));
        }
        for(const int j:{2,5,11,19,25,32}){
            const double mu=-1.+(j+.5)*2./48.;
            const double dx=R*std::sqrt(1.-mu*mu)*std::cos(.5*2.*std::numbers::pi_v<double>/100.);
            const double x=std::round((.5+dx)/h-.5)*h+.5*h-dx;
            const auto v0=f(x-eps,false),v1=f(x+eps,false);
            max_jump=std::max(max_jump,norm(v1-v0));
            nearest_jump=std::max(nearest_jump,norm(f(x+eps,true)-f(x-eps,true)));
        }
        const auto d=cp2::moving::manufacture(g,{{.4375,.4375,.5},R},.125,24,rho,{0,0,0});
        long double before=0.,after=0.;
        for(const auto& c:d.cells){
            before+=rho*c.old_fluid;after+=rho*c.new_fluid;
            changes+=(c.old_fluid==0.)!=(c.new_fluid==0.);
        }
        mass_defect=std::max(mass_defect,static_cast<double>(std::abs(after-before)));
    }
    if(force_error>4e-5||max_jump>5e-10||nearest_jump<1e-8||mass_defect>1e-12||changes==0)
        throw std::runtime_error("crossing force/mass envelope or negative control failed");
    std::cout<<"M39 PASS: shifted sphere cut-volume mass defect "<<mass_defect
             <<" kg; force reference error "<<force_error<<" N; bounded interpolated jump "
             <<max_jump<<" N vs nearest "<<nearest_jump<<" N; "<<changes<<" coverage changes\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
