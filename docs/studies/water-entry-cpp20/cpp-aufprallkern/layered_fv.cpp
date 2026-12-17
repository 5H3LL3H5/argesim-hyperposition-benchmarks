#include "viscous-stress/stress.hpp"
#include <algorithm>
#include <stdexcept>
#include <utility>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

// Port of the already verified fixed-interface Python layered_ns.py control.
// Dimensionless invariant problem, not an impact case or a dynamic interface.
namespace {
using Field=std::vector<double>;
constexpr double ra=1.204/998.2,ma=1.81e-5/(998.2*1.004e-6);
constexpr double eta=.5,G=.01,gravity=.75,dt=.001;
struct Tridiagonal {
    Field d,l,u;
    Tridiagonal(Field main,Field off):d(std::move(main)),l(off),u(std::move(off)){
        for(std::size_t j=0;j<u.size();++j){
            if(!(d[j]>0))throw std::domain_error("nonpositive pivot");
            l[j]/=d[j];d[j+1]-=l[j]*u[j];
        }
        if(!(d.back()>0))throw std::domain_error("nonpositive last pivot");
    }
    Field solve(Field b)const{
        for(std::size_t j=0;j<u.size();++j)b[j+1]-=l[j]*b[j];
        b.back()/=d.back();
        for(std::size_t j=u.size();j-->0;) b[j]=(b[j]-u[j]*b[j+1])/d[j];
        return b;
    }
};
double exact(double y){
    const auto c=G*(eta*eta+(1-eta*eta)/ma)/(2*(eta+(1-eta)/ma));
    const auto q=[&](double z){return c*z-.5*G*z*z;};
    return y<=eta?q(y):q(eta)+(q(y)-q(eta))/ma;
}
struct Report {double error,energy,impulse,hydro,numerical,dissipation;};
Report run(int n,bool arithmetic){
    const double dx=1./n;
    Field alpha(n),rho(n),mu(n),k(n+1),off(n-1),d(n),time_d(n),p(n+1),u(n);
    for(int i=0;i<n;++i){alpha[i]=i<n/2?1.:0.;rho[i]=ra+(1-ra)*alpha[i];mu[i]=ma+(1-ma)*alpha[i];}
    k[0]=2*mu.front()/dx;k[n]=2*mu.back()/dx;
    for(int i=1;i<n;++i)k[i]=aufprall::viscous::harmonic_face(mu[i-1],mu[i])/dx;
    if(arithmetic)k[n/2]=.5*(1+ma)/dx;
    for(int i=0;i<n;++i){d[i]=k[i]+k[i+1];time_d[i]=d[i]+rho[i]*dx/dt;if(i<n-1)off[i]=-k[i+1];}
    const Tridiagonal steady(d,off), transient(time_d,off);
    double max_energy=0,max_impulse=0,sum_num=0,sum_visc=0;
    for(int step=0;step<2000;++step){
        Field rhs(n);
        for(int i=0;i<n;++i)rhs[i]=rho[i]*dx*u[i]/dt+G*dx;
        auto v=transient.solve(rhs);
        double energy=0,impulse=0,work=0,viscous=0,numerical=0;
        for(int i=0;i<n;++i){
            const auto dv=v[i]-u[i],m=rho[i]*dx;
            energy+=.5*m*dv*(v[i]+u[i]); impulse+=m*dv;
            numerical+=.5*m*dv*dv; work+=dt*G*dx*v[i];
        }
        for(int i=0;i<=n;++i){
            const double jump=(i<n?v[i]:0.)-(i>0?v[i-1]:0.);
            viscous+=dt*k[i]*jump*jump;
        }
        max_impulse=std::max(max_impulse,std::abs(impulse-dt*(G-k[n]*v.back()-k[0]*v.front())));
        // Implicit Euler's exact algebraic damping is measured explicitly, not called viscosity.
        max_energy=std::max(max_energy,std::abs(energy-work+viscous+numerical));
        sum_num+=numerical;sum_visc+=viscous;u=std::move(v);
    }
    auto v=steady.solve(Field(n,G*dx));
    for(int i=n;i-->0;)p[i]=p[i+1]+gravity*rho[i]*dx;
    std::ofstream csv("layered-cpp-"+std::to_string(n)+(arithmetic?"-arithmetic":"")+".csv");
    csv.exceptions(std::ios::failbit|std::ios::badbit);
    csv<<std::setprecision(17)<<"y,alpha_water,p_leftface,p_rightface,u_t2,u_steady_FV,u_steady_exact_cellaverage\n";
    double q=dx/(2*std::sqrt(3.)),ss=0,rr=0,hydro=0;
    for(int i=0;i<n;++i){
        double y=(i+.5)*dx,ref=.5*(exact(y-q)+exact(y+q)),err=v[i]-ref;
        ss+=err*err;rr+=ref*ref;
        hydro=std::max(hydro,std::abs(p[i]-p[i+1]-gravity*rho[i]*dx));
        csv<<y<<','<<alpha[i]<<','<<p[i]<<','<<p[i+1]<<','<<u[i]<<','<<v[i]<<','<<ref<<'\n';
    }
    return {std::sqrt(ss/rr),max_energy,max_impulse,hydro,sum_num,sum_visc};
}
}
int main(){
    std::cout<<std::scientific<<std::setprecision(8);
    double previous=0;
    for(int n:{16,32,64}){
        const auto r=run(n,false);
        if((previous&&previous/r.error<3.5)||r.energy>1e-14||r.impulse>1e-14||
           r.hydro>1e-14||!(r.numerical>0&&r.dissipation>0))
            throw std::runtime_error("layered FV conservation or convergence regression");
        previous=r.error;
        std::cout<<"layered-fv N="<<n<<" steady_L2="<<r.error<<" momentum_residual="<<r.impulse
                 <<" energy_residual="<<r.energy<<" viscous_loss="<<r.dissipation
                 <<" backward_euler_damping="<<r.numerical<<'\n';
    }
    const auto bad=run(64,true);
    if(!(bad.error>3*previous))throw std::runtime_error("wrong interface viscosity escaped accuracy check");
    std::cout<<"layered-fv arithmetic counterexample steady_L2="<<bad.error<<'\n';
    return 0;
}
