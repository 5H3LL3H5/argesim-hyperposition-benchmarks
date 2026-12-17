#include "first_contact.hpp"
#include <algorithm>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>

using namespace water_entry;
constexpr real U=1.72L, R=.0286L, G=9.80665L;
static unsigned groups{};
void check(bool q, const char* m) { if (!q) throw std::runtime_error(m); }
bool near(real a, real b) {
    return std::abs(a-b) <= 64*std::numeric_limits<real>::epsilon()*
        std::max({std::abs(a),std::abs(b),1e-12L});
}
void empty(const result& r, kind k) { check(r.status==k && !r.event,"wrong empty result"); }
void event(const result& r, kind k, real t, real v) {
    check(r.status==k && r.event && near(r.event->time_s,t) &&
          near(r.event->normal_velocity_m_s,v),"wrong event");
}
int main() try {
    const real H=U*U/(2*G), T=U/G;  // independent energy and impulse from rest
    const flight ref{H+R,R,0,0,G};
    {
        first_contact o(ref); empty(o.advance_to(.17L),kind::no_contact);
        auto x=o.advance_to(.18L); event(x,kind::entering,T,-U);
        const auto t=x.event->time_s;
        check(t>=.17L && t<=.18L && near(.5L*G*t*t,H),"analytic bracket/residual");
        empty(o.advance_to(.18L),kind::latched); empty(o.advance_to(1),kind::latched);
        std::cout << std::setprecision(13) << "synthetic release: h=" << H
                  << " m; t=" << t << " s; vz=" << x.event->normal_velocity_m_s
                  << " m/s; bracket=[0.17,0.18] s\n"; ++groups;
    }
    {
        for(int mode=0;mode<3;++mode) {
            first_contact o(ref); real a=0, tb=0; int n=0;
            for(int i=1;i<=200;++i) {
                tb += mode==0?.002L : mode==1?(i%2?.0017L:.0063L):.19L;
                auto x=o.advance_to(tb);
                if (x.event) {
                    check(a<=x.event->time_s && x.event->time_s<=tb,"escaped variable-step bracket");
                    event(x,kind::entering,T,-U); ++n;
                }
                a=tb;
            }
            check(n==1,"missing or duplicate contact");
        } ++groups;
    }
    {
        first_contact o({1.25L,.25L,0,0,8}); // exact contact at .5 s
        empty(o.advance_to(std::nextafter(.5L,0.L)),kind::no_contact);
        event(o.advance_to(.5L),kind::entering,.5L,-4); empty(o.advance_to(.5L),kind::latched); ++groups;
    }
    {
        first_contact o({1.25L,.25L,0,0,0}); empty(o.advance_to(99),kind::no_contact);
        first_contact sep({R,R,0,.5L,0}); empty(sep.advance_to(99),kind::no_contact);
        first_contact skim({R,R,0,0,0}); event(skim.advance_to(.2L),kind::grazing,0,0);
        empty(skim.advance_to(.4L),kind::latched); ++groups;
    }
    {
        first_contact o({R-.001L,R,0,-1,G}); empty(o.advance_to(0),kind::already_immersed);
        empty(o.advance_to(1),kind::latched);
        first_contact rest({R,R,0,0,G}); event(rest.advance_to(0),kind::entering_from_rest,0,0);
        first_contact down({R,R,0,-.3L,G}); event(down.advance_to(0),kind::entering,0,-.3L); ++groups;
    }
    {
        first_contact up({R,R,0,2,4}); empty(up.advance_to(.75L),kind::no_contact);
        event(up.advance_to(1),kind::entering,1,-2); ++groups;
    }
    {
        // Construct by backward kinematics; nonzero plane elevation and upward launch.
        const real duration=.30L, v0=-U+G*duration, gap=U*duration-.5L*G*duration*duration;
        first_contact o({.75L+R+gap,R,.75L,v0,G});
        empty(o.advance_to(.29L),kind::no_contact); event(o.advance_to(.31L),kind::entering,duration,-U); ++groups;
    }
    {
        first_contact o({.625L,.125L,0,-.5L,0}); event(o.advance_to(1),kind::entering,1,-.5L);
        try { (void)o.advance_to(.9L); check(false,"time reversal accepted"); } catch (const std::invalid_argument&) {}
        try { (void)first_contact({0,-1,0,0,G}); check(false,"negative radius accepted"); } catch (const std::invalid_argument&) {}
        try { (void)first_contact({R,R,0,0,-1}); check(false,"negative g accepted"); } catch (const std::invalid_argument&) {}
        try { (void)o.advance_to(std::numeric_limits<real>::quiet_NaN()); check(false,"NaN accepted"); } catch (const std::invalid_argument&) {}
        ++groups;
    }
    std::cout << "PASS: " << groups << " analytical test groups (C++20).\n";
    return 0;
} catch(const std::exception& e) {std::cerr << "FAIL: " << e.what() << '\n';return 1;}
