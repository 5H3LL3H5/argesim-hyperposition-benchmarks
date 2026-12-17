#pragma once
#include <array>
#include <cmath>
#include <cstddef>
#include <span>
#include <stdexcept>
#include <string_view>
#include <string>

namespace aufprall::film_compare {
using UV=std::array<double,2>;
using XYZ=std::array<double,3>;
struct Camera {std::array<std::array<double,4>,3> m;};
struct Point {XYZ world; UV image;};
inline UV project(const Camera& c,const XYZ& p){
    std::array<double,3> q{};
    for(std::size_t i=0;i<3;++i){
        q[i]=c.m[i][3];
        for(std::size_t j=0;j<3;++j)q[i]+=p[j]*c.m[i][j];
    }
    if(!std::isfinite(q[0])||!std::isfinite(q[1])||!std::isfinite(q[2])||q[2]<=1.e-12)
        throw std::invalid_argument("invalid point projection");
    return {q[0]/q[2],q[1]/q[2]};
}
inline double camera_rms(const Camera& c,std::span<const Point> holdout){
    if(holdout.size()<3)throw std::invalid_argument("need independent camera control points");
    long double e=0;
    for(const auto& p:holdout){
        const auto q=project(c,p.world);
        for(std::size_t d=0;d<2;++d){
            if(!std::isfinite(p.image[d]))throw std::invalid_argument("invalid image measurement");
            const auto v=q[d]-p.image[d];e+=v*v;
        }
    }
    const auto r=std::sqrt(e/holdout.size());
    if(!std::isfinite(r))throw std::domain_error("invalid camera residual");
    return static_cast<double>(r);
}
struct TimeAnchor {double encoded_frame_pos,physical_s;};
struct Calibration {double zero,sample_interval;std::string evidence;};
inline Calibration calibrate_time(std::span<const TimeAnchor> independently_timed,
                                  std::string_view external_evidence,double tolerance){
    if(independently_timed.size()<3||external_evidence.empty()||!std::isfinite(tolerance)||tolerance<0)
        throw std::invalid_argument("physical time mapping is absent");
    const auto first=independently_timed.front(),last=independently_timed.back();
    const double b=(last.physical_s-first.physical_s)/(last.encoded_frame_pos-first.encoded_frame_pos);
    const double a=first.physical_s-b*first.encoded_frame_pos;
    if(!(std::isfinite(a)&&std::isfinite(b)&&b>0))
        throw std::invalid_argument("nonmonotone camera clock");
    for(std::size_t i=0;i<independently_timed.size();++i){
        const auto f=independently_timed[i];
        if(!std::isfinite(f.encoded_frame_pos)||!std::isfinite(f.physical_s)||
           (i&&f.encoded_frame_pos<=independently_timed[i-1].encoded_frame_pos)||
           std::abs(std::fma(b,f.encoded_frame_pos,a)-f.physical_s)>tolerance)
            throw std::domain_error("camera time mapping failed internal anchor");
    }
    return {a,b,std::string(external_evidence)};
}
}
