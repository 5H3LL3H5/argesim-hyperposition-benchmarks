#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <iostream>
#include <limits>
#include <numeric>
#include <numbers>
#include <stdexcept>
#include <vector>

// Periodic Cartesian MAC projection. Moderate reference grids only.
using Field=std::vector<double>;
using Faces=std::array<Field,3>;     // entry [axis][i] points from cell i to its positive neighbor
struct Grid {
    int nx,ny,nz; double dx;
    std::size_t n()const{return std::size_t(nx)*std::size_t(ny)*std::size_t(nz);}
    std::size_t id(int x,int y,int z)const{return (std::size_t(z)*ny+y)*nx+x;}
    std::size_t neighbor(std::size_t i,int axis,int sign)const {
        int x=int(i%nx),y=int(i/nx%ny),z=int(i/(std::size_t(nx)*ny));
        if(axis==0)x=(x+sign+nx)%nx;
        if(axis==1)y=(y+sign+ny)%ny;
        if(axis==2)z=(z+sign+nz)%nz;
        return id(x,y,z);
    }
};
inline double dot(const Field& a,const Field& b){return std::inner_product(a.begin(),a.end(),b.begin(),0.);}
inline void mean0(Field& x){const auto mean=std::accumulate(x.begin(),x.end(),0.)/x.size();for(auto& i:x)i-=mean;}
inline double maxabs(const Field& x){double v=0;for(auto a:x)v=std::max(v,std::abs(a));return v;}
inline Field div(const Grid& g,const Faces& u) {
    Field out(g.n());
    for(std::size_t i=0;i<g.n();++i)
        for(int d=0;d<3;++d)out[i]+=(u[d][i]-u[d][g.neighbor(i,d,-1)])/g.dx;
    return out;
}
inline Faces mobility(const Grid& g,const Field& rho) {
    if(rho.size()!=g.n()||!std::all_of(rho.begin(),rho.end(),[](double r){return std::isfinite(r)&&r>0;}))
       throw std::invalid_argument("invalid densities");
    Faces out{Field(g.n()),Field(g.n()),Field(g.n())};
    for(std::size_t i=0;i<g.n();++i)
        for(int d=0;d<3;++d)out[d][i]=1./(.5*rho[i]+.5*rho[g.neighbor(i,d,1)]);
    return out;
}
inline Faces grad_flux(const Grid& g,const Faces& beta,const Field& p) {
    auto out=beta;
    for(std::size_t i=0;i<g.n();++i)
        for(int d=0;d<3;++d)out[d][i]*=(p[g.neighbor(i,d,1)]-p[i])/g.dx;
    return out;
}
struct Projection {Faces flux; Field p; int iterations;};
inline Projection project(const Grid& g,const Field& rho,const Faces& star,double dt) {
    if(g.nx<3||g.ny<3||g.nz<3||!(g.dx>0&&std::isfinite(g.dx))||!(dt>0&&std::isfinite(dt)))
        throw std::invalid_argument("invalid geometry or timestep");
    for(const auto& f:star)if(f.size()!=g.n()||!std::all_of(f.begin(),f.end(),[](double v){return std::isfinite(v);}))
        throw std::invalid_argument("invalid input face velocity");
    auto beta=mobility(g,rho);
    const auto op=[&](const Field& p){auto x=div(g,grad_flux(g,beta,p));for(auto& q:x)q=-q;mean0(x);return x;};
    Field rhs=div(g,star),p(g.n(),0.),diag(g.n(),0.);
    for(auto& x:rhs)x/=-dt;
    mean0(rhs);
    for(std::size_t i=0;i<g.n();++i)
        for(int d=0;d<3;++d)diag[i]+=(beta[d][i]+beta[d][g.neighbor(i,d,-1)])/(g.dx*g.dx);
    auto pre=[&](const Field& residual){Field t=residual;for(std::size_t i=0;i<t.size();++i)t[i]/=diag[i];mean0(t);return t;};
    Field r=rhs,z=pre(r),d=z;
    double rz=dot(r,z);
    const double goal=std::max(1e-12,1.e-12*std::sqrt(dot(r,r)));
    int k=0;
    for(;k<3000&&std::sqrt(dot(r,r))>goal;++k){
        Field M=op(d);
        const double denom=dot(d,M);
        if(!std::isfinite(denom)||denom<=0||!std::isfinite(rz)||rz<=0)throw std::runtime_error("invalid PCG direction");
        const double alpha=rz/denom;
        for(std::size_t i=0;i<p.size();++i){p[i]+=alpha*d[i];r[i]-=alpha*M[i];}
        mean0(r);
        z=pre(r);
        const double next=dot(r,z), fac=next/rz;
        for(std::size_t i=0;i<d.size();++i)d[i]=z[i]+fac*d[i];
        rz=next;
    }
    mean0(p);
    auto verified=op(p);
    for(std::size_t i=0;i<p.size();++i)verified[i]-=rhs[i];
    if(k==3000||!std::isfinite(dot(verified,verified))||std::sqrt(dot(verified,verified))>20*goal)
        throw std::runtime_error("pressure residual not verified");
    auto corr=grad_flux(g,beta,p),out=star;
    for(int q=0;q<3;++q)for(std::size_t i=0;i<p.size();++i)out[q][i]-=dt*corr[q][i];
    return {out,p,k};
}
