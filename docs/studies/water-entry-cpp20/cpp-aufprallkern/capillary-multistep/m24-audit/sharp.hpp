#pragma once
#include "../../deformation-check/bounded_upwind.hpp"
#include "../../pressure_mac.hpp"

namespace audit {
constexpr double limit = 32*0x1p-52;
struct Budget {
    double out{}, in{};
    [[nodiscard]] double defect() const { return std::abs(out-in); }
};
inline Budget budget(const Grid& g,const Faces& c,std::size_t i) {
    Budget b;
    for(int d=0;d<3;++d) for(int s:{-1,1}) {
        const double f=s>0?c[d][i]:-c[d][g.neighbor(i,d,-1)];
        if(!std::isfinite(f)) throw std::invalid_argument("invalid carrier");
        if(f>=0) b.out+=f; else b.in-=f;
    }
    return b;
}
struct DonorFailure : std::domain_error {
    std::size_t cell;
    explicit DonorFailure(std::size_t i) : std::domain_error("unresolved donor normal"),cell(i) {}
};
// Secondary orientation only for the optional transport experiment.
template<class Sampler>
inline std::optional<aufprall::plic::V> directional_moment(Sampler a) {
    const double center=a(0,0,0);
    aufprall::plic::V m{};
    double mass=0.;
    for(int z=-1;z<=1;++z) for(int y=-1;y<=1;++y) for(int x=-1;x<=1;++x) {
        const double r2=x*x+y*y+z*z;
        if(!r2) continue;
        const double w=(center-a(x,y,z))/r2;
        const double value=w/std::sqrt(r2);
        m[0]+=value*x; m[1]+=value*y; m[2]+=value*z;
        mass+=std::abs(w);
    }
    const auto length=std::hypot(m[0],m[1],m[2]);
    if(!(length>limit && length>=.95*mass)) return std::nullopt;
    for(auto& d:m) d/=length;
    return m;
}
// Units are cell volumes per accepted transport step. Index [cell][axis]
// is oriented from the cell to its periodic positive-axis neighbour.
struct FaceObservation {double carrier{};long double raw_water{},accepted_water{};};
using FluxObservation=std::vector<std::array<FaceObservation,3>>;
struct Step {
    Field alpha;
    std::size_t limited{}, mixed{}, fallback{}, donor_mean{}, oriented{};
    double max_unoriented_minor{};
    double max_gcl{}, max_out{};
};
// Integral of a reconstructed donor plane on the outgoing slab, evaluated
// as its mean fraction. Avoid cancellation in (1-C) for very small C.
inline long double fraction(const aufprall::plic::Plane& p,int d,int s,double c) {
    std::array<long double,3> n{p.n[0],p.n[1],p.n[2]};
    long double t=p.c;
    if(s>0) t-=n[d]*(1.L-c);
    n[d]*=c;
    return aufprall::plic::detail::fraction(n,t);
}
// A conservative, donor-limited *approximation* to multidimensional
// advection. Slabs can overlap. This is not a disjoint polyhedral remap.
inline Step sharp(const Grid& g,const Field& a,const Faces& c,bool corner=false,FluxObservation* observed=nullptr) {
    if(g.nx<13 || g.nx!=g.ny || g.ny!=g.nz || g.nx>256 || a.size()!=g.n())
        throw std::invalid_argument("expected periodic cube, 13..256");
    for(const auto& f:c) if(f.size()!=a.size()) throw std::invalid_argument("carrier size");
    for(double x:a) if(!(x>=0. && x<=1.)) throw std::invalid_argument("alpha");
    const aufprall::deformation::Grid wrap(g.nx);
    Step result{Field(a.size())};
    std::vector<long double> delta(a.size());
    FluxObservation record;
    if(observed)record.resize(a.size());
    struct Exit { std::size_t to; long double q,w; int axis,sign; };
    for(std::size_t i=0;i<a.size();++i) {
        const auto b=budget(g,c,i);
        if(b.out>1 || b.defect()>limit) throw std::domain_error("carrier fails GCL or donor capacity");
        result.max_gcl=std::max(result.max_gcl,b.defect());
        result.max_out=std::max(result.max_out,b.out);
        if(b.out==0.) continue;
        const long double x=a[i];
        std::optional<aufprall::plic::Plane> plane;
        if(x>0 && x<1) {
            ++result.mixed;
            const auto [u,v,w]=wrap.coord(i);
            const auto n=aufprall::plic::estimate_normal(
                [&](int l,int m,int k){return a[wrap.id(u+l,v+m,w+k)];},6);
            if(n) {
                result.fallback+=n->method==aufprall::plic::NormalMethod::centered;
                plane=aufprall::plic::reconstruct(n->local,a[i]);
            } else {
                // Transport arithmetic remnants at their actual donor mean.
                // This supplies no curvature. Never invent a plane for these cells.
                const auto minor=std::min(a[i],1.-a[i]);
                if(minor>limit) {
                    if(!corner) throw DonorFailure(i);
                    const auto candidate=directional_moment(
                        [&](int l,int m,int k){return a[wrap.id(u+l,v+m,w+k)];});
                    if(!candidate) throw DonorFailure(i);
                    ++result.oriented;
                    plane=aufprall::plic::reconstruct(*candidate,a[i]);
                } else {
                    ++result.donor_mean;
                    result.max_unoriented_minor=std::max(result.max_unoriented_minor,minor);
                }
            }
        }
        std::array<Exit,6> exits{};
        int count=0;
        long double outgoing=0, water=0;
        for(int d=0;d<3;++d) for(int s:{-1,1}) {
            const auto j=g.neighbor(i,d,s);
            const double q=s>0?c[d][i]:-c[d][j];
            if(q<=0) continue;
            const auto w=q*(plane?fraction(*plane,d,s,q):x);
            exits[count++]={j,q,w,d,s};
            outgoing+=q; water+=w;
        }
        if(outgoing>1) throw std::domain_error("oversubscribed donor");
        // Project outgoing phase totals into both donor budgets, before
        // emitting any shared flux. Convex blend with the admissible donor
        // mean. No adjustment of updated cell fractions.
        const long double low=outgoing-(1-x),base=x*outgoing;
        long double theta=1;
        if(water>x) theta=(x-base)/(water-base);
        if(water<low) theta=(base-low)/(base-water);
        if(!(theta>=0 && theta<=1)) throw std::domain_error("invalid flux limiter");
        if(theta<1) { ++result.limited; theta*=1-64*std::numeric_limits<long double>::epsilon(); }
        for(int k=0;k<count;++k) {
            const auto [j,q,w,axis,sign]=exits[k];
            const auto liquid=theta*w+(1-theta)*x*q;
            const auto gas=q-liquid;
            if(!(liquid>=0 && gas>=0)) throw std::domain_error("phase partition");
            if(observed){
                const auto owner=sign>0?i:j;
                record[owner][axis]={c[axis][owner],sign*w,sign*liquid};
            }
            // Use the smaller resident phase on either side. Complement
            // and direct updates differ by at most the checked local GCL.
            delta[i]-=x<=.5L ? liquid : gas;
            delta[j]+=a[j]<=.5 ? liquid : gas;
        }
    }
    for(std::size_t i=0;i<a.size();++i) {
        const long double x=a[i];
        const long double y=x<=.5L ? x+delta[i] : 1-((1-x)+delta[i]);
        if(!(y>=0 && y<=1)) throw std::domain_error("unbounded sharp update");
        result.alpha[i]=static_cast<double>(y);
    }
    if(observed)observed->swap(record); // No publication on any rejected update.
    return result;
}
}
