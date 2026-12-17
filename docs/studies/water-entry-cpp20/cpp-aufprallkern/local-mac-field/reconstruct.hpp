#pragma once
#include <array>
#include <cmath>
#include <stdexcept>

namespace aufprall::local_mac {
using V=std::array<double,3>;
struct Field {
    V widths_m,minus_m_s,plus_m_s;
    void validate()const{
        for(unsigned j=0;j<3;++j)if(!std::isfinite(widths_m[j])||widths_m[j]<=0||
           !std::isfinite(minus_m_s[j])||!std::isfinite(plus_m_s[j]))
            throw std::invalid_argument("invalid local MAC field");
    }
    V at(V xi)const{ // normalized local coordinates in closed unit cube
        validate();
        V u{};
        for(unsigned j=0;j<3;++j){
            if(!std::isfinite(xi[j])||xi[j]<0||xi[j]>1)
                throw std::invalid_argument("point outside local MAC cell");
            u[j]=std::lerp(minus_m_s[j],plus_m_s[j],xi[j]);
        }
        return u;
    }
    double divergence()const {
        validate();double d=0;
        for(unsigned j=0;j<3;++j)d+=(plus_m_s[j]-minus_m_s[j])/widths_m[j];
        if(!std::isfinite(d))throw std::domain_error("unrepresentable local divergence");
        return d;
    }
    double outward_rate(unsigned axis,bool upper)const {
        validate();
        if(axis>2)throw std::invalid_argument("invalid MAC face axis");
        const auto area=widths_m[(axis+1)%3]*widths_m[(axis+2)%3];
        const auto flux=area*(upper?plus_m_s[axis]:-minus_m_s[axis]);
        if(!std::isfinite(flux)||area<=0)throw std::domain_error("unrepresentable local flux");
        return flux;
    }
};
// Lower/upper signed volumes use the same increasing-coordinate sign convention.
inline Field from_carrier(V widths,V lower_m3,V upper_m3,double dt){
    if(!std::isfinite(dt)||dt<=0)throw std::invalid_argument("invalid local MAC averaging time");
    Field out{widths,{},{}};
    out.validate();
    for(unsigned j=0;j<3;++j){
        const auto scale=dt*widths[(j+1)%3]*widths[(j+2)%3];
        if(!(std::isfinite(scale)&&scale>0))throw std::domain_error("unrepresentable MAC area-time");
        out.minus_m_s[j]=lower_m3[j]/scale;
        out.plus_m_s[j]=upper_m3[j]/scale;
    }
    out.validate();
    return out;
}
}
