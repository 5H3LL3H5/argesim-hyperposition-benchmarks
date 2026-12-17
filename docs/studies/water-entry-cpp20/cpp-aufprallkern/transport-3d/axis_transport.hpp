#pragma once
#include "../plic_normals.hpp"
#include <array>
#include <span>
#include <vector>

namespace aufprall::periodic_transport {
using V=std::array<double,3>;
struct State {double a; V p;}; // unit-volume cells; momentum / unit-cell volume
struct Grid {
    int n;
    explicit Grid(int extent):n(extent){if(n<7||n>256)throw std::invalid_argument("unsupported periodic extent");}
    std::size_t count()const{return std::size_t(n)*n*n;}
    std::size_t id(int x,int y,int z)const{
        auto wrap=[&](int a){return (a%n+n)%n;};
        return (std::size_t(wrap(z))*n+wrap(y))*n+wrap(x);
    }
    std::array<int,3> coord(std::size_t i)const{
        return {static_cast<int>(i%n),static_cast<int>(i/n%n),static_cast<int>(i/(n*n))};
    }
    std::size_t neighbor(std::size_t i,std::size_t d,int s) const {
        auto q=coord(i);q[d]+=s;return id(q[0],q[1],q[2]);
    }
};
struct Sweep {std::vector<State> cells;std::size_t gradient_fallbacks;};
// Only homogeneous directional CFL (no split-divergence terms), with one
// donor and one receiver. A real general velocity field is not admitted here.
inline Sweep step_axis(const Grid& g,std::span<const State> s,std::size_t axis,double c,double rw,double ra){
    if(axis>2||!std::isfinite(c)||std::abs(c)>1||s.size()!=g.count()||
       !std::isfinite(rw)||!std::isfinite(ra)||rw<=0||ra<=0)
        throw std::invalid_argument("invalid periodic sweep");
    const auto mass=[&](double a){return rw*a+ra*(1-a);};
    for(auto x:s){
        if(!std::isfinite(x.a)||x.a<0||x.a>1)throw std::invalid_argument("invalid old phase filling");
        for(double q:x.p)if(!std::isfinite(q))throw std::invalid_argument("invalid old momentum");
    }
    if(c==0)return {{s.begin(),s.end()},0};
    const int sign=c>0?1:-1;
    const auto carried=std::abs(c);
    // Each face flux is computed once from the upstream cell and reused.
    std::vector<double> out(s.size());
    std::vector<V> out_p(s.size());
    std::size_t fallback=0;
    for(std::size_t i=0;i<s.size();++i){
        const double a=s[i].a;
        double f=carried*a;
        if(a>0&&a<1){
            auto q=g.coord(i);
            const auto v=plic::estimate_normal([&](int x,int y,int z){return s[g.id(q[0]+x,q[1]+y,q[2]+z)].a;},6);
            if(!v)throw std::domain_error("mixed cell without resolved interface orientation");
            fallback+=v->method==plic::NormalMethod::centered;
            f=std::abs(plic::donor_flux(v->local,a,axis,c));
        }
        const double outgoing_mass=rw*f+ra*(carried-f);
        out[i]=f;
        for(std::size_t d=0;d<3;++d)out_p[i][d]=s[i].p[d]*(outgoing_mass/mass(a));
    }
    std::vector<State> next(s.size());
    for(std::size_t i=0;i<s.size();++i){
        const auto donor=g.neighbor(i,axis,-sign);
        // Subtract before add. Separate from any clipping or renormalization.
        next[i].a=(s[i].a-out[i])+out[donor];
        if(!(next[i].a>=0&&next[i].a<=1)) throw std::domain_error("phase range violation without state clipping");
        for(std::size_t d=0;d<3;++d){
            next[i].p[d]=(s[i].p[d]-out_p[i][d])+out_p[donor][d];
            if(!std::isfinite(next[i].p[d]))throw std::domain_error("nonfinite advected momentum");
        }
    }
    return {std::move(next),fallback};
}
}
