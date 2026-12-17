#pragma once
#include "geometry.hpp"
#include <set>

namespace aufprall::departure {
using XY=std::array<double,2>;
using Polygon=std::vector<XY>;
inline Polygon half_plane(const Polygon& p,unsigned axis,double cut,bool keep_high){
    Polygon result;
    if(p.empty())return result;
    auto d=[&](XY v){return keep_high?v[axis]-cut:cut-v[axis];};
    auto append=[&](XY v){if(result.empty()||result.back()!=v)result.push_back(v);};
    XY a=p.back();double da=d(a);
    for(const XY b:p){
        const auto db=d(b);
        if((da<0.&&db>0.)||(da>0.&&db<0.)){
            const auto t=da/(da-db);
            XY q{std::lerp(a[0],b[0],t),std::lerp(a[1],b[1],t)};
            q[axis]=cut;
            append(q);
        }
        if(db>=0.)append(b);
        a=b;da=db;
    }
    if(!result.empty()&&result.front()==result.back())result.pop_back();
    return result;
}
inline double oriented_area(const Polygon& p){
    double a=0.;
    for(std::size_t j=1;j+1<p.size();++j){
        const XY x{p[j][0]-p[0][0],p[j][1]-p[0][1]};
        const XY y{p[j+1][0]-p[0][0],p[j+1][1]-p[0][1]};
        a+=x[0]*y[1]-x[1]*y[0];
    }
    return a*.5;
}
struct Extrusion {Polygon base;double z0,z1;};
struct Slice {Cell image,canonical;Extrusion shape;};
inline Extrusion donor_piece(const Extrusion& p,Cell c){
    auto xy=p.base;
    for(unsigned j=0;j<2;++j){
        xy=half_plane(xy,j,c[j],true);
        xy=half_plane(xy,j,static_cast<double>(c[j])+1.,false);
    }
    return {xy,std::max(p.z0,static_cast<double>(c[2])),
               std::min(p.z1,static_cast<double>(c[2])+1.)};
}
inline double volume(const Extrusion& e){
    const auto a=oriented_area(e.base);
    if(!std::isfinite(a)||!std::isfinite(e.z0)||!std::isfinite(e.z1)||a<0.)
        throw std::invalid_argument("invalid extrusion orientation or coordinate");
    const double v=a*std::max(0.,e.z1-e.z0);
    if(!std::isfinite(v))throw std::invalid_argument("invalid volume");
    return v;
}
inline double verify_slices(const Extrusion& parent,Cell period,const std::vector<Slice>& parts){
    const double expected=volume(parent);
    if(!(expected>0.))throw std::invalid_argument("empty extrusion");
    std::set<Cell> owners;
    double sum=0.;
    for(const auto& part:parts){
        if(part.canonical!=wrap(part.image,period)||!owners.insert(part.canonical).second)
            throw std::invalid_argument("nonunique canonical donor");
        // Compare geometry rather than volume alone, so that a translated
        // polygon or equal-volume duplicate cannot hide a local defect.
        const auto ref=donor_piece(parent,part.image);
        if(ref.base!=part.shape.base||ref.z0!=part.shape.z0||ref.z1!=part.shape.z1)
            throw std::invalid_argument("slice differs from geometric intersection");
        const auto dv=volume(part.shape);
        if(!(dv>0.))throw std::invalid_argument("empty slice");
        sum+=dv;
    }
    if(std::abs(sum-expected)>256.*std::numeric_limits<double>::epsilon()*expected)
        throw std::invalid_argument("uncovered extrusion");
    return sum;
}
inline std::vector<Slice> split_footprint(const Extrusion& parent,Cell period){
    if(!(volume(parent)>0.)||parent.base.size()!=4)
        throw std::invalid_argument("expected nonempty parallelogram extrusion");
    const auto& p=parent.base;
    // Only admissible, positively oriented parallelograms. Check the original
    // polygon without silently repairing orientation or convexity.
    constexpr double eps=128.*std::numeric_limits<double>::epsilon();
    for(unsigned j=0;j<2;++j){
        const auto a=p[1][j]-p[0][j],b=p[2][j]-p[3][j];
        const auto c=p[3][j]-p[0][j],d=p[2][j]-p[1][j];
        if(std::abs(a-b)>eps*std::max(std::abs(a),std::abs(b))||
           std::abs(c-d)>eps*std::max(std::abs(c),std::abs(d)))
            throw std::invalid_argument("expected parallelogram");
    }
    V lo{p[0][0],p[0][1],parent.z0},hi{p[0][0],p[0][1],parent.z1};
    for(const auto v:p)for(unsigned j=0;j<2;++j){
        lo[j]=std::min(lo[j],v[j]);hi[j]=std::max(hi[j],v[j]);
    }
    Cell a{},b{};
    double count=1.;
    for(unsigned j=0;j<3;++j) {
        if(period[j]<=0||lo[j]<std::numeric_limits<int>::min()+1.||
           hi[j]>std::numeric_limits<int>::max()-1.)throw std::invalid_argument("unsupported donor extent");
        a[j]=static_cast<int>(std::floor(lo[j]));b[j]=static_cast<int>(std::ceil(hi[j]));
        count*=static_cast<double>(b[j])-a[j];
    }
    if(count>4096.)throw std::invalid_argument("slice budget");
    std::vector<Slice> result;
    for(int z=a[2];z<b[2];++z)for(int y=a[1];y<b[1];++y)for(int x=a[0];x<b[0];++x){
        const Cell c{x,y,z}; const auto f=donor_piece(parent,c);
        if(volume(f)>0.)result.push_back({c,wrap(c,period),f});
    }
    verify_slices(parent,period,result);
    return result;
}
}
