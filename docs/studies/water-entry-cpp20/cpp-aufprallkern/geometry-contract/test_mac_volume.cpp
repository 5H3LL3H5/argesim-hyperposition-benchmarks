#include "mac_volume.hpp"
#include <iostream>
#include <set>
#include <tuple>

using namespace aufprall::geometry;
int main() try {
    constexpr Dimensions g{{5,4,3},{.0625,.125,.25}};
    constexpr std::size_t count=60;constexpr double dt=.125;
    std::array<std::vector<double>,3> speed;
    for(auto& d:speed)d.resize(count);
    for(std::size_t i=0;i<count;++i){
        const int x=static_cast<int>(i%5),y=static_cast<int>(i/5%4),z=static_cast<int>(i/20);
        speed[0][i]=(y-2)*.25;
        speed[1][i]=(z-1)*.125;
        speed[2][i]=(x-2)*.0625;
    }
    const auto audit=[&](){return volume_faces(g,{speed[0],speed[1],speed[2]},dt);};
    const auto face=audit();
    if(face.faces.size()!=3*count||face.cell_volume_m3!=.0625*.125*.25)
        throw std::runtime_error("face graph size or cell units");
    std::set<std::tuple<std::size_t,std::size_t,std::size_t>> physical;
    for(const auto& f:face.faces){
        const auto i=f.left,j=f.right;
        if(i==j||!physical.emplace(std::min(i,j),std::max(i,j),f.axis).second)
            throw std::runtime_error("duplicate positive face");
        if(f.carrier_m3!=speed[f.axis][i]*g.widths_m[(f.axis+1)%3]*g.widths_m[(f.axis+2)%3]*dt)
            throw std::runtime_error("MAC normal to SI volume mismatch");
    }
    require_fixed_incompressible(face,1.e-13);
    // Closed global net flux is not sufficient: tamper only one shared face.
    speed[1][0]+=.01;
    const auto bad=audit(); long double net=0;for(auto q:bad.outward_m3)net+=q;
    if(std::abs(net)>1.e-21L)throw std::runtime_error("test face incidence does not cancel globally");
    bool refused=false;try{require_fixed_incompressible(bad,1.e-13);}catch(const std::domain_error&){refused=true;}
    if(!refused)throw std::runtime_error("local carrier volume defect escaped");
    refused=false;try{(void)volume_faces(g,{speed[0],speed[1],{}},dt);}catch(const std::invalid_argument&){refused=true;}
    if(!refused)throw std::runtime_error("missing face component escaped");
    std::cout<<"PASS: 180 unique shared MAC faces, anisotropic SI area and local fixed-volume balance; perturbation rejected despite global cancellation. No general VOF map.\n";
    return 0;
} catch(std::exception const& e){std::cerr<<e.what()<<'\n';return 1;}
