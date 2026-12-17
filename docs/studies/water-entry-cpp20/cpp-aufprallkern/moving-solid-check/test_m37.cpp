#include "fluid_gcl.hpp"
#include "../pressure_mac.hpp"
#include <iostream>

int main()try {
    using namespace aufprall::moving_gcl;
    const cp2::moving::Grid solid{{0,0,0},.125,8,8,8};
    const Grid fluid{8,8,8,.125};
    const cp2::moving::Sphere s{{.4375,.4375,.5},.219};
    constexpr double dt=.0625;
    const Field rho(fluid.n(),998.2);
    Faces u{Field(fluid.n()),Field(fluid.n()),Field(fluid.n())};
    for(std::size_t i=0;i<fluid.n();++i){
        u[0][i]=static_cast<double>(i%8)*.03125;
        u[1][i]=.125*(static_cast<double>(i%8)-3);
    }
    const auto p=project(fluid,rho,u,dt);
    const auto a=aufprall::geometry::volume_faces({{8,8,8},{.125,.125,.125}},
                                                {p.flux[0],p.flux[1],p.flux[2]},dt);
    aufprall::geometry::require_fixed_incompressible(a,1e-12);
    double max=0.;unsigned opened=0,closed=0;
    for(const double shift:{-.125,.125}){
        auto d=cp2::moving::manufacture(solid,s,shift,24,998.2,{0,0,0});
        const auto joined=couple(solid,a,d);
        max=std::max(max,require_gcl(joined,d.cells,1e-12));
        long double v0=0.,v1=0.;
        for(auto c:d.cells){
            v0+=c.old_fluid;v1+=c.new_fluid;
            opened+=c.old_fluid==0.&&c.new_fluid>0.;
            closed+=c.new_fluid==0.&&c.old_fluid>0.;
        }
        if(std::abs(v1-v0)>1e-15||!std::ranges::any_of(joined.faces,[](const auto& f){return f.axis==1&&f.carrier_m3!=0.;}))
            throw std::runtime_error("physical volume or transverse carrier lost");
        bool invalid=false;
        try{(void)require_gcl(a,d.cells,1e-12);}catch(const std::domain_error&){invalid=true;}
        if(!invalid)throw std::runtime_error("discarded solid sweep was accepted");
        d.x_faces[solid.ix(3,3,3)].fluid+=1e-6;
        invalid=false;
        try{(void)require_gcl(couple(solid,a,d),d.cells,1e-12);}catch(const std::domain_error&){invalid=true;}
        if(!invalid)throw std::runtime_error("balanced-global corrupted face was accepted");
    }
    if(opened==0||closed==0)throw std::runtime_error("test did not include complete coverage changes");
    std::cout<<"M37 PASS: "<<opened<<" newly opened, "<<closed<<" closed cells; max local residual "
             <<max<<" m3; omitted sweep and single shared-face defects caught\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
