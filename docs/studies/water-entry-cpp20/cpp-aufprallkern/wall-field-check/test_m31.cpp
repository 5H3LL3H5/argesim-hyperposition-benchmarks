#include "wall_ledger.hpp"
#include <array>
#include <numbers>
#include <iostream>
#include <type_traits>

using namespace aufprall::wall;
int main()try{
    constexpr double rw=998.2,ra=1.204,dv=.00005;
    static_assert(!std::is_constructible_v<std::span<const FluidCell>,std::span<const GeometryGhost>>);
    unsigned n=0;
    for(const auto deg:{68.,120.}){
        const double cot=1./std::tan(deg*std::numbers::pi_v<double>/180.);
        const auto f=.5-cot/4.,g=.5+cot/4.;
        const std::array<FluidCell,2> inside{{{f,dv},{.25,2*dv}}};
        const std::array<GeometryGhost,1> ghost{{{g}}},different{{{1.-g}}};
        const auto s=geometry_strip(inside,ghost),t=geometry_strip(inside,different);
        const auto m=mass(inside,rw,ra);
        const std::array<FluidCell,3> broken{{inside[0],inside[1],{g,dv}}};
        const auto bad=mass(broken,rw,ra);
        if(s[0]!=g||t[0]!=1.-g||s[0]==t[0]||s[1]!=f||t[1]!=f||
           std::abs(m.water_kg-dv*rw*(f+.5))>1e-16||
           std::abs(m.air_kg-dv*ra*(2.5-f))>1e-16||
           std::abs(bad.water_kg-m.water_kg-g*dv*rw)>1e-16||
           std::abs(bad.air_kg-m.air_kg-(1.-g)*dv*ra)>1e-16)
            throw std::runtime_error("wall mass/geometric separation failed");
        ++n;
    }
    bool bad=false;
    const std::array<FluidCell,1> wrong{{{.5,0.}}};
    try{(void)mass(wrong,rw,ra);}catch(const std::invalid_argument&){bad=true;}
    if(!bad)throw std::runtime_error("invalid physical volume passed");
    std::cout<<"M31 PASS: "<<n<<" wall angles; ghosts alter reconstruction only; leaked water and air masses reproduced independently\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
