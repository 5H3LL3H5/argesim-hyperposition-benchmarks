#include "geometry.hpp"
#include <iostream>
#include <cstdlib>

using namespace aufprall::departure;
void require(bool v,const char* s){if(!v){std::cerr<<s<<'\n';std::exit(1);}}
template<class F> void rejects(F f,const char* msg){
    try{f();}catch(const std::invalid_argument&){return;} require(false,msg);
}
int main(){
    using namespace aufprall::mac_characteristics;
    using aufprall::local_mac::Field;
    const auto grid=[](Cell){return Field{{1,1,1},{.8,-1.2,.6},{.8,-1.2,.6}};};
    const auto target=box({0,2,0},{1,3,1});
    auto corners=target.points;
    for(auto& x:corners){
        Cell c{}; for(unsigned j=0;j<3;++j)c[j]=static_cast<int>(x[j]);
        const auto b=backward(grid,{c,{0,0,0}},.5).point;
        for(unsigned j=0;j<3;++j)x[j]=b.cell[j]+b.xi[j];
    }
    const auto from=hexa(corners);
    require(std::abs(audit(from).volume-1.)<2e-15,"closed swept footprint");
    const auto lo=corners[0],hi=corners[7];
    const Cell period{3,3,3};
    auto p=split_box(lo,hi,period);
    require(p.size()==8,"edge/corner recipients");
    require(p[0].image==Cell{-1,2,-1}&&p[0].canonical==Cell{2,2,2},"periodic negative seam");
    require(p[7].image==Cell{0,3,0}&&p[7].canonical==Cell{0,0,0},"periodic positive seam");
    require(std::abs(verify_partition(lo,hi,period,p)-1.)<2e-15,"closed donor coverage");
    auto lost=p;lost.pop_back();
    rejects([&]{verify_partition(lo,hi,period,lost);},"missing fragment");
    auto dup=p;dup.push_back(p[0]);
    rejects([&]{verify_partition(lo,hi,period,dup);},"duplicate fragment");
    auto inward=from; std::reverse(inward.faces[0].begin(),inward.faces[0].end());
    rejects([&]{audit(inward);},"inward orientation");
    auto open=from; open.faces.pop_back();
    rejects([&]{audit(open);},"unclosed surface");
    std::cout<<"M5 PASS: verified closed source and target 3D cells, eight disjoint fragments, two seam signs, four negative controls\n";
    return 0;
}
