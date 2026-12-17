#include "reconstruct.hpp"
#include "../geometry-contract/mac_volume.hpp"
#include <iostream>
#include <limits>
using namespace aufprall::local_mac;
int main() try {
    constexpr Field f{{.125,.25,.5},{.125,-.25,.25},{.25,-.375,0.}};
    if(f.divergence()!=0)throw std::runtime_error("analytic nontrivial solenoidal local field");
    const auto mid=f.at({.5,.5,.5});
    if(mid!=V{.1875,-.3125,.125})throw std::runtime_error("wrong local affine velocity");
    for(unsigned a=0;a<3;++a)for(bool upper:{false,true}){
        V q{.25,.75,.5};q[a]=upper?1:0;
        const double normal=f.at(q)[a];
        q[(a+1)%3]=.0625;q[(a+2)%3]=.9375;
        if(f.at(q)[a]!=normal)throw std::runtime_error("normal flux not constant on RT0 face");
        // Tensor midpoint on 4x4 face sample: exact constant normal integral.
        double integral=0;for(int k=0;k<4;++k)for(int j=0;j<4;++j){
            q[(a+1)%3]=(j+.5)/4;q[(a+2)%3]=(k+.5)/4;integral+=f.at(q)[a]/16;
        }
        integral*=f.widths_m[(a+1)%3]*f.widths_m[(a+2)%3]*(upper?1.:-1.);
        if(integral!=f.outward_rate(a,upper))throw std::runtime_error("integrated face moment mismatch");
    }
    const Field adjacent{{.125,.25,.5},{.25,.25,-.25},{.375,.125,-.5}};
    if(adjacent.divergence()!=0||f.outward_rate(0,true)+adjacent.outward_rate(0,false)!=0)
        throw std::runtime_error("shared face normal continuity failed");
    auto bad=f;bad.plus_m_s[2]=.125;
    double sum=0;
    for(unsigned d=0;d<3;++d)sum+=bad.outward_rate(d,true)+bad.outward_rate(d,false);
    const auto Vcell=.125*.25*.5;
    if(bad.divergence()!=.25||sum!=.25*Vcell)
        throw std::runtime_error("input divergence was hidden");
    // Actual link to M2: prove all owned volumes reproduced on a full periodic
    // MAC ledger, not just manually entered local face boundary values.
    constexpr aufprall::geometry::Dimensions g{{5,4,3},{.0625,.125,.25}};
    constexpr std::size_t count=60;constexpr double dt=.125;
    std::array<std::vector<double>,3> normal;
    for(auto& d:normal)d.resize(count);
    for(std::size_t i=0;i<count;++i){
        const int x=static_cast<int>(i%5),y=static_cast<int>(i/5%4),z=static_cast<int>(i/20);
        normal[0][i]=(y-2)*.25;normal[1][i]=(z-1)*.125;normal[2][i]=(x-2)*.0625;
    }
    const auto mac=aufprall::geometry::volume_faces(g,{normal[0],normal[1],normal[2]},dt);
    std::array<V,count> lower{},upper{};
    for(const auto& v:mac.faces){upper[v.left][v.axis]=v.carrier_m3;lower[v.right][v.axis]=v.carrier_m3;}
    for(std::size_t i=0;i<count;++i){
        const auto cell=from_carrier(g.widths_m,lower[i],upper[i],dt);
        if(cell.divergence()!=0)throw std::runtime_error("real face ledger reconstruction not divergence free");
        for(unsigned j=0;j<3;++j){
            if(dt*cell.outward_rate(j,true)!=upper[i][j]||dt*cell.outward_rate(j,false)!=-lower[i][j])
                throw std::runtime_error("M2 MAC-ledger volume not reproduced");
        }
    }
    bool refused=false;
    try{(void)f.at({.5,-.001,.5});}catch(std::invalid_argument const&){refused=true;}
    if(!refused)throw std::runtime_error("outside query accepted");
    bad=f;bad.minus_m_s[0]=std::numeric_limits<double>::quiet_NaN();refused=false;
    try{(void)bad.divergence();}catch(std::invalid_argument const&){refused=true;}
    if(!refused)throw std::runtime_error("malformed normal velocity accepted");
    std::cout<<"PASS: RT0 anisotropic local reconstruction, six exact normal face moments and 60 cells from M2 ledger, shared-face continuity, divergence preservation, invalid query rejection. No trajectory/remap claim.\n";
    return 0;
}catch(std::exception const& e){std::cerr<<e.what()<<'\n';return 1;}
