#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace sealed {
using V=std::vector<double>;
struct Edge{std::size_t l,r;};
struct Grid{
    std::array<int,3> n;
    double h;
    std::vector<Edge> edges; // interior faces only; both wall faces exactly zero by construction
    std::size_t id(int x,int y,int z)const{return (std::size_t(z)*n[1]+y)*n[0]+x;}
    std::size_t size()const{return std::size_t(n[0])*n[1]*n[2];}
    Grid(std::array<int,3> dims,double dx):n(dims),h(dx){
        if(!std::isfinite(h)||h<=0)throw std::invalid_argument("invalid spacing");
        for(int d:n)if(d<2||d>128)throw std::invalid_argument("invalid grid extent");
        if(size()>1000000)throw std::invalid_argument("reference cell budget exceeded");
        for(int z=0;z<n[2];++z)for(int y=0;y<n[1];++y)for(int x=0;x<n[0];++x){
            auto i=id(x,y,z);
            if(x+1<n[0])edges.push_back({i,id(x+1,y,z)});
            if(y+1<n[1])edges.push_back({i,id(x,y+1,z)});
            if(z+1<n[2])edges.push_back({i,id(x,y,z+1)});
        }
    }
};
inline double dot(const V&a,const V&b){return std::inner_product(a.begin(),a.end(),b.begin(),0.);}
inline double peak(const V& a){double v=0;for(auto u:a)v=std::max(v,std::abs(u));return v;}
inline bool finite(const V& v){return std::all_of(v.begin(),v.end(),[](double x){return std::isfinite(x);});}
inline void mean0(V& x){double m=std::accumulate(x.begin(),x.end(),0.)/x.size();for(auto& u:x)u-=m;}
inline V div(const Grid& g,const V& q){
    if(q.size()!=g.edges.size())throw std::invalid_argument("requires exactly one flux per interior face");
    V out(g.size());
    for(std::size_t i=0;i<q.size();++i){auto [l,r]=g.edges[i];double x=q[i]/g.h;out[l]+=x;out[r]-=x;}
    return out;
}
inline V beta(const Grid& g,const V& rho){
    if(rho.size()!=g.size()||!finite(rho))throw std::invalid_argument("density field");
    for(double r:rho)if(r<=0)throw std::invalid_argument("nonpositive density");
    V out;out.reserve(g.edges.size());
    for(auto [l,r]:g.edges)out.push_back(1./(.5*rho[l]+.5*rho[r]));
    if(!finite(out)||*std::min_element(out.begin(),out.end())<=0)throw std::invalid_argument("mobility not representable");
    return out;
}
inline V grad(const Grid& g,const V& b,const V& p){
    V q(g.edges.size());
    if(p.size()!=g.size()||b.size()!=q.size())throw std::invalid_argument("gradient field");
    for(std::size_t i=0;i<q.size();++i){auto [l,r]=g.edges[i];q[i]=b[i]*(p[r]-p[l])/g.h;}
    return q;
}
struct Projection{V flux,pressure;int it;double divmax;};
inline Projection project(const Grid& g,const V& rho,const V& star,double dt){
    if(star.size()!=g.edges.size()||!finite(star)||!std::isfinite(dt)||dt<=0)
        throw std::invalid_argument("invalid predictor, wall-normal flux is not an input");
    const auto b=beta(g,rho);
    V rhs=div(g,star), diag(g.size()),p(g.size());
    for(double& x:rhs)x/=-dt;
    if(!finite(rhs))throw std::runtime_error("invalid rhs");
    mean0(rhs);
    for(std::size_t i=0;i<b.size();++i){auto [l,r]=g.edges[i];double k=(b[i]/g.h)/g.h;diag[l]+=k;diag[r]+=k;}
    if(!finite(diag)||*std::min_element(diag.begin(),diag.end())<=0)throw std::runtime_error("invalid diagonal");
    auto A=[&](const V& x){auto y=div(g,grad(g,b,x));for(auto& a:y)a=-a;mean0(y);return y;};
    auto pre=[&](V r){for(std::size_t i=0;i<r.size();++i)r[i]/=diag[i];mean0(r);return r;};
    V r=rhs,z=pre(r),d=z;
    double rz=dot(r,z),goal=1e-12*std::max(1.,std::sqrt(dot(r,r)));
    if(!std::isfinite(goal))throw std::runtime_error("rhs norm overflow");
    int k=0;
    for(;k<3000&&std::sqrt(dot(r,r))>goal;++k){
        V ad=A(d);double den=dot(d,ad);
        if(!std::isfinite(den)||den<=0||!std::isfinite(rz)||rz<=0)throw std::runtime_error("invalid PCG direction");
        double s=rz/den;
        for(std::size_t i=0;i<p.size();++i){p[i]+=s*d[i];r[i]-=s*ad[i];}
        mean0(r);z=pre(r);double nz=dot(r,z);
        for(std::size_t i=0;i<d.size();++i)d[i]=z[i]+(nz/rz)*d[i];
        rz=nz;
    }
    mean0(p);
    auto residual=A(p);
    for(std::size_t i=0;i<p.size();++i)residual[i]-=rhs[i];
    if(k==3000||!finite(residual)||std::sqrt(dot(residual,residual))>16*goal)
        throw std::runtime_error("pressure residual not verified");
    auto c=grad(g,b,p),u=star;
    for(std::size_t i=0;i<u.size();++i)u[i]-=dt*c[i];
    auto check=div(g,u);
    if(!finite(u)||!finite(check))throw std::runtime_error("invalid projected field");
    return {u,p,k,peak(check)};
}
}
