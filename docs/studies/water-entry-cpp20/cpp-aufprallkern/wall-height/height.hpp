#pragma once
#include <array>
#include <cmath>
#include <stdexcept>

namespace wall_height {
using Row = std::array<double,5>;
struct Result{double curvature;double normal_wall_z;};

// heights are integrated column lengths on equal Cartesian strips,
// indexed at y={-2h,-h,0,h,2h}. Row j=0 touches the wall z=0.
// x is the outward graph direction, liquid below x=H(y,z).
inline Result evaluate(const Row& first,const Row& second,double h,double cos_theta){
    if(!(std::isfinite(h)&&h>0&&std::abs(cos_theta)<1.))
        throw std::invalid_argument("invalid wall-height parameter");
    for(double a:first)if(!std::isfinite(a))throw std::invalid_argument("missing wall column");
    for(double a:second)if(!std::isfinite(a))throw std::invalid_argument("missing inner column");
    Row wall{},ghost{};
    for(int j=0;j<5;++j)wall[j]=1.5*first[j]-.5*second[j];
    const double factor=-cos_theta/std::sqrt(1.-cos_theta*cos_theta);
    for(int j=1;j<=3;++j){
        const double wy=(wall[j+1]-wall[j-1])/(2*h);
        const double wz=factor*std::hypot(1.,wy);
        ghost[j]=first[j]-h*wz;
    }
    const double fy=(first[3]-first[1])/(2*h);
    const double fz=(second[2]-ghost[2])/(2*h);
    const double fyy=(first[3]-2*first[2]+first[1])/(h*h);
    const double fzz=(second[2]-2*first[2]+ghost[2])/(h*h);
    const double fyz=(second[3]-second[1]-ghost[3]+ghost[1])/(4*h*h);
    const double t=1.+fy*fy+fz*fz;
    const double k=-((1+fz*fz)*fyy-2*fy*fz*fyz+(1+fy*fy)*fzz)/(t*std::sqrt(t));
    const double wy=(wall[3]-wall[1])/(2*h);
    const double wz=(first[2]-ghost[2])/h;
    return {k,-wz/std::sqrt(1.+wy*wy+wz*wz)};
}
}
