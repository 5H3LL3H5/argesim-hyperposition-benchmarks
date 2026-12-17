#pragma once
#include "../wall-pressure/sealed.hpp"
#include <limits>

namespace tensor {
using sealed::V;
using sealed::Grid;
using L=long double;
constexpr std::size_t noface=std::numeric_limits<std::size_t>::max();
enum class TangentialWall{free_slip,no_slip};
struct Tensor{
    const Grid& g;
    const TangentialWall wall;
    std::vector<std::array<std::size_t,3>> face;
    explicit Tensor(const Grid& grid,TangentialWall bc=TangentialWall::free_slip):g(grid),wall(bc),face(g.size(),{noface,noface,noface}){
        for(std::size_t e=0;e<g.edges.size();++e){
            auto [i,j]=g.edges[e];
            const std::size_t b=std::size_t(g.n[0]),c=b*g.n[1];
            int d=j-i==1?0:j-i==b?1:j-i==c?2:-1;
            if(d<0||face[i][d]!=noface)throw std::invalid_argument("invalid unique face list");
            face[i][d]=e;
        }
    }
    template<class Row> void rows(const V& mu,Row visit)const{
        for(int z=0;z<g.n[2];++z)for(int y=0;y<g.n[1];++y)for(int x=0;x<g.n[0];++x){
            const auto o=g.id(x,y,z);
            const std::array<int,3> c{x,y,z};
            const std::array<std::size_t,3> stride={1,std::size_t(g.n[0]),std::size_t(g.n[0])*g.n[1]};
            for(int d=0;d<3;++d){
                const auto a=c[d]?face[o-stride[d]][d]:noface;
                // Normal velocity at either physical wall is prescribed zero.
                visit(std::array<std::size_t,4>{face[o][d],a,noface,noface},2.L*mu[o]*g.h);
            }
            // A stationary no-slip wall is a half control volume for tangential
            // shear: gradient u_t/(h/2), measure h^3/2. Normal velocity and
            // its tangential derivative on that physical plane are zero.
            if(wall==TangentialWall::no_slip)for(int a=0;a<3;++a){
                if(c[a]!=0&&c[a]!=g.n[a]-1)continue;
                for(int d=0;d<3;++d)if(d!=a&&face[o][d]!=noface){
                    const auto p=o+stride[d];
                    const L hm=2.L/(1.L/mu[o]+1.L/mu[p]);
                    visit(std::array<std::size_t,4>{face[o][d],noface,noface,noface},2.L*hm*g.h);
                }
            }
            for(int d=0;d<3;++d)for(int e=d+1;e<3;++e){
                if(c[d]+1>=g.n[d]||c[e]+1>=g.n[e])continue;
                const auto u=o+stride[d],v=o+stride[e],w=u+stride[e];
                // Interior edge shear; no imposed tangential stress at the outer edges.
                const L hm=4.L/(1.L/mu[o]+1.L/mu[u]+1.L/mu[v]+1.L/mu[w]);
                visit(std::array<std::size_t,4>{face[v][d],face[o][d],face[u][e],face[o][e]},hm*g.h);
            }
        }
    }
};
struct Work{V force;L dissipation,work,closure;};
inline Work assemble(const Tensor& t,const V& u,const V& viscosity){
    const auto& g=t.g;
    if(u.size()!=g.edges.size()||viscosity.size()!=g.size()||
       !sealed::finite(u)||!sealed::finite(viscosity)||
       *std::min_element(viscosity.begin(),viscosity.end())<=0.)
        throw std::invalid_argument("invalid symmetric stress input");
    std::vector<L> acc(u.size());
    L D=0.;
    const std::array<int,4> sign{1,-1,1,-1};
    t.rows(viscosity,[&](const std::array<std::size_t,4>& row,L w){
        L v=0.;
        for(int j=0;j<4;++j)if(row[j]!=noface)v+=sign[j]*static_cast<L>(u[row[j]]);
        D+=w*v*v;
        for(int j=0;j<4;++j)if(row[j]!=noface)acc[row[j]]-=sign[j]*w*v;
    });
    V force(acc.begin(),acc.end());
    L W=0.;for(std::size_t e=0;e<u.size();++e)W+=static_cast<L>(force[e])*u[e];
    if(!sealed::finite(force)||!std::isfinite(D)||!std::isfinite(W))throw std::runtime_error("stress overflow");
    return {force,D,W,W+D};
}
}
