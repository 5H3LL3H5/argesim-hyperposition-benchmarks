#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <numeric>
#include <stdexcept>
#include <utility>
#include <vector>

namespace aufprall::plic {
using V = std::array<double,3>;
struct Plane { V n; double c; }; // n·x <= c is liquid, x in unit cell.
namespace detail {
struct P {long double x,y;};
using Poly=std::vector<P>;
inline Poly clip(const Poly& in, long double a,long double b,long double t) {
    Poly out;
    if(in.empty()) return out;
    auto f=[&](P p){return a*p.x+b*p.y-t;};
    auto p=in.back();
    auto fp=f(p);
    for(auto q:in){
        auto fq=f(q);
        if((fp<=0)!=(fq<=0)){
            const auto v=fp/(fp-fq);
            out.push_back({p.x+v*(q.x-p.x),p.y+v*(q.y-p.y)});
        }
        if(fq<=0) out.push_back(q);
        p=q; fp=fq;
    }
    return out;
}
template<class F> long double integrate(const Poly& p,F f){
    if(p.size()<3) return 0;
    long double sum=0;
    auto o=p.front();
    for(std::size_t i=1;i+1<p.size();++i){
        auto a=p[i],b=p[i+1];
        const auto twice=(a.x-o.x)*(b.y-o.y)-(a.y-o.y)*(b.x-o.x);
        sum+=twice*f(P{(o.x+a.x+b.x)/3,(o.y+a.y+b.y)/3})/2;
    }
    return sum;
}
inline long double fraction(std::array<long double,3> n,long double t){
    for(auto& k:n) if(k<0){t-=k; k=-k;}
    std::sort(n.begin(),n.end());
    const auto [a,b,d]=n;
    if(t<=0) return 0;
    if(t>=a+b+d) return 1;
    const Poly square{{0,0},{1,0},{1,1},{0,1}};
    const auto plateau=clip(square,a,b,t-d);
    const auto ramp=clip(clip(square,a,b,t),-a,-b,d-t);
    auto v=integrate(plateau,[](P){return 1.L;})+
           integrate(ramp,[&](P p){return (t-a*p.x-b*p.y)/d;});
    // Only roundoff in the geometric quadrature may be saturated; not the VOF state.
    if(v < -1e-14L || v > 1+1e-14L) throw std::domain_error("PLIC quadrature bounds");
    return std::clamp(v,0.L,1.L);
}
inline bool valid(V n){return std::ranges::all_of(n,[](double x){return std::isfinite(x);}) &&
                         std::ranges::any_of(n,[](double x){return x!=0;});}
}
inline double swept_volume(Plane p,V lo,V hi){
    if(!detail::valid(p.n)||!std::isfinite(p.c)) throw std::invalid_argument("invalid PLIC plane");
    std::array<long double,3> n{};
    long double t=p.c, vol=1;
    for(std::size_t j=0;j<3;++j){
        if(!std::isfinite(lo[j])||!std::isfinite(hi[j])||lo[j]<0||hi[j]>1||lo[j]>hi[j])
            throw std::invalid_argument("invalid PLIC subbox");
        auto w=static_cast<long double>(hi[j])-lo[j];
        vol*=w; n[j]=w*p.n[j]; t-=static_cast<long double>(p.n[j])*lo[j];
    }
    return vol==0?0:static_cast<double>(vol*detail::fraction(n,t));
}
inline Plane reconstruct(V n,double alpha){
    if(!detail::valid(n)||!std::isfinite(alpha)||alpha<0||alpha>1)
        throw std::invalid_argument("invalid PLIC normal or fill");
    double scale=0;
    for(auto k:n) scale=std::max(scale,std::abs(k));
    for(auto& k:n) k/=scale;
    // Complement the search for near-full fills; solve the smaller cap.
    const bool complement=alpha>0.5;
    if(complement){for(auto& k:n) k=-k; alpha=1-alpha;}
    double lo=0,hi=0;
    for(auto k:n){lo+=std::min(k,0.);hi+=std::max(k,0.);}
    // Keep pure phases pure even if the summed extremum rounded inwards.
    if(alpha==0) {
        const double edge=std::nextafter(lo,-INFINITY);
        if(complement){for(auto& k:n) k=-k; return {n,-edge};}
        return {n,edge};
    }
    const std::array<long double,3> wide{n[0],n[1],n[2]};
    for(unsigned i=0;i<80;++i){
        double mid=std::midpoint(lo,hi);
        if(mid==lo||mid==hi) break;
        if(detail::fraction(wide,mid)<alpha) lo=mid; else hi=mid;
    }
    const double c=std::midpoint(lo,hi);
    if(complement){for(auto& k:n) k=-k;return {n,-c};}
    return {n,c};
}
// Dimensionless swept liquid volume, signed by the positive coordinate direction.
// Donor plane belongs to the upstream cell. Convert once to physical m³ at the face.
inline double axis_flux(Plane p,std::size_t axis,double cfl){
    if(axis>2||!std::isfinite(cfl)||std::abs(cfl)>1)
        throw std::invalid_argument("invalid PLIC sweep");
    V lo{0,0,0},hi{1,1,1};
    if(cfl>0) lo[axis]=1-cfl; else hi[axis]=-cfl;
    return std::copysign(swept_volume(p,lo,hi),cfl);
}
// A single donor sweep cannot move more liquid or gas than the old cell
// contains. Check this against stored alpha, not against the fitted plane.
// If roundoff puts the flux just outside, close the face partition once.
inline double donor_flux(V n,double alpha,std::size_t axis,double cfl){
    const auto candidate=axis_flux(reconstruct(n,alpha),axis,cfl);
    const double carrier=std::abs(cfl);
    const double lo=std::max(0.,alpha-(1-carrier));
    const double hi=std::min(alpha,carrier);
    const double mag=std::abs(candidate);
    constexpr double eps=32*0x1p-52;
    if(lo>hi || mag+eps<lo || mag>hi+eps)
        throw std::domain_error("inconsistent PLIC donor partition");
    return std::copysign(std::clamp(mag,lo,hi),cfl);
}
}
