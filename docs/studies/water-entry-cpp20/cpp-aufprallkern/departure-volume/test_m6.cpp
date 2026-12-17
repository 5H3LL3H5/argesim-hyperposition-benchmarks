#include "shear_slices.hpp"
#include <cstdlib>
#include <iostream>

using namespace aufprall::departure;
void require(bool v,const char* s){if(!v){std::cerr<<s<<'\n';std::exit(1);}}
template<class F> void rejects(F f,const char* msg){
    try{f();}catch(const std::invalid_argument&){return;} require(false,msg);
}
int main(){
    const Cell period{4,4,4};
    unsigned trials=0;
    for(double shear:{-1.,-.75,-.25,0.,.25,.75,1.}){
        // Independent determinant and integral: x'=x+s*y. The
        // neighboring donor strip has width |s|*y on 0<=y<=1.
        const Extrusion footprint{{{0,0},{1,0},{1+shear,1},{shear,1}},.75,1.25};
        const auto fs=split_footprint(footprint,period);
        require(fs.size()==(shear==0.?2:4),"slice count");
        require(std::abs(verify_slices(footprint,period,fs)-.5)<2e-15,"unit shear determinant");
        for(const auto& f:fs){
            const auto edge=std::abs(shear)*.5;
            require(std::abs(volume(f.shape)-.25*(f.image[0]==0?1.-edge:edge))<2e-15,
                "analytic donor volume");
            if(f.image[0]<0)require(f.canonical[0]==3,"negative periodic shear owner");
            ++trials;
        }
    }
    const Extrusion p{{{0,0},{1,0},{2,1},{1,1}},0,1};
    auto fs=split_footprint(p,period);
    auto clipped=fs;clipped[0].shape.z1=.75;
    rejects([&]{verify_slices(p,period,clipped);},"clipped donor");
    auto omitted=fs;omitted.pop_back();
    rejects([&]{verify_slices(p,period,omitted);},"uncovered donor");
    auto overlap=fs;overlap.push_back(fs.front());
    rejects([&]{verify_slices(p,period,overlap);},"overlapping donor");
    auto reversed=p;std::reverse(reversed.base.begin(),reversed.base.end());
    rejects([&]{split_footprint(reversed,period);},"negative orientation");
    rejects([&]{split_footprint(p,{1,4,4});},"unsafe repeated periodic donor");
    auto shifted=fs;for(auto& x:shifted[0].shape.base)x[0]+=.125;
    rejects([&]{verify_slices(p,period,shifted);},"volume-preserving translation outside footprint");
    std::cout<<"M6 PASS: "<<trials<<" independent box/shear donor volumes; six negative controls\n";
    return 0;
}
