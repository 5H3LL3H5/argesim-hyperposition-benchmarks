#pragma once
#include "phase_slice.hpp"

namespace aufprall::departure {
struct Route {Cell target;Extrusion footprint;std::vector<Slice> slices;};
struct MixtureInput {
    double rho_w_kg_m3,rho_g_kg_m3,cell_volume_m3;
    std::map<Cell,V> velocity_m_s;
};
struct MixtureCell {double rho_kg_m3,mass_kg;V momentum_kg_m_s;};
struct Gathered {
    std::map<Cell,double> water,gas;
    std::map<Cell,MixtureCell> donor_state,receiver_state;
};
struct Sum {long double carrier{},water{},gas{};};
inline plic::detail::Poly local_base(const Slice& s){
    plic::detail::Poly p;
    for(const auto xy:s.shape.base)p.push_back({static_cast<long double>(xy[0])-s.image[0],
                                               static_cast<long double>(xy[1])-s.image[1]});
    return p;
}
inline long double overlap(const Slice& i,const Slice& j){
    const auto lo=std::max(static_cast<long double>(i.shape.z0)-i.image[2],
                           static_cast<long double>(j.shape.z0)-j.image[2]);
    const auto hi=std::min(static_cast<long double>(i.shape.z1)-i.image[2],
                           static_cast<long double>(j.shape.z1)-j.image[2]);
    if(hi<=lo)return 0.;
    const auto b=local_base(j);
    auto p=local_base(i);
    for(std::size_t k=0;k<b.size();++k) {
        const auto a=b[k],c=b[(k+1)%b.size()];
        const auto nx=c.y-a.y,ny=a.x-c.x;
        p=plic::detail::clip(p,nx,ny,nx*a.x+ny*a.y);
    }
    return (hi-lo)*plic::detail::integrate(p,[](auto){return 1.L;});
}
inline Gathered gather(Cell period,const std::map<Cell,plic::Plane>& donor_planes,
                       const std::vector<Route>& routes,const MixtureInput* mix=nullptr){
    for(auto p:period)if(p<=0)throw std::invalid_argument("invalid periodic domain");
    const auto count=static_cast<double>(period[0])*period[1]*period[2];
    if(count>4096.||donor_planes.size()!=count||routes.size()!=count)
        throw std::invalid_argument("incomplete or oversized grid cover");
    constexpr auto eps=512.L*std::numeric_limits<double>::epsilon();
    std::map<Cell,std::vector<const Slice*>> reserved;
    std::map<Cell,Sum> sent;
    Gathered out;
    const auto mass=[&](long double w,long double g){
        return mix->cell_volume_m3*(w*mix->rho_w_kg_m3+g*mix->rho_g_kg_m3);
    };
    if(mix) {
        for(const auto scalar:{mix->rho_w_kg_m3,mix->rho_g_kg_m3,mix->cell_volume_m3})
            if(!(scalar>0.&&std::isfinite(scalar)))throw std::invalid_argument("invalid mixture units");
        if(mix->velocity_m_s.size()!=donor_planes.size())
            throw std::invalid_argument("mixture velocity inventory size");
        for(const auto& [cell,u]:mix->velocity_m_s){
            if(!donor_planes.contains(cell)||!std::ranges::all_of(u,[](double x){return std::isfinite(x);}))
                throw std::invalid_argument("missing or nonfinite mixture transport velocity");
        }
    }
    const auto state=[&](long double m,std::array<long double,3> p){
        MixtureCell r{static_cast<double>(m/mix->cell_volume_m3),static_cast<double>(m),{}};
        for(unsigned j=0;j<3;++j)r.momentum_kg_m_s[j]=static_cast<double>(p[j]);
        if(!(r.mass_kg>0.&&std::isfinite(r.mass_kg)&&std::isfinite(r.rho_kg_m3))||
           !std::ranges::all_of(r.momentum_kg_m_s,[](double x){return std::isfinite(x);}))
            throw std::domain_error("unrepresentable mixture state");
        return r;
    };
    for(const auto& r:routes){
        if(r.target!=wrap(r.target,period)||out.water.contains(r.target))
            throw std::invalid_argument("nonunique target");
        // Rebuild admissible affine clipping to avoid treating externally
        // supplied, merely volume-consistent polygons as verified slices.
        split_footprint(r.footprint,period);
        verify_slices(r.footprint,period,r.slices);
        Sum take{};
        std::array<long double,3> target_p{};
        for(const auto& s:r.slices){
            const auto pl=donor_planes.find(s.canonical);
            if(pl==donor_planes.end())throw std::invalid_argument("unknown donor");
            auto& previous=reserved[s.canonical];
            for(const auto* other:previous) if(overlap(s,*other)>eps)
                throw std::invalid_argument("double withdrawal across targets");
            previous.push_back(&s);
            const auto v=phases(s,pl->second);
            auto& o=sent[s.canonical];
            o.carrier+=v.carrier;o.water+=v.water;o.gas+=v.gas;
            take.carrier+=v.carrier;take.water+=v.water;take.gas+=v.gas;
            if(mix){
                const auto dm=mass(v.water,v.gas);
                const auto& u=mix->velocity_m_s.at(s.canonical);
                for(unsigned j=0;j<3;++j)target_p[j]+=dm*u[j];
            }
        }
        // Validate the actual binary64 state on the same single conversion
        // used for storage. No saturation; any representable violation fails.
        const auto water=static_cast<double>(take.water);
        const auto gas=static_cast<double>(take.gas);
        if(std::abs(take.carrier-1.)>eps||water<0.||water>1.||
           gas<0.||gas>1.||std::abs(take.water+take.gas-1.)>eps)
            throw std::invalid_argument("nonconservative target fluid state");
        out.water.emplace(r.target,water);out.gas.emplace(r.target,gas);
        if(mix)out.receiver_state.emplace(r.target,state(mass(take.water,take.gas),target_p));
    }
    for(const auto& [cell,pl]:donor_planes){
        if(cell!=wrap(cell,period)||!sent.contains(cell))throw std::invalid_argument("unused or invalid donor");
        const auto a=sent.at(cell);
        const auto w=plic::swept_volume(pl,{0,0,0},{1,1,1});
        const plic::Plane neg{{-pl.n[0],-pl.n[1],-pl.n[2]},-pl.c};
        const auto g=plic::swept_volume(neg,{0,0,0},{1,1,1});
        if(std::abs(a.carrier-1.)>eps||std::abs(a.water-w)>eps||std::abs(a.gas-g)>eps)
            throw std::invalid_argument("donor measure not conserved");
        if(mix){
            const auto m=mass(w,g);
            const auto& u=mix->velocity_m_s.at(cell);
            out.donor_state.emplace(cell,state(m,{m*u[0],m*u[1],m*u[2]}));
        }
    }
    return out;
}
}
