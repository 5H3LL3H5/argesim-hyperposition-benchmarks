#pragma once
#include "plic.hpp"
#include <optional>

namespace aufprall::plic {
enum class NormalMethod {height, centered};
struct HeightJet {double j,k,jj,kk,jk;};
struct NormalEstimate {
    V local;
    NormalMethod method;
    std::size_t axis;
    std::optional<double> curvature_times_dx; // isotropic cell; no value on gradient fallback
    std::optional<HeightJet> height_jet; // column length in cells, derivatives in index coordinates
};

// `sample(dx,dy,dz)` supplies cell fractions on a uniform Cartesian stencil
// in normalized cell coordinates (orthogonal, possibly different dx/dy/dz).
// Caller supplies extension/ghost values out to +/- max_half, not invented here.
// The oriented normal points from water to air, and is suitable for PLIC.
// If needed in physical coordinates, divide the components by cell widths
// and renormalize; the otherwise identical signs do not make these the same vector.
template<class Sampler>
std::optional<NormalEstimate> estimate_normal(Sampler&& sample,int max_half=3){
    if(max_half<3||max_half>6)throw std::invalid_argument("unsupported height-stencil width");
    using I=std::array<int,3>;
    auto get=[&](I p){
        double v=sample(p[0],p[1],p[2]);
        if(!std::isfinite(v)||v<0||v>1) throw std::invalid_argument("invalid volume fraction stencil");
        return v;
    };
    const double center=get({0,0,0});
    if(center==0||center==1) return std::nullopt;
    V g{};
    for(std::size_t i=0;i<3;++i){
        I lo{},hi{};lo[i]=-1;hi[i]=1;
        g[i]=(get(lo)-get(hi))/2;
    }
    const double norm=std::hypot(g[0],g[1],g[2]);
    // Do not infer a direction from roundoff in a locally flat stencil.
    constexpr double eps=32*0x1p-52;
    if(norm<=eps) return std::nullopt;
    std::array<std::size_t,3> axes{0,1,2};
    std::stable_sort(axes.begin(),axes.end(),[&](auto a,auto b){return std::abs(g[a])>std::abs(g[b]);});
    for(auto axis:axes) for(int half=3;half<=max_half;++half){
        if(std::abs(g[axis])<=eps) continue;
        const double sign=std::copysign(1.,g[axis]);
        const auto j=(axis+1)%3,k=(axis+2)%3;
        std::array<std::array<double,3>,3> h{};
        bool ok=true;
        for(int j0=-1;j0<=1 && ok;++j0) for(int k0=-1;k0<=1 && ok;++k0){
            I p{};p[j]=j0;p[k]=k0;p[axis]=-half;
            double prior=get(p);
            if(std::abs(prior-(sign>0?1.:0.))>eps){ok=false;break;}
            auto& sum=h[static_cast<std::size_t>(j0+1)][static_cast<std::size_t>(k0+1)];
            sum=prior;
            for(int i=1-half;i<=half;++i){
                p[axis]=i; const double x=get(p);
                if(sign*(x-prior)>eps || (i==half && std::abs(x-(sign>0?0.:1.))>eps)){ok=false;break;}
                sum+=x; prior=x;
            }
        }
        if(!ok) continue;
        V n{};
        n[axis]=sign;
        n[j]=-(h[2][1]-h[0][1])/2;
        n[k]=-(h[1][2]-h[1][0])/2;
        // Dimensionless curvature of the graph; H is liquid column length,
        // so the same signed formula covers either orientation.
        const auto hj=-n[j], hk=-n[k];
        const auto hjj=h[2][1]-2*h[1][1]+h[0][1];
        const auto hkk=h[1][2]-2*h[1][1]+h[1][0];
        const auto hjk=(h[2][2]-h[0][2]-h[2][0]+h[0][0])/4.;
        const double l=std::hypot(n[0],n[1],n[2]);
        const double kh=-((1+hk*hk)*hjj-2*hj*hk*hjk+(1+hj*hj)*hkk)/(l*l*l);
        for(auto& d:n) d/=l;
        return NormalEstimate{n,NormalMethod::height,axis,kh,HeightJet{hj,hk,hjj,hkk,hjk}};
    }
    for(auto& d:g) d/=norm;
    return NormalEstimate{g,NormalMethod::centered,axes[0],std::nullopt,std::nullopt};
}
}
