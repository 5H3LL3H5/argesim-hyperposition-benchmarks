#include "viscosity.hpp"
#include <iostream>
#include <iomanip>
#include <numbers>
int main(){
    using namespace wall_viscous;
    const Grid g({5,5,19},.02);
    const double dt=.01,mu0=.001,rho0=1.;
    const Walls closed_tangent={false,false,false,false,true,true};
    V u(g.size()),rho(g.size(),rho0),mu(g.size(),mu0);
    const auto pi=std::numbers::pi_v<double>;
    for(std::size_t i=0;i<g.size();++i){
        auto z=i/(g.n[0]*g.n[1]);u[i]=std::sin(pi*(z+.5)/g.n[2]);
    }
    const auto r=diffuse(g,u,rho,mu,closed_tangent,dt);
    const double factor=1.-4.*dt*mu0/rho0/(g.h*g.h)*std::pow(std::sin(pi/(2*g.n[2])),2);
    double err=0.;for(std::size_t i=0;i<g.size();++i)err=std::max(err,std::abs(r.u[i]-factor*u[i]));
    if(err>1e-14||std::abs(r.closure)>1e-17||r.after>=r.before||r.viscous_loss<=0.||r.time_residual<=0.)
        throw std::runtime_error("analytic mode verification failed");
    for(std::size_t i=0;i<g.size();++i)if(i<g.size()/2){rho[i]=998.2;mu[i]=.001;}else{rho[i]=1.204;mu[i]=.000018;}
    const auto v=diffuse(g,u,rho,mu,closed_tangent,dt);
    if(!(v.after<v.before)||std::abs(v.closure)>1e-15||v.viscous_loss<=0.)
        throw std::runtime_error("two-material energy control");
    const auto same=diffuse(g,V(g.size(),1.),rho,mu,Walls{},dt);
    if(same.before!=same.after||same.viscous_loss!=0.||same.time_residual!=0.)
        throw std::runtime_error("constant with zero flux changed");
    bool rejected=false;try{(void)diffuse(g,u,rho,mu,closed_tangent,1000.);}catch(const std::domain_error&){rejected=true;}
    if(!rejected)throw std::runtime_error("unstable time step accepted");
    std::cout<<std::setprecision(12)<<"analytic_error="<<err<<" viscous_loss="<<double(r.viscous_loss)
             <<" explicit_time_residual="<<double(r.time_residual)<<" closure="<<double(r.closure)
             <<" two_material_closure="<<double(v.closure)<<"\n";
}
