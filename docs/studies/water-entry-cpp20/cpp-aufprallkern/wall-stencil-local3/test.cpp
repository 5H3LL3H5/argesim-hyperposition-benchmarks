#include "adaptive.hpp"
#include <iostream>
#include <iomanip>
#include <numbers>

using namespace sealed;
using namespace adaptive_hf;
int main(){
    const Grid g({19,19,19},.02);
    std::cout<<std::setprecision(12);
    for(double deg:{68.,120.})for(bool wall:{false,true})for(int d=0;d<(wall?2:3);++d)for(int s:{-1,1}){
        V a(g.size());
        const Cell p={9,9,wall?0:9};
        const int b=d==0?1:0,c=d==2?1:2;
        const double C=std::cos(deg*std::numbers::pi_v<double>/180.);
        const double v=.16,w=wall?-C/std::sqrt(1-C*C)*std::hypot(1.,v):.31;
        for(int k=0;k<19;++k)for(int j=0;j<19;++j)for(int i=0;i<19;++i){
            const Cell q{i,j,k};
            double fill=0.;
            for(int u=0;u<8;++u)for(int z=0;z<8;++z){
                const double yy=q[b]-p[b]+(u+.5)/8-.5;
                const double zz=q[c]-p[c]+(z+.5)/8-(wall?0.:.5);
                const double x=.20+v*yy+w*zz;
                fill+=std::clamp(x-s*(q[d]-p[d])+.5,0.,1.);
            }
            a[g.id(i,j,k)]=fill/64;
        }
        const auto u=select(g,a,p,C);
        if(!u||u->axis!=d||u->sign!=s||std::abs(u->k)>2e-10)
            throw std::runtime_error("flat or orientation test");
        std::cout<<"theta="<<deg<<" wall="<<wall<<" axis="<<d<<" sign="<<s<<" k="<<u->k<<"\n";
        // Multiple fronts or unresolved plateau in the fixed center column must not fit this direction.
        auto idx=[&](int o){auto q=p;q[d]+=s*o;return g.id(q[0],q[1],q[2]);};
        auto q=a;q[idx(3)]=.5;
        if(fit(g,q,p,d,s,4,4,C))throw std::runtime_error("second crossing admitted");
        q=a;q[idx(0)]=.5;q[idx(1)]=.5;
        if(fit(g,q,p,d,s,4,4,C))throw std::runtime_error("mixed plateau admitted");
        if(wall){
            auto v=p;v[b]+=2;v[d]+=3*s;
            q=a;q[g.id(v[0],v[1],v[2])]=.5;
            if(fit(g,q,p,d,s,4,4,C))
                throw std::runtime_error("masked outer second front");
        }
        q=a;q[idx(-4)]=.999;
        if(fit(g,q,p,d,s,4,4,C))throw std::runtime_error("missing endpoint admitted");
    }
    V solid(g.size(),1.);
    if(select(g,solid,{9,9,0},.4)||select(g,solid,{0,0,0},.4))
        throw std::runtime_error("false bulk or corner stencil");
    std::cout<<"PASS: 20 orientation fixtures, disconnected front, mixed plateau, incomplete endpoints; outer second front rejected\n";
}
