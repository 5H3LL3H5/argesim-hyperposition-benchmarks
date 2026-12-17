#include "event_observer.hpp"
#include <array>
#include <initializer_list>
#include <iostream>
#include <limits>
#include <string_view>
#include <utility>

using namespace impact_events;
namespace {
void require(bool p, std::string_view failure="check failed") {
    if (!p) throw std::runtime_error(std::string(failure));
}
bool close(double a,double b) { return std::abs(a-b)<1e-13; }
template<class F> void rejected(F run) {
    try {run();} catch(const std::invalid_argument&) {return;}
    throw std::runtime_error("expected input rejection");
}
constexpr Grid g{16,12,12};
constexpr auto size=g.nz*g.ny*g.nx;
using Fraction=std::array<double,size>;
using Bytes=std::array<std::uint8_t,size>;
constexpr std::size_t idx(std::size_t z,std::size_t y,std::size_t x) { return (z*g.ny+y)*g.nx+x; }
struct Fixture {
    Fraction water;
    Bytes solid{},upper{},lower{},vents{};
    std::array<std::size_t,3> levels{5,6,7};
    Fixture() {
      solid[0]=1;
      for(std::size_t z=0;z<g.nz;++z)
        for(std::size_t y=0;y<g.ny;++y)
          for(std::size_t x=0;x<g.nx;++x) {
            auto i=idx(z,y,x);
            water[i]=z>=13?0.:1.;
            if (x>=5 && x<7 && y>=5 && y<7) {
                upper[i]=z>=8 && z<10;
                lower[i]=z>=3 && z<5;
            }
            vents[i]=(z==g.nz-1);
          }
    }
    void fill(std::size_t lo,std::size_t hi,double a) {
      for(auto z=lo;z<hi;++z) for(std::size_t y=5;y<7;++y) for(std::size_t x=5;x<7;++x)
        water[idx(z,y,x)]=a;
    }
    Snapshot read(std::size_t i,double alpha=.5,std::size_t minimum=8) const {
        return observe(g,static_cast<double>(i)*.001, i==0?.20:i==1?.03:-.01,
          water,solid,upper,lower,vents,{levels,.001,alpha,minimum});
    }
};
enum class Case { nothing,open,closed,split,deep_only,one_cell };
Snapshot fixture(std::size_t i,Case c,double a=.5) {
    Fixture f;
    if (c!=Case::nothing) f.fill(3,10,0.);
    if (c==Case::open || c==Case::deep_only) f.fill(10,13,0.);
    if (c==Case::split || c==Case::deep_only || c==Case::one_cell) f.fill(6,7,1.);
    if (c==Case::one_cell) f.water[idx(6,5,5)]=.5;
    return f.read(i,a);
}
Events run(std::initializer_list<Case> sequence) {
    std::vector<Snapshot> series;
    std::size_t i=0;
    for (auto c:sequence) series.push_back(fixture(i++,c));
    return infer(series);
}
void bracket(const Bracket& b,double a,double z) { require(close(b.lower_s,a) && close(b.upper_s,z)); }
void test_distinct() {
    using enum Case;
    auto r=run({nothing,nothing,open,open,closed,closed,split,split});
    require(r.contact && r.upper_to_vent_loss && r.upper_to_lower_loss);
    require(close(r.contact->linear_estimate_s,.00175));
    bracket(r.upper_to_vent_loss->bracket,.003,.004);
    bracket(r.upper_to_lower_loss->bracket,.005,.006);
    require(close(r.upper_to_vent_loss->confirmed_s,.005));
}
void test_deep_only() {
    using enum Case;
    auto r=run({nothing,nothing,open,open,deep_only,deep_only});
    require(!r.upper_to_vent_loss && r.upper_to_lower_loss);
    bracket(r.upper_to_lower_loss->bracket,.003,.004);
}
void test_surface_only() {
    using enum Case;
    auto r=run({nothing,nothing,open,open,closed,closed,closed});
    require(r.upper_to_vent_loss && !r.upper_to_lower_loss);
    bracket(r.upper_to_vent_loss->bracket,.003,.004);
}
void test_no_cavity() {
    using enum Case;
    auto r=run({nothing,nothing,nothing,nothing,nothing,nothing});
    require(r.contact && !r.upper_to_vent_loss && !r.upper_to_lower_loss);
}
void test_one_frame() {
    using enum Case;
    auto r=run({nothing,nothing,open,closed,open,open});
    require(!r.upper_to_vent_loss && !r.upper_to_lower_loss);
}
void test_gas_disappears() {
    using enum Case;
    auto r=run({nothing,nothing,open,open,nothing,nothing});
    require(!r.upper_to_vent_loss && !r.upper_to_lower_loss);
}
void test_synthetic_threshold() {
    require(!fixture(3,Case::one_cell,.45).upper_to_lower);
    require(fixture(3,Case::one_cell,.55).upper_to_lower);
}
void test_resolved_area() {
    auto s=fixture(3,Case::closed); require(s.min_component_section_m2.has_value());
    require(close(*s.min_component_section_m2,4e-6));
}
void test_duplicate_time_and_nonfinite() {
    const auto s=fixture(2,Case::open);
    rejected([&]{ const std::array r{s,s}; infer(r); });
    rejected([&]{ std::array r{s}; r[0].t_s=std::numeric_limits<double>::infinity(); infer(r); });
    rejected([&]{ Fixture f; f.water[0]=std::numeric_limits<double>::quiet_NaN(); f.read(0); });
    rejected([&]{ const std::array r{s}; infer(r,0); });
}
void test_invalid_masks_and_grid() {
    rejected([&]{ Fixture f; f.upper[idx(3,5,5)]=1; f.read(0); });
    rejected([&]{ Fixture f; f.solid[0]=2; f.read(0); });
    rejected([&]{ Fixture f; f.levels[2]=16; f.read(0); });
    rejected([&]{ constexpr auto big=std::numeric_limits<std::size_t>::max()/2+1;
      Fixture f; observe({big,2,2},0.,0.,f.water,f.solid,f.upper,f.lower,f.vents,{f.levels,.001}); });
    rejected([&]{ Fixture f; observe(g,0.,0.,{},f.solid,f.upper,f.lower,f.vents,{f.levels,.001}); });
}
void test_no_corner_adjacency_and_no_periodic_wrap() {
    constexpr Grid small{2,3,3};
    std::array<double,18> a; a.fill(1.);
    std::array<std::uint8_t,18> s{},u{},l{},v{};
    a[0]=a[2]=a[13]=0.; u[0]=1;l[2]=1;v[13]=1;
    // 0↔2 could only connect by periodic wrap; 0↔13 by diagonal.
    constexpr std::array<std::size_t,1> levels{0};
    auto x=observe(small,0.,1.,a,s,u,l,v,{levels,1.,.5,1});
    require(x.cavity_resolved && !x.upper_to_lower && !x.upper_to_vent);
    x=observe(small,0.,1.,a,s,u,l,v,{levels,1.,.5,2});
    require(!x.cavity_resolved);
}
void test_extreme_contact_interpolation() {
    constexpr auto d=std::numeric_limits<double>::max();
    const std::array<Snapshot,2> s{{{-d,d,false,false,false,{}},{d,-d,false,false,false,{}}}};
    auto r=infer(s);
    require(r.contact && r.contact->linear_estimate_s==0.);
}
}
int main() {
    const std::pair<std::string_view,void(*)()> tests[]={
        {"distinct_seals",test_distinct},{"deep_only_open_top",test_deep_only},
        {"surface_only_connected_bottom",test_surface_only},{"no_cavity",test_no_cavity},
        {"one_frame_disconnect",test_one_frame},{"vanishing_gas",test_gas_disappears},
        {"near_threshold_bridge",test_synthetic_threshold},{"resolved_plane_area",test_resolved_area},
        {"bad_chronology_nan_and_sustain",test_duplicate_time_and_nonfinite},
        {"bad_masks_size_overflow_and_levels",test_invalid_masks_and_grid},
        {"six_connectivity_no_wrap_and_resolution",test_no_corner_adjacency_and_no_periodic_wrap},
        {"extreme_contact_interpolation",test_extreme_contact_interpolation},
    };
    for (auto [name,test]:tests) {
        try { test(); } catch(const std::exception& e) {
            std::cerr<<"FAIL "<<name<<": "<<e.what()<<"\n";return 1;
        }
        std::cout<<"PASS "<<name<<"\n";
    }
    std::cout<<std::size(tests)<<"/"<<std::size(tests)<<" event tests passed\n";
    return 0;
}
