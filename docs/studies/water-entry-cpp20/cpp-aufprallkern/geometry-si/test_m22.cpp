#include "physical_geometry.hpp"
#include <iostream>

using namespace aufprall::plic;
int main()try{
    // Liquid between two independently integrated quadratic graphs. At x=0
    // the local upper front is mixed and has visible curvature, but a second
    // crossing in the support must not be interpreted as a single height.
    const auto sample=[](double thickness,bool reverse){
        return [=](int x,int y,int z){
            constexpr double a=.28867513459481288225;
            double f=0.;
            for(double s:{-a,a})for(double t:{-a,a}){
                const auto Y=y+s,Z=z+t;
                const auto top=.15-.03125*(Y*Y+Z*Z);
                const auto bottom=top-thickness;
                f+=.25*std::max(0.,std::min(top,x+.5)-std::max(bottom,x-.5));
            }
            return reverse?1.-f:f;
        };
    };
    unsigned near=0,far=0;
    for(bool reverse:{false,true}){
        for(const auto gap:{.75,1.25,1.75,2.25})
            for(int radius:{3,4,5,6}) {
                const auto a=estimate_normal(sample(gap,reverse),radius);
                if(!a||a->method!=NormalMethod::centered||a->height_jet||a->curvature_times_dx)
                    throw std::runtime_error("competing front leaked into curvature stencil");
                if(physical_geometry(*a,{.025,.0125,.05}).curvature_m_inv)
                    throw std::runtime_error("invented fallback curvature");
                ++near;
            }
        for(const auto gap:{4.25,5.25,7.25}){
            const auto a=estimate_normal(sample(gap,reverse),3);
            // The chosen window is complete and excludes the second front.
            if(!a||a->method!=NormalMethod::height||!a->height_jet||!a->curvature_times_dx||
                std::abs(*a->curvature_times_dx-(reverse?-.125:.125))>1.e-14)
                throw std::runtime_error("separated-window analytic curvature changed");
            ++far;
        }
    }
    std::cout<<"M22 PASS: "<<near<<" two-front stencils withheld curvature; "<<far
             <<" separated windows retain independent analytic curvature\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
