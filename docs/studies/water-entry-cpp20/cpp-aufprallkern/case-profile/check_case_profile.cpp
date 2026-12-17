#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <optional>
#include <stdexcept>
#include <string_view>

namespace {
struct Parameters {
    std::string_view id;
    double contact_angle_deg,contact_angle_uncertainty_deg;
    double diameter_m,solid_density,impact_speed,impact_speed_uncertainty,spin_rad_s;
};
struct FluidReference {double density,air_density,viscosity_kin,sigma,g;};
struct Admission {
    std::optional<double> tank_width_m,water_depth_m,seconds_per_camera_sample;
    bool physical_release_bound=false,wall_model_qualified=false,body_coupling_qualified=false;
    bool can_run_reference()const {
        return tank_width_m&&water_depth_m&&physical_release_bound&&wall_model_qualified&&body_coupling_qualified;
    }
    bool can_time_validate()const{return seconds_per_camera_sample.has_value();}
};
constexpr std::array<Parameters,2> cases{{
    {"B-I",68.,10.,.0572,1740.,1.72,.10,0.},
    {"B-II",120.,10.,.0572,1740.,1.72,.10,0.}
}};
constexpr FluidReference water_at_twenty{998.2,1.204,1.004e-6,.0728,9.80665};
void shape_check(Parameters p){
    if(p.id.empty()||!(std::isfinite(p.contact_angle_deg)&&p.contact_angle_deg>0&&p.contact_angle_deg<180)||
       !(p.diameter_m>0&&p.solid_density>0&&p.impact_speed>0&&p.impact_speed_uncertainty>=0&&p.contact_angle_uncertainty_deg>=0))
        throw std::invalid_argument("invalid case parameters");
    const auto lo=p.contact_angle_deg-p.contact_angle_uncertainty_deg,hi=p.contact_angle_deg+p.contact_angle_uncertainty_deg;
    if(lo<=0||hi>=180||p.impact_speed<=p.impact_speed_uncertainty) throw std::invalid_argument("invalid parameter interval");
}
}
int main() try {
    constexpr Admission gate{};
    if(gate.can_run_reference()||gate.can_time_validate())
        throw std::runtime_error("unknown conditions entered as reference-ready");
    std::cout<<std::setprecision(11);
    for(const auto& p:cases){
        shape_check(p);
        const auto f=water_at_twenty;
        const double R=p.diameter_m/2,m=p.solid_density*4*std::numbers::pi_v<double>*R*R*R/3;
        const double Re=p.impact_speed*p.diameter_m/f.viscosity_kin;
        const double We=f.density*p.impact_speed*p.impact_speed*p.diameter_m/f.sigma;
        const double Fr=p.impact_speed/std::sqrt(f.g*p.diameter_m);
        if(!(m>.170&&m<.171&&Re>97000&&Re<99000&&We>2300&&We<2340&&Fr>2.28&&Fr<2.32))
            throw std::runtime_error("dimensionless reference drift");
        std::cout<<p.id<<" angle_deg="<<p.contact_angle_deg<<" uncertainty_deg="<<p.contact_angle_uncertainty_deg
                 <<" impact_speed_m_s="<<p.impact_speed<<" speed_uncertainty_m_s="<<p.impact_speed_uncertainty
                 <<" radius_m="<<R<<" mass_kg="<<m<<" Re_D="<<Re<<" We_D="<<We<<" Fr_D="<<Fr<<"\n";
    }
    auto bad=cases[0];bad.contact_angle_deg=185.;
    bool rejected=false;try{shape_check(bad);}catch(const std::invalid_argument&){rejected=true;}
    if(!rejected)throw std::runtime_error("bad boundary angle accepted");
    std::cout<<"PASS: two case identities and scales; physical execution/time comparison NOT ADMITTED. "
      <<"Tank dimensions, water depth, initial release bound, qualified dynamic wall/body and absolute frame mapping pending. "
      <<"Water properties at 20 C are simulation assumptions, not measured case data.\n";
    return 0;
}catch(std::exception const& e){std::cerr<<e.what()<<'\n';return 1;}
