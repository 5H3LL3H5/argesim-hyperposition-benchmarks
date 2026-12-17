#pragma once
#include "../mac-characteristics/trace.hpp"
#include <map>
#include <vector>

namespace aufprall::departure {
using mac_characteristics::V;
using mac_characteristics::Cell;
using Face=std::vector<std::size_t>;
struct Poly {std::vector<V> points; std::vector<Face> faces;};
inline V sub(V a,V b){return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
inline V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
inline double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
inline double norm(V a){return std::sqrt(dot(a,a));}
// Vertices in binary x/y/z order. The input need not be a box; faces must
// be planar, outward oriented and form a strictly three-dimensional convex cell.
inline Poly hexa(std::vector<V> points){
    if(points.size()!=8)throw std::invalid_argument("eight corners required");
    return {std::move(points),{{0,4,6,2},{1,3,7,5},{0,1,5,4},
                               {2,6,7,3},{0,2,3,1},{4,5,7,6}}};
}
struct Audit {double volume,scale;};
inline Audit audit(const Poly& p){
    if(p.points.size()<4||p.faces.size()<4)throw std::invalid_argument("open solid");
    const auto origin=p.points.front();
    V center{},lo{},hi{};
    for(auto x:p.points){
        x=sub(x,origin);
        for(unsigned j=0;j<3;++j) {
            if(!std::isfinite(x[j]))throw std::invalid_argument("nonfinite solid");
            lo[j]=std::min(lo[j],x[j]);hi[j]=std::max(hi[j],x[j]);
            center[j]+=x[j]/static_cast<double>(p.points.size());
        }
    }
    const double s=norm(sub(hi,lo)),eps=128.*std::numeric_limits<double>::epsilon();
    if(!(s>0.&&std::isfinite(s)))throw std::invalid_argument("unresolved solid");
    std::map<std::pair<std::size_t,std::size_t>,std::pair<int,int>> edges;
    std::vector<bool> used(p.points.size(),false);
    double v=0.;
    const auto local=[&](std::size_t i){
        V out=sub(sub(p.points.at(i),origin),center);
        for(auto& x:out)x/=s;
        return out;
    };
    for(const auto& f:p.faces){
        if(f.size()<3)throw std::invalid_argument("short face");
        V normal{};
        const auto a=local(f[0]);
        for(std::size_t i=1;i+1<f.size();++i){
            const auto b=local(f[i]),c=local(f[i+1]);
            const auto tri=cross(sub(b,a),sub(c,a));
            for(unsigned j=0;j<3;++j)normal[j]+=tri[j];
            v+=dot(a,cross(b,c))/6.;
        }
        const double n=norm(normal);
        if(n<=eps||dot(normal,a)<=eps*n)throw std::invalid_argument("degenerate or inward face");
        for(std::size_t k=0;k<f.size();++k) {
            const auto i=f[k],j=f[(k+1)%f.size()],l=f[(k+2)%f.size()];
            const auto u=local(i),w=local(j),y=local(l);
            if(i==j||norm(sub(w,u))<=eps||std::abs(dot(normal,sub(u,a)))>eps*n||
               dot(normal,cross(sub(w,u),sub(y,w))) < -eps*n)
                throw std::invalid_argument("invalid face polygon");
            used.at(i)=true;
            auto& e=edges[std::minmax(i,j)];++e.first;e.second+=i<j?1:-1;
        }
        for(std::size_t i=0;i<p.points.size();++i)
            if(dot(normal,sub(local(i),a))>eps*n)
                throw std::invalid_argument("nonconvex or misoriented solid");
    }
    for(const auto& [key,use]:edges){(void)key;if(use.first!=2||use.second!=0)
        throw std::invalid_argument("unpaired or repeated edge");}
    if(std::find(used.begin(),used.end(),false)!=used.end()||v<=eps)
        throw std::invalid_argument("unused vertex or unresolved volume");
    v*=s*s*s;
    if(!std::isfinite(v)||!(v>0.))throw std::invalid_argument("unrepresentable volume");
    return {v,s};
}
inline Poly box(V lo,V hi){
    for(unsigned j=0;j<3;++j)if(!std::isfinite(lo[j])||!std::isfinite(hi[j])||!(hi[j]>lo[j]))
        throw std::invalid_argument("invalid box");
    std::vector<V> p;
    for(unsigned i=0;i<8;++i)p.push_back({i&1?hi[0]:lo[0],i&2?hi[1]:lo[1],i&4?hi[2]:lo[2]});
    return hexa(std::move(p));
}
struct Fragment {Cell image,canonical; V lo,hi;};
inline Cell wrap(Cell c,Cell periods){
    for(unsigned j=0;j<3;++j) {
        if(periods[j]<=0)throw std::invalid_argument("nonpositive period");
        c[j]%=periods[j]; if(c[j]<0)c[j]+=periods[j];
    }
    return c;
}
// The partition ledger is in logical unit grid coordinates, not physical coordinates.
inline double verify_partition(V lo,V hi,Cell period,const std::vector<Fragment>& parts){
    const auto expected=audit(box(lo,hi));
    double sum=0.;
    for(std::size_t i=0;i<parts.size();++i){
        const auto& a=parts[i];
        if(a.canonical!=wrap(a.image,period))throw std::invalid_argument("incorrect periodic owner");
        for(unsigned j=0;j<3;++j){
            const double lower=static_cast<double>(a.image[j]);
            if(a.lo[j]<std::max(lo[j],lower)||a.hi[j]>std::min(hi[j],lower+1.))
                throw std::invalid_argument("fragment outside donor or footprint");
        }
        sum+=audit(box(a.lo,a.hi)).volume;
        for(std::size_t k=0;k<i;++k){
            const auto& b=parts[k];
            if(a.canonical!=b.canonical)continue;
            bool overlap=true;
            for(unsigned j=0;j<3;++j){
                overlap=overlap&& (std::min(a.hi[j]-a.image[j],b.hi[j]-b.image[j])>
                                    std::max(a.lo[j]-a.image[j],b.lo[j]-b.image[j]));
            }
            if(overlap)throw std::invalid_argument("periodic canonical fragment overlap");
        }
    }
    if(std::abs(sum-expected.volume)>256.*std::numeric_limits<double>::epsilon()*expected.volume)
        throw std::invalid_argument("incomplete departure coverage");
    return sum;
}
inline std::vector<Fragment> split_box(V lo,V hi,Cell period){
    box(lo,hi);
    Cell a{},b{};
    for(unsigned j=0;j<3;++j){
        if(period[j]<=0||hi[j]-lo[j]>period[j]||
           lo[j]<std::numeric_limits<int>::min()+1.||hi[j]>std::numeric_limits<int>::max()-1.)
            throw std::invalid_argument("unsupported footprint extent");
        a[j]=static_cast<int>(std::floor(lo[j]));b[j]=static_cast<int>(std::ceil(hi[j]));
    }
    const auto count=(static_cast<double>(b[0])-a[0])*(static_cast<double>(b[1])-a[1])*(static_cast<double>(b[2])-a[2]);
    if(count>4096.)throw std::invalid_argument("fragment budget");
    std::vector<Fragment> out;
    for(int z=a[2];z<b[2];++z)for(int y=a[1];y<b[1];++y)for(int x=a[0];x<b[0];++x){
        const Cell c{x,y,z};Fragment f{c,wrap(c,period),{},{}};
        for(unsigned j=0;j<3;++j){
            f.lo[j]=std::max(lo[j],static_cast<double>(c[j]));
            f.hi[j]=std::min(hi[j],static_cast<double>(c[j])+1.);
        }
        out.push_back(f);
    }
    verify_partition(lo,hi,period,out);
    return out;
}
}
