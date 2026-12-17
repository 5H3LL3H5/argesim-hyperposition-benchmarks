#include "stress.hpp"
#include <iostream>
#include <iomanip>
using namespace tensor;
int main(){
    const Grid g({6,5,4},.1);const Tensor t(g);
    V u(g.edges.size()),v(u.size()),mu(g.size());
    for(std::size_t i=0;i<mu.size();++i)mu[i]=i%2?.001:.000018;
    for(std::size_t i=0;i<u.size();++i){u[i]=.02*std::sin(.22*i);v[i]=.01*std::cos(.21*i);}
    const auto U=assemble(t,u,mu),V0=assemble(t,v,mu);
    L uv=0.,vu=0.;for(std::size_t i=0;i<u.size();++i){uv+=static_cast<L>(u[i])*V0.force[i];vu+=static_cast<L>(v[i])*U.force[i];}
    if(!(U.dissipation>0.)||std::abs(U.closure)>1e-19||std::abs(uv-vu)>1e-19)
        throw std::runtime_error("discrete adjoint or energy failure");
    const auto zero=assemble(t,V(u.size()),mu);
    if(zero.dissipation!=0.||sealed::peak(zero.force)!=0.)throw std::runtime_error("rest failure");
    const auto o=g.id(2,2,1),y=g.id(2,3,1),x=g.id(3,2,1);
    V shear(u.size());
    shear[t.face[y][0]]=.125;shear[t.face[x][1]]=-.125;
    // Compare the actual row at the shared edge, not the energy of the truncated field.
    bool seen=false;
    t.rows(mu,[&](auto r,L w){
        if(r[0]==t.face[y][0]&&r[1]==t.face[o][0]&&r[2]==t.face[x][1]&&r[3]==t.face[o][1]){
            if(w<=0.||shear[r[0]]-shear[r[1]]+shear[r[2]]-shear[r[3]]!=0.)
                throw std::runtime_error("antisymmetric rotation gave shear");
            shear[r[2]]=.125;
            if(shear[r[0]]-shear[r[1]]+shear[r[2]]-shear[r[3]]!=.25)
                throw std::runtime_error("symmetric shear not combined");
            seen=true;
        }
    });
    if(!seen)throw std::runtime_error("shared shear row absent");
    std::cout<<std::setprecision(12)<<"stress_power="<<double(U.work)<<" dissipation="<<double(U.dissipation)
             <<" closure="<<double(U.closure)<<" adjoint_error="<<double(uv-vu)<<"\n";
}
