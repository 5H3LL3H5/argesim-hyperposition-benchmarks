#include "phase_transport.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <string_view>

using namespace aufprall;
static constexpr double rw=998.2,ra=1.204,tol=1.e-12;
static int checks=0;
static void check(bool truth,std::string_view message) {
    ++checks; if(!truth)throw std::runtime_error(std::string(message));
}
bool almost(double a,double b,double e=tol) {return std::abs(a-b)<=e;}
template<class Ex,class Func>
bool throws(Func f) {try{f();}catch(const Ex&){return true;}return false;}

int main() {
    // Deforming two-cell control volume: fluid phase ratio and velocity stay uniform.
    const std::array<double,3> v{2.,-3.,.5};
    auto cell=[&](double vol,double water){
        const double mass=rw*water+ra*(vol-water);
        return Cell{vol,water,{mass*v[0],mass*v[1],mass*v[2]}};
    };
    const std::vector<Cell> old{cell(1.,.25),cell(1.,.25)};
    const std::vector<double> newvol{.75,1.25};
    const std::vector<Face> face{{0,1,.25,.0625,v}};
    auto next=step(old,newvol,face,rw,ra,tol);
    check(almost(next[0].water+next[1].water,.5),"water");
    check(almost(next[0].vol+next[1].vol-next[0].water-next[1].water,1.5),"air");
    for(std::size_t i=0;i<2;++i){
        check(almost(next[i].water/next[i].vol,.25),"constant phase under mesh motion");
        const auto exact=cell(next[i].vol,.25*next[i].vol);
        for(std::size_t q=0;q<3;++q)check(almost(next[i].momentum[q],exact.momentum[q]),"uniform velocity");
    }
    for(std::size_t q=0;q<3;++q)check(almost(next[0].momentum[q]+next[1].momentum[q],old[0].momentum[q]+old[1].momentum[q]),"global momentum");
    check(throws<std::domain_error>([&]{(void)step(old,std::vector<double>{1.,1.},face,rw,ra,tol);}),"reject geometric mismatch");
    check(throws<std::invalid_argument>([&]{(void)step(old,newvol,std::vector<Face>{{0,1,.25,-.01,v}},rw,ra,tol);}),"reject mismatched sign");
    check(throws<std::invalid_argument>([&]{(void)step(old,newvol,std::vector<Face>{{0,1,.25,.3,v}},rw,ra,tol);}),"reject phase excess at face");
    const std::vector<Cell> oversweep{cell(1.,.25),cell(1.,.75)};
    const std::vector<Face> invalid_periodic{{0,1,.5,.5,v},{1,0,.5,.5,v}};
    check(throws<std::domain_error>([&]{(void)step(oversweep,std::vector<double>{1.,1.},invalid_periodic,rw,ra,tol);}),"reject donor oversweep even when net change is zero");
    auto bad=face; bad.front().velocity[0]=std::numeric_limits<double>::quiet_NaN();
    check(throws<std::invalid_argument>([&]{(void)step(old,newvol,bad,rw,ra,tol);}),"reject NaN");

    // Independent exact geometric fluxes for a translating slab in a periodic row.
    // These are analytic inputs, not a reconstruction from an arbitrary interface.
    constexpr int n=32, steps=256;
    auto length=[](double a,double b,double shift) {
        double value=0.;
        for(int p=-4;p<=4;++p) {
            const double l=4.+shift+32.*p;
            value+=std::max(0.,std::min(b,l+8.)-std::max(a,l));
        }
        return value;
    };
    for(int dir:{-1,1}) {
        const double C=dir*3./16.;
        std::vector<Cell> x;
        std::vector<double> volumes(n,1.);
        const auto state=[&](int i,double shift){
          const double vv=length(i,i+1.,shift);
          return Cell{1.,vv,{C*(rw*vv+ra*(1-vv)),0.,0.}};
        };
        for(int i=0;i<n;++i)x.push_back(state(i,0.));
        double max_phase=0.,max_mom=0.,max_volume=0.;
        for(int t=0;t<steps;++t){
            std::vector<Face> flux;
            for(int i=0;i<n;++i){
                const double b=i+1.;
                const double liquid=C>0?length(b-C,b,C*t):-length(b,b-C,C*t);
                flux.push_back(Face{static_cast<std::size_t>(i),static_cast<std::size_t>((i+1)%n),C,liquid,{C,0.,0.}});
            }
            x=step(x,volumes,flux,rw,ra,tol);
            double water=0.;
            for(int i=0;i<n;++i) {
                const auto e=state(i,C*(t+1));
                max_phase=std::max(max_phase,std::abs(e.water-x[i].water));
                max_mom=std::max(max_mom,std::abs(e.momentum[0]-x[i].momentum[0]));
                water+=x[i].water;
            }
            max_volume=std::max(max_volume,std::abs(water-8.));
        }
        check(max_phase<tol,"analytic periodic slab");
        check(max_mom<tol,"analytic consistency of phase and momentum");
        check(max_volume<tol,"conservative periodic slab");
        std::cout<<"C="<<C<<" steps="<<steps<<" max_phase_error="<<max_phase
                 <<" max_momentum_error="<<max_mom<<" max_water_volume_error="<<max_volume<<"\n";
    }
    std::cout<<"PASS: "<<checks<<" assertions\n";
    return 0;
}
