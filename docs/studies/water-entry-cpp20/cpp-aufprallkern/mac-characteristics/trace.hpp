#pragma once
#include "../local-mac-field/reconstruct.hpp"
#include <algorithm>
#include <limits>

namespace aufprall::mac_characteristics {
using local_mac::V;
using Cell=std::array<int,3>;
struct Point {Cell cell; V xi;};
struct Trace {Point point; unsigned events;};
constexpr double inf=std::numeric_limits<double>::infinity();

struct Axis {
    double x,lower,upper,h;
    double slope()const {return (upper-lower)/h;}
    double speed()const {return std::lerp(lower,upper,x)/h;}
    double advance(double t)const {
        if(t==0. || speed()==0.)return x;
        const auto b=slope();
        return x+speed()*(b==0. ? t : std::expm1(b*t)/b);
    }
    double exit()const {
        const double v=speed(),b=slope();
        if(v==0.)return inf;
        const double edge=v>0.?1.:0.;
        if((edge==1.?upper:-lower)<=0.)return inf; // Cannot cross an equilibrium.
        if(x==edge)return 0.;
        const double linear=(edge-x)/v;
        const double ratio=b*linear;
        return ratio==0. ? linear :
            (ratio>-.5 ? linear*(std::log1p(ratio)/ratio)
                       : (std::log(std::abs((edge==1.?upper:lower)/h))
                          -std::log(std::abs(v)))/b);
    }
};

template<class Grid>
Trace backward(const Grid& grid,Point p,double seconds,unsigned limit=256) {
    if(!std::isfinite(seconds)||seconds<0.)throw std::invalid_argument("invalid trace time");
    unsigned hits=0;
    while(true){
        const auto f=grid(p.cell);
        f.at(p.xi);
        if(seconds==0.)return {p,hits};
        std::array<Axis,3> a{};
        V exit{};
        for(unsigned j=0;j<3;++j) {
            a[j]={p.xi[j],-f.minus_m_s[j],-f.plus_m_s[j],f.widths_m[j]};
            if(!std::isfinite(a[j].slope())||!std::isfinite(a[j].speed()))
                throw std::domain_error("unrepresentable local characteristic");
            exit[j]=a[j].exit();
            if(std::isnan(exit[j])||exit[j]<0.)
                throw std::domain_error("invalid characteristic face time");
        }
        const double event=*std::min_element(exit.begin(),exit.end());
        const bool cross=event<=seconds;
        const double dt=cross?event:seconds;
        V next{}; Cell shift{};
        constexpr double eps=32.*std::numeric_limits<double>::epsilon();
        for(unsigned j=0;j<3;++j) {
            // Relative time tolerance only; do not merge tiny nonzero events into a t=0 entry.
            const bool hit=cross && std::isfinite(exit[j]) &&
                (exit[j]==event || (event>0. && std::abs(exit[j]-event)<=eps*event));
            if(hit){
                shift[j]=a[j].speed()>0.?1:-1;
                next[j]=shift[j]>0?0.:1.;
            } else {
                const double val=a[j].advance(dt);
                if(!std::isfinite(val)||val < -eps || val > 1.+eps)
                    throw std::domain_error("characteristic left cell without event");
                next[j]=std::clamp(val,0.,1.); // roundoff in coordinates only, not phase fractions
            }
        }
        if(!cross)return {{p.cell,next},hits};
        if(hits>=limit)throw std::runtime_error("characteristic event limit");
        auto neighbor=p.cell;
        for(unsigned j=0;j<3;++j){
            if((shift[j]<0&&neighbor[j]==std::numeric_limits<int>::min())||
               (shift[j]>0&&neighbor[j]==std::numeric_limits<int>::max()))
                throw std::overflow_error("characteristic cell index overflow");
            neighbor[j]+=shift[j];
        }
        const auto g=grid(neighbor); g.validate();
        for(unsigned j=0;j<3;++j) if(shift[j]!=0){
            const double out=shift[j]>0?f.plus_m_s[j]:f.minus_m_s[j];
            const double in=shift[j]>0?g.minus_m_s[j]:g.plus_m_s[j];
            if(in!=out)throw std::domain_error("nonshared normal face velocity");
        }
        if(dt>0.&&seconds-dt==seconds)throw std::domain_error("unresolvable event time");
        p={neighbor,next};
        seconds-=dt;
        ++hits;
    }
}
}
