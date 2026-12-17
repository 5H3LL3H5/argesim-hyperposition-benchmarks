#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <numbers>
#include <stdexcept>

namespace aufprall::stability {
struct Input {
    std::array<double,3> h_m;
    double water_kg_m3,gas_kg_m3,surface_N_m,max_kinematic_m2_s;
    double max_out_rate_s_inv;
    bool geometric_partition_verified;
};
struct Limits {double advective_s,capillary_s,diffusive_s,combined_s;};
inline Limits limits(const Input& a){
    for(auto h:a.h_m)if(!(h>0.&&std::isfinite(h)))throw std::invalid_argument("invalid mesh");
    for(auto v:{a.water_kg_m3,a.gas_kg_m3})
        if(!(v>0.&&std::isfinite(v)))throw std::invalid_argument("invalid phase density");
    for(auto v:{a.surface_N_m,a.max_kinematic_m2_s,a.max_out_rate_s_inv})
        if(!(v>=0.&&std::isfinite(v)))throw std::invalid_argument("invalid flux or material parameter");
    const auto inf=std::numeric_limits<double>::infinity();
    constexpr double safety=.5;
    const auto h=*std::min_element(a.h_m.begin(),a.h_m.end());
    double w=0.;
    for(auto x:a.h_m)w+=1./x/x;
    if(!std::isfinite(w)||w<=0.)throw std::domain_error("unrepresentable geometry");
    const double adv=a.max_out_rate_s_inv>0.?safety/a.max_out_rate_s_inv:inf;
    // Conservative reference bound from the shortest grid capillary wave;
    // specification of this guard, not an unconditional solver-stability proof.
    const double cap=a.surface_N_m>0.?safety*std::sqrt((a.water_kg_m3+a.gas_kg_m3)*h*h*h/
                                (2*std::numbers::pi_v<double>*a.surface_N_m)):inf;
    const double diff=a.max_kinematic_m2_s>0.?safety/(2*a.max_kinematic_m2_s*w):inf;
    if((a.surface_N_m>0.&&(!std::isfinite(cap)||cap<=0.))||
       (a.max_kinematic_m2_s>0.&&(!std::isfinite(diff)||diff<=0.))||
       (a.max_out_rate_s_inv>0.&&(!std::isfinite(adv)||adv<=0.)))
        throw std::domain_error("unrepresentable step limit");
    return {adv,cap,diff,std::min({adv,cap,diff})};
}
inline void admit(double proposed,const Input& a){
    if(!(proposed>0.&&std::isfinite(proposed)))throw std::invalid_argument("invalid proposed duration");
    if(!a.geometric_partition_verified)throw std::domain_error("unqualified geometric partition");
    if(proposed>limits(a).combined_s)throw std::domain_error("physical preflight exceeds step limit");
}
}
