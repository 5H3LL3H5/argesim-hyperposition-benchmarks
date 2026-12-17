#include "timestep_gate.hpp"
#include "geometry.hpp"
#include <iostream>

using namespace aufprall::departure;
namespace plic=aufprall::plic;
namespace donor=aufprall::donor_partition;
int main()try{
    const aufprall::local_mac::Field f{{.5,.25,1.},{.125,-.0625,.125},{.125,-.0625,.125}};
    const auto b=step_budget(f,1.);
    const auto p=donor::partition(plic::Plane{{1,0,0},.5},b.widths,donor::coordinate_order);
    // widths .25, .25, .125 on separate axes. Multiply the remaining widths
    // to derive the union, independently of any face assignment priority.
    constexpr double union_v=1.-.75*.75*.875;
    if(std::abs(b.max_dt_s-1.6)>1e-14||std::abs(p.united.carrier-union_v)>1e-14||
       std::abs(p.excess.carrier-(.625-union_v))>1e-14||!(p.excess.carrier>.1))
        throw std::runtime_error("analytic corner overlap did not match");
    bool refused=false;
    try{(void)step_budget(f,2.1);}catch(const std::domain_error&){refused=true;}
    if(!refused)throw std::runtime_error("combined CFL not rejected, all individual CFL <1");
    const auto grid=[&](Cell){return f;};
    auto c=box({0,0,0},{1,1,1}).points;
    for(auto& q:c){
        const Cell k{static_cast<int>(q[0]),static_cast<int>(q[1]),static_cast<int>(q[2])};
        const auto z=aufprall::mac_characteristics::backward(grid,{k,{0,0,0}},1.).point;
        for(unsigned j=0;j<3;++j)q[j]=z.cell[j]+z.xi[j];
    }
    const auto pieces=split_box(c.front(),c.back(),{3,3,3});
    if(pieces.size()!=8||std::abs(verify_partition(c.front(),c.back(),{3,3,3},pieces)-1.)>1e-14)
        throw std::runtime_error("unsplit characteristic geometry did not cover");
    const aufprall::local_mac::Field at_rest{{1,1,1},{0,0,0},{0,0,0}};
    if(!std::isinf(step_budget(at_rest,4.).max_dt_s))
        throw std::runtime_error("zero-velocity limit");
    std::cout<<"M15 PASS: combined bound "<<b.max_dt_s<<" s, independent face slabs overlap "
             <<p.excess.carrier<<" cell volumes at sum CFL .625; exact unsplit pullback closes\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
