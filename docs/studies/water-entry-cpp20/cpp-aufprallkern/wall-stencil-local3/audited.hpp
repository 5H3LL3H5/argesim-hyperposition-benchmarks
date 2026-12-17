#pragma once
#include "../wall-height/height.hpp"
#include "../wall-pressure/sealed.hpp"
#include <optional>

namespace audited_hf {
inline double deviation=0.;
using Cell=std::array<int,3>;
struct Height{double value;bool anchor;};
inline std::optional<Height> column(const sealed::Grid& g,const sealed::V& a,
                                   Cell p,int axis,int sign,int lo,int hi){
    double sum=0.,last=1.,variation=0.;bool anchor=false;
    for(int u=-lo;u<=hi;++u){
        auto q=p;q[axis]+=sign*u;
        for(int d=0;d<3;++d)if(q[d]<0||q[d]>=g.n[d])return {};
        const auto f=a[g.id(q[0],q[1],q[2])];
        if(!(f>=0.&&f<=1.)||(u==-lo&&1.-f>deviation)||
           (u==hi&&f>deviation)||(u>-lo&&f==last&&f>deviation&&f<1.-deviation))return {};
        variation+=std::max(0.,f-last);
        if(variation>deviation)return {};
        if(u>=0&&u<=1&&last-f>deviation&&f<1.&&last>0.)anchor=true;
        sum+=f;last=f;
    }
    return Height{(sum-lo-.5)*g.h,anchor};
}
struct Result{double k,tilt;int axis,sign;};
inline std::optional<Result> fit(const sealed::Grid& g,const sealed::V& a,
                                 const Cell& p,int axis,int sign,int lo,int hi,double cos_theta){
    if(a.size()!=g.size()||axis<0||axis>2||(sign!=1&&sign!=-1)||lo<1||lo>8||hi<1||hi>8)
        throw std::invalid_argument("invalid stencil");
    for(int q=0;q<3;++q)if(p[q]<0||p[q]>=g.n[q])throw std::invalid_argument("invalid stencil anchor");
    // Contact-angle wall is z=0. z-height cannot enclose a front at that wall.
    const bool wet_wall=p[2]==0;
    if(wet_wall&&axis==2)return {};
    int b=axis==0?1:0,c=axis==2?1:2;
    const auto at=[&](int i,int j){
        auto q=p;q[b]+=i;q[c]+=j;return column(g,a,q,axis,sign,lo,hi);
    };
    auto center=at(0,0);
    if(!center||!center->anchor)return {};
    if(wet_wall){
        wall_height::Row r0{},r1{};
        for(int i=-1;i<=1;++i){
            auto u=at(i,0),v=at(i,1);
            if(!u||!v)return {};
            r0[i+2]=u->value;r1[i+2]=v->value;
        }
        // Optional shorter wall closure: a quadratic extrapolation defines the
        // two outer columns only when real columns fail, never the center.
        // A missing outer height is not permission to hide a visible reversal.
        for(int i:{-2,2})for(int j:{0,1}){
            auto center=p;center[b]+=i;center[c]+=j;
            double prior=1.,variation=0.;
            for(int t=-lo;t<=hi;++t){
                auto q=center;q[axis]+=sign*t;
                bool inside=true;
                for(int d=0;d<3;++d)inside &= q[d]>=0&&q[d]<g.n[d];
                if(!inside)continue;
                double x=a[g.id(q[0],q[1],q[2])];
                if(!(x>=0.&&x<=1.)||(x==prior&&x>deviation&&x<1.-deviation))return {};
                variation+=std::max(0.,x-prior);
                if(variation>deviation)return {};
                prior=x;
            }
        }
        const auto left0=at(-2,0),left1=at(-2,1),right0=at(2,0),right1=at(2,1);
        for(auto* row:{&r0,&r1}){
            (*row)[0]=3*(*row)[1]-3*(*row)[2]+(*row)[3];
            (*row)[4]=3*(*row)[3]-3*(*row)[2]+(*row)[1];
        }
        if(left0&&left1){r0[0]=left0->value;r1[0]=left1->value;}
        if(right0&&right1){r0[4]=right0->value;r1[4]=right1->value;}
        const auto s=wall_height::evaluate(r0,r1,g.h,cos_theta);
        const auto y=(r0[3]-r0[1])/(2*g.h);
        const auto z=(r1[2]-r0[2])/g.h;
        return Result{s.curvature,std::hypot(y,z),axis,sign};
    }
    std::array<double,9> H{};
    for(int j=-1;j<=1;++j)for(int i=-1;i<=1;++i){
        auto u=at(i,j);
        if(!u)return {};
        H[(j+1)*3+i+1]=u->value;
    }
    const auto h=g.h,y=(H[5]-H[3])/(2*h),z=(H[7]-H[1])/(2*h);
    const auto yy=(H[5]-2*H[4]+H[3])/(h*h),zz=(H[7]-2*H[4]+H[1])/(h*h);
    const auto yz=(H[8]-H[6]-H[2]+H[0])/(4*h*h),t=1+y*y+z*z;
    const auto k=-((1+z*z)*yy-2*y*z*yz+(1+y*y)*zz)/(t*std::sqrt(t));
    return Result{k,std::hypot(y,z),axis,sign};
}
inline std::optional<Result> select(const sealed::Grid& g,const sealed::V& a,const Cell& p,
                                    double cos_theta){
    std::optional<Result> best;
    for(int d=0;d<3;++d)for(int s:{-1,1}){
        std::optional<Result> u;
        for(int span=2;span<=12&&!u;++span){
            for(int lo=std::max(1,span-6);lo<=std::min(6,span-1)&&!u;++lo)
                u=fit(g,a,p,d,s,lo,span-lo,cos_theta);
        }
        if(u&&std::isfinite(u->k)&&std::isfinite(u->tilt)&&(!best||u->tilt<best->tilt))best=u;
    }
    return best;
}
}
