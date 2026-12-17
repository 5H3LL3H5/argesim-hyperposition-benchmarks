#include "combine.hpp"
#include <iostream>

using namespace aufprall::stability;
int main()try{
    const auto in=Input{{.01,.02,.025},998.2,1.204,.0728,.000001004,91.,true};
    const auto l=limits(in);
    if(!(l.combined_s==l.advective_s&&l.advective_s<l.capillary_s&&l.capillary_s<l.diffusive_s))
        throw std::runtime_error("unexpected dominant limit");
    auto each=in;
    const auto rejects=[](const Input& a,double dt){
        try{admit(dt,a);}catch(const std::domain_error&){return true;}return false;
    };
    for(int k=0;k<3;++k){
        each=in;
        if(k!=0)each.max_out_rate_s_inv=0.;
        if(k!=1)each.surface_N_m=0.;
        if(k!=2)each.max_kinematic_m2_s=0.;
        const auto dt=limits(each).combined_s;
        admit(std::nextafter(dt,0.),each);
        if(!rejects(each,std::nextafter(dt,INFINITY)))
            throw std::runtime_error("just-over test failed");
    }
    each=in;each.h_m={.005,.01,.0125};
    const auto fine=limits(each);
    if(std::abs(fine.capillary_s/l.capillary_s-std::sqrt(.125))>1.e-14||
       std::abs(fine.diffusive_s/l.diffusive_s-.25)>1.e-14)
        throw std::runtime_error("wrong mesh scaling of limits");
    each=in;each.geometric_partition_verified=false;
    if(!rejects(each,l.combined_s/4.))throw std::runtime_error("CFL alone admitted overlapping donor");
    std::cout<<"M30 PASS: advective, capillary and explicit viscous neighbors tested around limits; "
             <<"advective_s="<<l.advective_s<<" capillary_s="<<l.capillary_s<<" viscous_s="<<l.diffusive_s
             <<"; geometry remains necessary\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
