#pragma once
#include "../donor-partition/donor_partition.hpp"
#include "../local-mac-field/reconstruct.hpp"
#include <limits>

namespace aufprall::departure {
struct StepBudget {double max_dt_s;donor_partition::Widths widths;};
// Nonoverlap availability is not implied by the sum-of-outflows condition.
// The caller must additionally provide a verified unsplit departure geometry.
inline StepBudget step_budget(const local_mac::Field& f,double dt_s,double safety=1.) {
    f.validate();
    if(!(dt_s>0.&&std::isfinite(dt_s))||!(safety>0.&&safety<=1.))
        throw std::invalid_argument("invalid timestep or safety fraction");
    donor_partition::Widths c{};
    double rate=0.;
    for(unsigned j=0;j<3;++j){
        const double a=std::max(0.,-f.minus_m_s[j])/f.widths_m[j];
        const double b=std::max(0., f.plus_m_s[j])/f.widths_m[j];
        c[2*j]=dt_s*a;c[2*j+1]=dt_s*b;rate+=a+b;
    }
    if(!std::isfinite(rate))throw std::domain_error("unrepresentable local outgoing rate");
    const double limit=rate>0.?safety/rate:std::numeric_limits<double>::infinity();
    if(dt_s>limit)throw std::domain_error("combined outgoing Courant budget exceeded");
    return {limit,c};
}
}
