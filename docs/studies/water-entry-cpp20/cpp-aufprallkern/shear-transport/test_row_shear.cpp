#include "row_shear.hpp"
#include "../pressure_mac.hpp"
#include <iomanip>
#include <fstream>
#include <iostream>

using namespace aufprall::row_shear;
static constexpr double rw=998.2,ra=1.204;
static double rho(double a){return rw*a+ra*(1-a);}
static double flow(int y,int z,int n){
    if(y<n/4)return 0;
    if(y<n/2)return .125;
    return z<n/2?-.1875:.0625;
}
static double analytic(int ix,int n,double shift){
    const auto lo=5./32+shift,hi=13./32+shift;
    const auto a=double(ix)/n,b=double(ix+1)/n;
    double f=0;
    for(int k=-2;k<=2;++k)f+=std::max(0.,std::min(b,hi+k)-std::max(a,lo+k))*n;
    return f;
}
using Ledger=std::array<long double,6>;
static Ledger energy(std::span<const State> s,int n){
    Ledger r{};
    const auto dv=1.L/(n*n*n);
    for(const auto& v:s){
        r[0]+=rw*v.a*dv; r[1]+=ra*(1-v.a)*dv;
        long double p2=0;
        for(std::size_t d=0;d<3;++d){
            r[d+2]+=v.p[d]*dv; p2+=static_cast<long double>(v.p[d])*v.p[d];
        }
        r[5]+=.5L*p2*dv/rho(v.a);
    }
    return r;
}
int main() try {
    std::size_t checks=0;
    auto req=[&](bool ok,const char* why){if(!ok)throw std::runtime_error(why);++checks;};
    std::cout<<std::scientific<<std::setprecision(9);
#ifdef WATER_EXPORT_SHEAR
    std::ofstream csv("shear_profiles_cpp.csv");
    csv.exceptions(std::ios::failbit|std::ios::badbit);
    csv<<std::setprecision(17)<<"N,dt,leg,x,y,z,alpha,velocity_tracer_x\n";
#endif
    for(int n:{16,32})for(double dt:{1./16,1./32}){
        const aufprall::periodic_transport::Grid g(n);
        const ::Grid m{n,n,n,1./n};
        const auto count=g.count();
        std::vector<State> s(count);std::vector<double> cfl(count),densities(count);
        Faces u{Field(count),Field(count,0),Field(count,0)};
        for(std::size_t i=0;i<count;++i){
            const auto q=g.coord(i);const auto a=analytic(q[0],n,0);
            const auto f=flow(q[1],q[2],n);
            cfl[i]=f*dt*n;
            s[i]={a,{rho(a)*f,0,0}};
            u[0][i]=f;densities[i]=rho(a);
        }
        const auto projected=project(m,densities,u,dt);
        req(maxabs(div(m,projected.flux))==0.,"discrete divergence");
        for(std::size_t i=0;i<count;++i)
            req(projected.flux[0][i]*dt*n==cfl[i],"projection-to-local face CFL");
        const auto initial=s;const auto initial_ledger=energy(s,n);
        double max_alpha=0,max_u=0,return_alpha=0;
        Ledger max_error{};
        const int steps=static_cast<int>(1/dt);
        for(int pass=0;pass<2;++pass){
            if(pass==1)for(auto& x:cfl)x=-x;
            for(int step=1;step<=steps;++step){
                s=sweep(g,s,cfl,rw,ra);
                const double elapsed=step*dt;
                const double t=pass?1.-elapsed:elapsed;
                for(std::size_t i=0;i<count;++i){
                    const auto q=g.coord(i);
                    const auto f=flow(q[1],q[2],n);
                    max_alpha=std::max(max_alpha,std::abs(s[i].a-analytic(q[0],n,t*f)));
                    // Reversal is of imposed advection. The original passive impulse
                    // tracer is not flipped, so its nominal per-row values remain the same.
                    max_u=std::max(max_u,std::abs(s[i].p[0]/rho(s[i].a)-f));
                }
                const auto budget=energy(s,n);
                for(std::size_t d=0;d<budget.size();++d)max_error[d]=std::max(max_error[d],std::abs(budget[d]-initial_ledger[d]));
            }
#ifdef WATER_EXPORT_SHEAR
            for(int z:{0,n/2})for(int y=0;y<n;++y)for(int x=0;x<n;++x){
                const auto& cell=s[g.id(x,y,z)];
                csv<<n<<','<<dt<<','<<pass<<','<<x<<','<<y<<','<<z<<','<<cell.a<<','<<cell.p[0]/rho(cell.a)<<'\n';
            }
#endif
        }
        for(std::size_t i=0;i<count;++i)return_alpha=std::max(return_alpha,std::abs(s[i].a-initial[i].a));
        req(max_alpha<1.e-12&&return_alpha<1.e-12,"independent analytic deformed slab and return");
        req(max_u<1.e-12,"mass-consistent local momentum");
        req(std::ranges::all_of(max_error,[](long double v){return v<1.e-10L;}),"separate mass, momentum, energy balances");
        std::cout<<"N="<<n<<" dt="<<dt<<" max_alpha="<<max_alpha<<" return_alpha="<<return_alpha
                 <<" max_velocity_tracer_error="<<max_u<<" water_kg="<<max_error[0]<<" air_kg="<<max_error[1]
                 <<" px_kgm_s="<<max_error[2]<<" kinetic_J="<<max_error[5]<<'\n';
        if(n==16&&dt==1./16){
            auto rejects=[&](auto x,auto c){try{(void)sweep(g,x,c,rw,ra);}catch(const std::domain_error&){return true;}return false;};
            auto bad=cfl;bad[0]=.01;
            req(rejects(initial,bad),"reject longitudinal variation instead of applying incorrect GCL");
            bad=cfl;std::ranges::fill(bad,.1);
            auto x=initial;auto id=g.id(3,0,0);x[id].a=.5;x[g.neighbor(id,0,1)].a=.5;
            req(rejects(x,bad),"reject unresolved thick transition");
            std::ranges::fill(bad,1.0001);
            req(rejects(initial,bad),"reject excessive CFL");
        }
    }
    std::cout<<"PASS: "<<checks<<" analytic/rejection assertions on spatially variable linewise advection.\n";
    return 0;
}catch(std::exception const& e){std::cerr<<"shear-control FAIL: "<<e.what()<<'\n';return 1;}
