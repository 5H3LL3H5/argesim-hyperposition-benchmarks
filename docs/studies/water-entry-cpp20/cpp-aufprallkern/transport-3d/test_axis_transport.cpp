#include "axis_transport.hpp"
#include <iomanip>
#include <iostream>
#include <limits>

using namespace aufprall::periodic_transport;
constexpr double rw=998.2,ra=1.204;
constexpr V carrier_v{.125,-.125,.25};
static double density(double a){return rw*a+ra*(1-a);}
static double cdf(double t) {
    if(t<=0)return 0;
    if(t>=3)return 1;
    auto c=[](double z){return z>0?z*z*z:0.;};
    return (c(t)-3*c(t-1)+3*c(t-2))/6;
}
static double exact(std::array<int,3> q,double shift,int n){
    double t=q[0]+q[1]+q[2],f=0;
    for(int k=-3;k<=4;++k) f+=cdf(k*n+16.25+shift-t)-cdf(k*n+5.25+shift-t);
    return f;
}
struct Balance {long double water=0,air=0,K=0;std::array<long double,3> p{};};
static Balance sums(std::span<const State> s){
    Balance b;
    for(const auto& v:s){
        b.water+=rw*v.a;b.air+=ra*(1-v.a);
        long double p2=0;
        for(int i=0;i<3;++i){b.p[i]+=v.p[i];p2+=static_cast<long double>(v.p[i])*v.p[i];}
        b.K+=.5L*p2/density(v.a);
    }
    return b;
}
int main() try {
    Grid g(24);std::cout<<std::scientific<<std::setprecision(9);
    std::size_t checks=0;
    const auto test=[&](bool v,const char* why){if(!v)throw std::runtime_error(why);++checks;};
    std::array<double,2> end_error{};
    for(std::size_t run=0;run<2;++run) {
        const double dt=run?.5:1.;
        std::vector<State> s(g.count());
        for(std::size_t i=0;i<s.size();++i){
            const auto a=exact(g.coord(i),0,g.n);
            s[i]={a,{density(a)*carrier_v[0],density(a)*carrier_v[1],density(a)*carrier_v[2]}};
        }
        const auto start=sums(s);
        auto unchanged=step_axis(g,s,0,0,rw,ra);
        for(std::size_t i=0;i<s.size();++i)test(unchanged.cells[i].a==s[i].a&&unchanged.cells[i].p==s[i].p,"identity zero-speed");
        double shift=0,maxalpha=0,maxvelocity=0;
        long double phase_error=0,impulse_error=0,energy_error=0;
        std::size_t fallbacks=0;
        for(int j=0;j<(run?24:12);++j)for(std::size_t d=0;d<3;++d){
            const auto c=dt*carrier_v[d];
            auto update=step_axis(g,s,d,c,rw,ra);s=std::move(update.cells);fallbacks+=update.gradient_fallbacks;
            shift+=c;
            for(std::size_t i=0;i<s.size();++i){
                maxalpha=std::max(maxalpha,std::abs(s[i].a-exact(g.coord(i),shift,g.n)));
                for(std::size_t k=0;k<3;++k)maxvelocity=std::max(maxvelocity,std::abs(s[i].p[k]/density(s[i].a)-carrier_v[k]));
            }
            const auto b=sums(s);
            phase_error=std::max({phase_error,std::abs(b.water-start.water),std::abs(b.air-start.air)});
            energy_error=std::max(energy_error,std::abs(b.K-start.K));
            for(int k=0;k<3;++k)impulse_error=std::max(impulse_error,std::abs(b.p[k]-start.p[k]));
        }
        long double l1=0;
        for(std::size_t i=0;i<s.size();++i)l1+=std::abs(s[i].a-exact(g.coord(i),shift,g.n));
        end_error[run]=static_cast<double>(l1/s.size());
        std::cout<<"stencil N=24 dt="<<dt<<" max_alpha="<<maxalpha<<" final_L1="<<end_error[run]
                 <<" max_velocity="<<maxvelocity<<" max_phase_mass="<<phase_error
                 <<" max_momentum="<<impulse_error<<" max_kinetic="<<energy_error
                 <<" gradient_fallbacks="<<fallbacks<<std::endl;
        test(maxalpha<1.e-10,"exact oblique phase profile");test(maxvelocity<1.e-10,"uniform velocity consistency");
        test(phase_error<1.e-7&&impulse_error<1.e-7&&energy_error<1.e-7,"phase, momentum and energy balances");
        test(fallbacks<s.size()*static_cast<std::size_t>((run?24:12)*3),"reconstruction coverage");
    }
    std::vector<State> bad(g.count(),{.5,{0,0,0}});
    bool rejected=false;
    try{(void)step_axis(g,bad,0,.2,rw,ra);}catch(const std::domain_error&){rejected=true;}
    test(rejected,"no invented orientation");
    rejected=false;
    try{(void)step_axis(g,bad,2,1.1,rw,ra);}catch(const std::invalid_argument&){rejected=true;}
    test(rejected,"CFL above one not allowed");
    std::cout<<"3D periodic directional tests "<<checks<<" checks passed\n";
    return 0;
} catch(const std::exception& e){std::cerr<<"3D transport FAIL "<<e.what()<<'\n';return 1;}
