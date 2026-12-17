#pragma once
#include "rigid_sphere.hpp"
#include <algorithm>
#include <cmath>
#include <istream>
#include <optional>
#include <stdexcept>
#include <string>

namespace aufprall {
struct TransferPredictor {
    virtual ~TransferPredictor()=default;
    virtual std::optional<Vec> predict(Vec velocity_jump_ms) const=0; // signed impulse [kg m/s]
};
struct FrozenDiagonal final:TransferPredictor {
    Vec weights;
    explicit FrozenDiagonal(Vec a):weights(a){
        if(!finite(a))throw std::invalid_argument("nonfinite model weights");
    }
    static FrozenDiagonal load(std::istream& f) {
        std::string version,in,out; Vec a{};
        if(!(f>>version>>in>>out)||version!="AUPRALL_DIAGONAL_V1"||in!="m/s"||out!="kg*m/s"||
           !(f>>a[0]>>a[1]>>a[2]))throw std::invalid_argument("incompatible frozen model");
        f>>std::ws; if(!f.eof())throw std::invalid_argument("unexpected extra model fields");
        return FrozenDiagonal(a);
    }
    std::optional<Vec> predict(Vec v)const override {
        if(!finite(v))return std::nullopt;
        auto y=Vec{weights[0]*v[0],weights[1]*v[1],weights[2]*v[2]};
        if(!finite(y))return std::nullopt;
        return y;
    }
};
enum class Decision { accepted, fallback_input, fallback_model, fallback_budget, fallback_energy };
struct Transfer {Decision decision; Vec left; Vec right;};
inline double inner(Vec a,Vec b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
inline Transfer conservative_residual(const TransferPredictor& predictor,Vec ul,Vec ur,
             double ml,double mr,double max_relative_speed,double max_impulse) {
    const auto reject=[](Decision d) {return Transfer{d,{0,0,0},{0,0,0}};};
    if(!finite(ul)||!finite(ur)||!std::isfinite(ml)||!std::isfinite(mr)||!(ml>0&&mr>0)||
       !std::isfinite(max_relative_speed)||!(max_relative_speed>=0)||
       !std::isfinite(max_impulse)||!(max_impulse>=0))
          return reject(Decision::fallback_input);
    const auto jump=add(ul,scale(-1.,ur));
    if(!finite(jump)||std::hypot(jump[0],jump[1],jump[2])>max_relative_speed)
          return reject(Decision::fallback_input);
    std::optional<Vec> out;
    try{out=predictor.predict(jump);}catch(const std::exception&){return reject(Decision::fallback_model);}
    if(!out||!finite(*out))return reject(Decision::fallback_model);
    const auto j=*out;
    if(std::hypot(j[0],j[1],j[2])>max_impulse)return reject(Decision::fallback_budget);
    // Only for a declared dissipative residual, not for conservative work from gravity/pressure.
    const double dK=inner(j,jump)+.5*inner(j,j)*(1./ml+1./mr);
    if(!std::isfinite(dK)||dK>0.)return reject(Decision::fallback_energy);
    return {Decision::accepted,j,scale(-1.,j)};
}
}
