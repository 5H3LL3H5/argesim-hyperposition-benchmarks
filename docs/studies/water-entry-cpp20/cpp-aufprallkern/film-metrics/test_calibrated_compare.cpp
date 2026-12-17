#include "calibrated_compare.hpp"
#include <iostream>
using namespace aufprall::film_compare;
int main() try {
    Camera c{{{{8,0,0,20},{0,10,0,40},{0,0,1,2}}}};
    std::array<Point,3> p{{{{1,2,2},{7,15}},{{0,1,3},{4,10}},{{3,0,6},{5.5,5}}}};
    // This oracle uses explicit hand-computed projections, not project().
    if(camera_rms(c,p)!=0)throw std::runtime_error("projection control");
    p[0].image[0]+=1;
    if(std::abs(camera_rms(c,p)-1./std::sqrt(3.))>1.e-14)
        throw std::runtime_error("pixel calibration residual");
    const std::array<TimeAnchor,3> test{{{100,0},{120,.025},{140,.05}}};
    const auto m=calibrate_time(test,"synthetic independent frame control",1.e-12);
    if(std::abs(m.sample_interval-.00125)>1.e-14)throw std::runtime_error("synthetic time calibration");
    bool refused=false;
    try{(void)calibrate_time(test,"",1.e-12);}catch(const std::invalid_argument&){refused=true;}
    if(!refused)throw std::runtime_error("missing physical clock accepted");
    auto bad=test;bad[1].physical_s=.02;refused=false;
    try{(void)calibrate_time(bad,"synthetic",1.e-12);}catch(const std::domain_error&){refused=true;}
    if(!refused)throw std::runtime_error("edited/non-affine clock accepted");
    refused=false;
    try{(void)project(c,{0,0,-2});}catch(const std::invalid_argument&){refused=true;}
    if(!refused)throw std::runtime_error("singular projection accepted");
    std::cout<<"PASS: synthetic holdout reprojection/time controls and fail-closed missing clock; no Cornell alignment certified.\n";
    return 0;
} catch(std::exception const& e){std::cerr<<e.what()<<'\n';return 1;}
