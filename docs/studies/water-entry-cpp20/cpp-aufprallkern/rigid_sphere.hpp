#pragma once
#include <array>
#include <cmath>
#include <stdexcept>

namespace aufprall {
using Vec=std::array<double,3>;
inline Vec add(Vec a,Vec b){return {a[0]+b[0],a[1]+b[1],a[2]+b[2]};}
inline Vec scale(double a,Vec b){return {a*b[0],a*b[1],a*b[2]};}
inline Vec cross(Vec a,Vec b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
inline bool finite(Vec a){return std::isfinite(a[0])&&std::isfinite(a[1])&&std::isfinite(a[2]);}
struct Sphere {
    double mass, radius;
    Vec position, velocity, omega;
    std::array<double,4> orientation{1.,0.,0.,0.}; // Einheitliches Quaternion, skalar zuerst.
    double inertia()const{return .4*mass*radius*radius;}
};
struct Exchange {Vec body, fluid, body_torque, fluid_torque_about_centre;};
inline Exchange contact_impulse(Sphere& b,Vec lever,Vec impulse){
    const double j=b.inertia();
    if(!(b.mass>0&&b.radius>0&&j>0)||!std::isfinite(b.mass)||!std::isfinite(j)||
       !finite(lever)||!finite(impulse)||!finite(b.velocity)||!finite(b.omega))
        throw std::invalid_argument("invalid sphere or impulse");
    const auto torque=cross(lever,impulse);
    const auto velocity=add(b.velocity,scale(1./b.mass,impulse));
    const auto omega=add(b.omega,scale(1./j,torque));
    if(!finite(torque)||!finite(velocity)||!finite(omega))throw std::domain_error("impulse overflow");
    b.velocity=velocity; b.omega=omega;
    return {impulse,scale(-1.,impulse),torque,scale(-1.,torque)};
}
inline void advance_pose(Sphere& b,double dt){
    if(!(dt>0)||!std::isfinite(dt)||!finite(b.position)||!finite(b.velocity)||!finite(b.omega))
        throw std::invalid_argument("invalid pose step");
    const double speed=std::hypot(b.omega[0],b.omega[1],b.omega[2]);
    const double angle=dt*speed*.5;
    const auto r=speed==0?Vec{0,0,0}:scale(std::sin(angle)/speed,b.omega);
    const double c=std::cos(angle);
    const auto old=b.orientation;
    const Vec q{old[1],old[2],old[3]};
    const auto tail=add(add(scale(c,q),scale(old[0],r)),cross(r,q));
    const double head=c*old[0]-r[0]*q[0]-r[1]*q[1]-r[2]*q[2];
    const double norm=std::hypot(head,std::hypot(tail[0],tail[1],tail[2]));
    const auto p=add(b.position,scale(dt,b.velocity));
    if(!(norm>0)||!std::isfinite(norm)||!finite(p))throw std::domain_error("invalid updated pose");
    b.position=p;
    b.orientation={head/norm,tail[0]/norm,tail[1]/norm,tail[2]/norm};
}
}
