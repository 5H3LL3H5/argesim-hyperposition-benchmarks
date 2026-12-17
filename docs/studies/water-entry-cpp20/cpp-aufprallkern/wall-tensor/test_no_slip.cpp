#include "step.hpp"
#include <iostream>
#include <numbers>
using namespace tensor;
static void check(bool b,const char* s){if(!b)throw std::runtime_error(s);}
int main(){
    const double pi=std::numbers::pi_v<double>;
    double last=0;
    for(const int n:{8,16,32}){
        const double h=1./n;
        Grid g({n,n,n},h);
        Tensor t(g,TangentialWall::no_slip), slip(g);
        V u(g.edges.size()),mu(g.size(),1.),rho(g.size(),1.);
        const auto sx=std::size_t(n),sz=sx*sx;
        for(std::size_t e=0;e<u.size();++e){
            auto [i,j]=g.edges[e];
            if(j-i==1)u[e]=std::sin(pi*(i%sx+1)*h)*std::sin(pi*((i/sx)%sx+.5)*h)*std::sin(pi*(i/sz+.5)*h);
        }
        auto a=assemble(t,u,mu);
        auto b=assemble(slip,u,mu);
        check(a.dissipation>b.dissipation,"wall adds dissipation");
        check(std::abs(a.closure)<1e-14L*a.dissipation,"energy closure");
        const double lam=16*std::pow(std::sin(pi*h/2)/h,2);
        double defect=0,err=0;
        for(std::size_t e=0;e<u.size();++e){
            auto [i,j]=g.edges[e];
            if(j-i!=1)continue;
            const auto v=a.force[e]/(h*h*h);
            defect=std::max(defect,std::abs(v+lam*u[e]));
            err=std::max(err,std::abs(v+4*pi*pi*u[e]));
        }
        check(defect<5e-12,"exact discrete mode incl. tangent-wall corners");
        if(last>0)check(last/err>3.8&&last/err<4.2,"second order in isolated constant-mu control");
        last=err;
        auto step=advance(t,u,rho,mu,.001*h*h);
        check(step.after<step.before&&std::abs(step.closure)<1e-14*step.before,"step ledger");
        const V z(u.size());
        check(sealed::peak(assemble(t,z,mu).force)==0,"stationary wall must not drive rest");
        std::cout<<n<<"^3 discrete max defect "<<defect<<" continuous max error "<<err
                 <<" added wall loss "<<double(a.dissipation-b.dissipation)<<"\n";
    }
}
