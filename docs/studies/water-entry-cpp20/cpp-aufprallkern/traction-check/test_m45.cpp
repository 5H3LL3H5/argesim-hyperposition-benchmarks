#include "sphere_traction.hpp"
#include "../rigid_sphere.hpp"
#include <iostream>

using namespace cp2::traction;
namespace {
constexpr double R=.0286,mu=.2,dt=.03125;
constexpr Vec G{.1,-.2,.3},center{.35,.72,.26};
constexpr Vec origin0{0,0,0},origin1{.73,.11,-.26};
constexpr double vol=4.*std::numbers::pi_v<double>*R*R*R/3.;
constexpr double resistance=8.*std::numbers::pi_v<double>*mu*R*R*R;
auto evaluate(Vec omega,Vec reference) {
    return integrate(center,R,256,512,reference,dt,[&](Vec,Vec r){
        const auto w=cross(omega,r),n=r*(1./R);
        const std::array<double,3> a{w.x,w.y,w.z},b{n.x,n.y,n.z};
        Stress s{1.+dot(G,r),{}};
        for(unsigned i=0;i<3;++i){
            std::array<double,3> z{};
            for(unsigned j=0;j<3;++j)z[j]=-3.*mu/R*(a[i]*b[j]+b[i]*a[j]);
            s.viscous[i]={z[0],z[1],z[2]};
        }
        return s;
    });
}
}
int main()try{
    for(Vec w:{Vec{.05,-.10,.08},Vec{-.05,.10,-.08}}){
        auto a=evaluate(w,origin0),b=evaluate(w,origin1);
        const auto F=G*(-vol),T=w*(-resistance);
        const auto M0=(T+cross(center-origin0,F))*dt;
        const auto M1=(T+cross(center-origin1,F))*dt;
        const auto tol=4e-5*norm(T)*dt;
        const auto res0=norm(a.body.angular_about_origin-M0);
        const auto res1=norm(b.body.angular_about_origin-M1);
        const auto moment_move=cross(origin0-origin1,a.body.linear);
        if(res0>tol||res1>tol||norm(a.body.linear-F*dt)>4e-5*norm(F)*dt||
           norm(a.body.angular_about_origin+a.fluid.angular_about_origin)>1e-15||
           norm(b.body.angular_about_origin+b.fluid.angular_about_origin)>1e-15||
           norm(b.body.angular_about_origin-a.body.angular_about_origin-moment_move)>1e-15||
           norm(moment_move)<1e-8||dot(w,a.viscous.torque_about_center)>=0.)
            throw std::runtime_error("rotating-sphere reaction or origin transport failed");
        // Prescribed rotation held by an actuator; advancing pose does not
        // apply both the hydrodynamic moment and its actuator compensation.
        aufprall::Sphere sphere{.17,R,{center.x,center.y,center.z},{0,0,0},{w.x,w.y,w.z}};
        aufprall::advance_pose(sphere,dt);
        if(std::abs(sphere.orientation[0]-std::cos(norm(w)*dt*.5))>2e-15)
            throw std::runtime_error("prescribed quaternion update mismatch");
        std::cout<<"torque_residual_at_origin0_Nms="<<res0<<" origin1_Nms="<<res1
                 <<" offset_moment_change_Nms="<<norm(moment_move)
                 <<" dissipated_power_W="<<-dot(w,a.viscous.torque_about_center)<<'\n';
    }
    std::cout<<"M45 PASS: opposite spins, moment reaction and nontrivial common-origin shift\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
