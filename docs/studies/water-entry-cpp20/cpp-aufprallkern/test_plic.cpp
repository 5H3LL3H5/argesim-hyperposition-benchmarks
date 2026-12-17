#include "plic.hpp"
#include "phase_transport.hpp"
#include <iostream>
#include <limits>
#include <iomanip>
#include <random>
using namespace aufprall::plic;
const V orig{0,0,0}, unit{1,1,1};
int main(){
    std::size_t nchecks=0;
    const auto req=[&](bool ok,const char* why){if(!ok) throw std::runtime_error(why);++nchecks;};
    const auto close=[&](double a,double b,double e,const char* why){req(std::abs(a-b)<=e,why);};
    close(swept_volume({{1,1,1},.5},orig,unit),1./48,1e-15,"simplex volume");
    close(swept_volume({{1,1,1},1.5},orig,unit),.5,1e-15,"diagonal half");
    close(swept_volume({{1,1,0},.5},orig,unit),.125,1e-15,"triangular prism");
    close(swept_volume({{-1,1,0},-.5},orig,unit),.125,1e-15,"reflection");
    close(axis_flux(reconstruct({1,0,0},.9),0,.25),.15,1e-15,"positive sweep");
    close(axis_flux(reconstruct({1,0,0},.1),0,-.25),-.1,1e-15,"negative sweep");
    close(donor_flux({1,2,-3},.3,1,1.),.3,0,"full cell sweep");
    std::mt19937_64 g(42643);
    std::uniform_real_distribution<double> dir(-1,1), occ(0,1);
    double max_err=0;
    for(int i=0;i<400;++i){
        V d{dir(g),dir(g),dir(g)};
        if(i%11==0) d[0]*=1e-14;
        for(double f:{0.,1.,1e-12,1-1e-12,occ(g)}) {
            const auto p=reconstruct(d,f);
            const auto rec=swept_volume(p,orig,unit);
            close(rec,f,8e-15,"recovered volume");
            max_err=std::max(max_err,std::abs(rec-f));
            const auto rev=reconstruct({-d[0],-d[1],-d[2]},1-f);
            const auto k=static_cast<std::size_t>(i%3);
            const double s=occ(g);
            for(double c:{s,-s}) {
                const auto fl=axis_flux(p,k,c);
                req(std::abs(fl)<=s+2e-15 && std::abs(fl)<=rec+2e-15 &&
                    s-std::abs(fl)<=1-rec+2e-15,"sweep bounds");
                close(fl+axis_flux(rev,k,c),c,8e-15,"complement flux");
            }
        }
    }
    // Translation of oblique periodic liquid slab: independent analytic
    // triangular quadrature formula; no PLIC routine used for exact reference.
    const auto analytic=[](double t,double b,double d){
        const auto sq=[](double z){return z>0? z*z:0.;};
        if(t<=0) return 0.;
        if(t>=b+d) return 1.;
        return (sq(t)-sq(t-b)-sq(t-d)+sq(t-b-d))/(2*b*d);
    };
    constexpr int m=16;
    constexpr double b=.375;
    auto exact=[&](int i,double shift){
        // Integrate over z analytically: plane is invariant in z.
        return analytic(10.5+shift-i,1,b)-analytic(4.375+shift-i,1,b);
    };
    double max_transport=0;
    for(double cfl:{.125,-.125}){
        std::vector<aufprall::Cell> state;
        std::vector<double> volume(m,1);
        for(int i=0;i<m;++i){
            const auto w=exact(i,0);
            state.push_back({1,w,{cfl*(1+999*w),0,0}});
        }
        auto sum=[&](auto field){double t=0; for(auto c:state)t+=field(c);return t;};
        auto w0=sum([](auto c){return c.water;});
        auto p0=sum([](auto c){return c.momentum[0];});
        for(int j=1;j<=16;++j){
            std::vector<aufprall::Face> faces;
            for(int i=0;i<m;++i) {
                int next=(i+1)%m;
                int donor=cfl>0?i:next;
                double f=state[donor].water;
                if(f<0||f>1) throw std::runtime_error("invalid VOF input before reconstruction");
                const bool trailing=donor < 7;
                const auto flux=donor_flux(trailing?V{-1,-b,0}:V{1,b,0},f,0,cfl);
                faces.push_back({static_cast<std::size_t>(i),static_cast<std::size_t>(next),cfl,flux,{cfl,0,0}});
            }
            state=aufprall::step(state,volume,faces,1000,1,1e-13);
            for(int i=0;i<m;++i){
                req(state[i].water>=0 && state[i].water<=1,"strict fill bounds");
                const auto f=exact(i,j*cfl);
                close(state[i].water,f,1e-13,"oblique slab translation");
                max_transport=std::max(max_transport,std::abs(state[i].water-f));
            }
            close(sum([](auto c){return c.water;}),w0,2e-14,"mass");
            close(sum([](auto c){return c.momentum[0];}),p0,2e-12,"momentum");
        }
    }
    const auto rejects=[&](auto call){try{call();}catch(const std::invalid_argument&){return true;}return false;};
    req(rejects([]{reconstruct({0,0,0},.5);}),"zero normal");
    req(rejects([]{reconstruct({1,0,0},-1e-3);}),"bad fill");
    req(rejects([]{reconstruct({1,0,0},std::numeric_limits<double>::quiet_NaN());}),"NaN fill");
    req(rejects([]{axis_flux({{1,0,0},.5},3,.1);}),"bad axis");
    req(rejects([]{axis_flux({{1,0,0},.5},0,1.001);}),"nonlocal donor CFL");
    req(rejects([]{swept_volume({{1,0,0},.5},{.6,0,0},{.5,1,1});}),"bad subbox");
    std::cout<< std::scientific << std::setprecision(6) << "PLIC " << nchecks
             << " checks passed; max reconstruction " << max_err
             << ", max transported alpha error " << max_transport << '\n';
    return 0;
}
