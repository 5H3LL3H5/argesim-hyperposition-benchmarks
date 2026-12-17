#include "trace.hpp"
#include <iostream>
#include <cstdlib>

using namespace aufprall::mac_characteristics;
void require(bool v,const char* s){if(!v){std::cerr<<s<<'\n';std::exit(1);}}
double pos(const Point& p,unsigned j){return p.cell[j]+p.xi[j];}
template<class E,class F> void rejects(F f,const char* msg){
    try{f();}catch(const E&){return;} require(false,msg);
}
int main(){
    using aufprall::local_mac::Field;
    const auto affine=[](Cell c){
        const auto i=static_cast<double>(c[0]),j=static_cast<double>(c[1]);
        return Field{{1,1,1},{1.+.5*i,-1.-.5*j,.6},{1.5+.5*i,-1.5-.5*j,.6}};
    };
    const Point start{{3,1,2},{.3,.4,.7}};
    const double t=1.3;
    const V exact{5.3*std::exp(-.5*t)-2.,3.4*std::exp(.5*t)-2.,2.7-.6*t};
    for(int n:{1,2,4,8,16,32,64}){
        auto p=start;unsigned hits=0;
        for(int k=0;k<n;++k){const auto r=backward(affine,p,t/n);p=r.point;hits+=r.events;}
        double e=0.;
        for(unsigned d=0;d<3;++d)e=std::max(e,std::abs(pos(p,d)-exact[d]));
        require(e<3e-14,"independent global affine oracle");require(hits==7,"crossing count");
        std::cout<<"affine substeps="<<n<<" crossings="<<hits<<" max_error="<<e<<'\n';
    }
    const auto uniform=[](Cell){return Field{{1,1,1},{1,1,1},{1,1,1}};};
    auto corner=backward(uniform,{{1,1,1},{.2,.2,.2}},.2);
    require(corner.events==1&&corner.point.cell==Cell{0,0,0}&&corner.point.xi==V{1,1,1},"corner ownership");
    auto edge=backward(uniform,{{1,1,1},{0,0,.4}},.1);
    require(edge.events==1&&edge.point.cell==Cell{0,0,1},"zero-time edge");
    auto trap=[](Cell){return Field{{1,1,1},{0,0,0},{1,0,0}};};
    auto fixed=backward(trap,{{0,0,0},{0,.4,.5}},10);
    require(fixed.events==0&&fixed.point.xi==V{0,.4,.5},"equilibrium owns start");
    auto slow=backward(trap,{{0,0,0},{.4,.4,.5}},10);
    require(slow.events==0&&std::abs(slow.point.xi[0]-.4*std::exp(-10))<1e-16,"no crossing stationary face");
    auto stiff=backward(trap,{{0,0,0},{0,.4,.5}},1000);
    require(stiff.events==0&&stiff.point.xi==fixed.point.xi,"long equilibrium");
    const auto stretched=[](Cell c){return Field{{c[0]>0?2.:0.5,1,1},{1,0,0},{1,0,0}};};
    const auto stretch=backward(stretched,{{1,0,0},{.25,.25,.5}},.75);
    require(stretch.events==1&&stretch.point.cell==Cell{0,0,0}&&stretch.point.xi==V{.5,.25,.5},"physical duration on unequal widths");
    const auto piecewise=[](Cell c){
        const double v=c[0]>=0?0.25:-0.5;
        return Field{{1,1,1},{1,v,0},{1,v,0}};
    };
    auto jump=backward(piecewise,{{0,0,0},{.25,.25,.5}},.75);
    require(jump.events==1&&std::abs(pos(jump.point,0)+.5)<1e-15&&
        std::abs(pos(jump.point,1)-.4375)<1e-15,"switch tangential velocity at face");
    const auto broken=[](Cell c){
        const double v=c[0]>=0?1.:2.;
        return Field{{1,1,1},{v,0,0},{v,0,0}};
    };
    rejects<std::domain_error>([&]{backward(broken,{{0,0,0},{.25,.5,.5}},1.);},"face mismatch");
    rejects<std::runtime_error>([&]{backward(uniform,start,1.,0);},"event budget");
    rejects<std::invalid_argument>([&]{backward(uniform,start,-1.);},"time");
    rejects<std::overflow_error>([&]{backward(uniform,{{std::numeric_limits<int>::min(),0,0},{0,1,1}},1.);},"index");
    std::cout<<"corner/edge/tangent jump/equilibrium/unequal widths and 4 negative controls PASS\n";
    return 0;
}
