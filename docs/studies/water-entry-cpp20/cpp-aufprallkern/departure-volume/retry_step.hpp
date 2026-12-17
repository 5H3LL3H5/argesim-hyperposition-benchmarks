#pragma once
#include <cmath>
#include <stdexcept>
#include <type_traits>
#include <utility>

namespace aufprall::departure {
struct RetryStep:std::runtime_error{using std::runtime_error::runtime_error;};
struct AcceptedStep{double dt_s;unsigned rejected;};
// "state" owns the staged numerical variables and output records. Attempt has
// no direct file/network side effects; external output can be emitted only by
// the caller from the accepted state after this function returns.
template<class State,class Attempt>
AcceptedStep commit_with_halving(State& state,double dt_s,double min_dt_s,
                                  unsigned max_rejections,Attempt attempt){
    static_assert(std::is_nothrow_swappable_v<State>);
    if(!std::isfinite(dt_s)||!std::isfinite(min_dt_s)||min_dt_s<=0.||dt_s<min_dt_s)
        throw std::invalid_argument("invalid timestep retry interval");
    for(unsigned n=0;;++n){
        State staged=state;
        try{
            attempt(staged,dt_s);
        }catch(const RetryStep&){
            const auto retry=dt_s*.5;
            if(n>=max_rejections||retry<min_dt_s||retry>=dt_s)
                throw;
            dt_s=retry;
            continue;
        }
        using std::swap;
        swap(state,staged);
        return {dt_s,n};
    }
}
}
