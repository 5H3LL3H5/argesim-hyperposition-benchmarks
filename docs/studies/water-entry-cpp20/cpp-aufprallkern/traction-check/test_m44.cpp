#include "sphere_traction.hpp"
#include <iostream>
#include <map>

using namespace cp2::traction;
namespace {
using Cell=std::array<int,3>;
constexpr double h=.125,R=.16,dt=.03125;
constexpr Vec origin{.125,.25,.375};
constexpr int nm=24,np=48;
constexpr double weight=4.*std::numbers::pi_v<double>*R*R/(nm*np);

Vec point(Cell i){return {(i[0]+.5)*h,(i[1]+.5)*h,(i[2]+.5)*h};}
struct Scatter{
    std::map<Cell,Vec> field;
    double max_linear{},max_angular{};
    void track(Vec x,Vec J,bool nearest){
        const std::array<double,3> a{x.x/h-.5,x.y/h-.5,x.z/h-.5};
        Cell lo{};
        std::array<double,3> s{};
        for(unsigned j=0;j<3;++j) {
            lo[j]=static_cast<int>(std::floor(a[j]));s[j]=a[j]-lo[j];
        }
        Vec p{},l{};
        if(nearest){
            Cell c{};for(unsigned j=0;j<3;++j)c[j]=static_cast<int>(std::round(a[j]));
            field[c]=field[c]+J;p=J;l=cross(point(c)-origin,J);
        }else for(int b=0;b<8;++b){
            const auto wx=b&1?s[0]:1.-s[0],wy=b&2?s[1]:1.-s[1],wz=b&4?s[2]:1.-s[2];
            const Cell c{lo[0]+(b&1),lo[1]+((b>>1)&1),lo[2]+((b>>2)&1)};
            const auto k=J*(wx*wy*wz);
            field[c]=field[c]+k;p=p+k;l=l+cross(point(c)-origin,k);
        }
        max_linear=std::max(max_linear,norm(p-J));
        max_angular=std::max(max_angular,norm(l-cross(x-origin,J)));
    }
    Impulse sum()const{
        Impulse out{};
        for(const auto& [c,J]:field){
            out.linear=out.linear+J;
            out.angular_about_origin=out.angular_about_origin+cross(point(c)-origin,J);
        }
        return out;
    }
};
}
int main()try{
    Scatter good,bad;
    Impulse body{};
    // Position is constrained by an external actuator. It is not updated
    // using the reaction impulse. The latter is separately recorded.
    for(unsigned i=0;i<5;++i){
        const Vec center{.355+i*.07,.45,.53};
        const auto result=integrate(center,R,nm,np,origin,dt,[&](Vec x,Vec r){
            const auto n=r*(1./R);
            const Stress s{9.+2.*x.x-.5*x.z,{{Vec{0,2.*x.z,0},Vec{2.*x.z,0,0},Vec{}}}};
            const auto reverse=(n*s.pressure-matvec(s.viscous,n))*(dt*weight);
            good.track(x,reverse,false);bad.track(x,reverse,true);
            return s;
        });
        if(norm(result.body.linear)<1e-4||norm(result.body.angular_about_origin)<1e-4)
            throw std::runtime_error("degenerate prescribed motion control");
        body.linear=body.linear+result.body.linear;
        body.angular_about_origin=body.angular_about_origin+result.body.angular_about_origin;
    }
    const auto g=good.sum(),b=bad.sum();
    const auto f_res=norm(g.linear+body.linear),m_res=norm(g.angular_about_origin+body.angular_about_origin);
    const auto bad_res=norm(b.angular_about_origin+body.angular_about_origin);
    if(f_res>2e-14||m_res>2e-14||good.max_linear>2e-14||good.max_angular>2e-14||
       norm(b.linear+body.linear)>2e-14||bad.max_angular<1e-8||bad_res<1e-7)
        throw std::runtime_error("paired exchange or discriminating torque test failed");
    std::cout<<"M44 PASS: five prescribed positions; body/fluid linear defect "<<f_res
             <<" N s, angular defect "<<m_res<<" N m s; nearest balance loses torque "<<bad_res<<" N m s\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
