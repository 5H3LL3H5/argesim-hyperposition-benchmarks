#include "phase_slice.hpp"
#include <iostream>
#include <cstdlib>

using namespace aufprall::departure;
void require(bool v,const char* s){if(!v){std::cerr<<s<<'\n';std::exit(1);}}
void equal(double a,double b,const char* s){require(std::abs(a-b)<2e-15,s);}
template<class F> void rejects(F f,const char* msg){
    try{f();}catch(const std::invalid_argument&){return;} require(false,msg);
}
int main(){
    const Slice box3{{0,0,0},{0,0,0},{{{0,0},{1,0},{1,1},{0,1}},0,1}};
    for(double d:{.125,.25,.5,.75,1.}){
        const auto a=phases(box3,{{1,1,1},d});
        const auto b=phases(box3,{{-1,-1,-1},-d});
        equal(a.water,d*d*d/6.,"3D tetrahedron");
        equal(a.gas,b.water,"signed normal reflection");
        equal(a.water,b.gas,"independent complement");
    }
    auto below=phases(box3,{{1,0,0},-1});
    auto above=phases(box3,{{0,0,1},2});
    equal(below.water,0.,"pure air");equal(below.gas,1.,"pure air volume");
    equal(above.gas,0.,"pure water");equal(above.water,1.,"pure water volume");
    unsigned checks=0;
    double max_defect=0.;
    for(double skew:{-1.,-.75,-.25,0.,.25,.75,1.}){
        const Extrusion footprint{{{0,0},{1,0},{1+skew,1},{skew,1}},.75,1.25};
        for(const auto& f:split_footprint(footprint,{4,4,4})){
            const auto v=phases(f,{{0,0,1},.125});
            equal(v.water,f.image[2]==0?0.:.5*v.carrier,"vertical layer analytic area");
            const auto y=phases(f,{{0,1,0},.5});
            if(skew!=0. && f.image[0]!=0)equal(y.water,.25*y.carrier,"triangular strip first half");
            else if(skew!=0.)
                equal(y.water,.25*(.5-std::abs(skew)*.125),"trapezoid strip first half");
            else equal(y.water,.5*y.carrier,"rectangle first half");
            for(const auto c:{v,y,phases(f,{{-.25,.5,-1.},-.125})}) {
                max_defect=std::max(max_defect,std::abs(c.water+c.gas-c.carrier));
                equal(c.water+c.gas,c.carrier,"two independent quadratures");
                require(c.water>=0.&&c.gas>=0.,"nonnegative phase volumes");
                ++checks;
            }
        }
    }
    rejects([&]{phases(box3,{{0,0,0},0});},"zero plane");
    auto shifted=box3; for(auto& x:shifted.shape.base)x[0]+=.125;
    rejects([&]{phases(shifted,{{1,0,0},.5});},"outside donor");
    std::cout<<"M7 PASS: 5 simplex oracles, 2 pure phases, "<<checks
             <<" two-phase fragment checks, max closure error="<<max_defect<<", 2 negative controls\n";
    return 0;
}
