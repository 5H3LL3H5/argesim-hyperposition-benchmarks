#include "translated_remap.hpp"
#include <iostream>
#include <iomanip>
#include <limits>
using namespace aufprall::translated_remap;
constexpr double rw=998.2,ra=1.204;
constexpr V velocity{.125,-.3125,.0625};
static double density(double a){return a*rw+(1-a)*ra;}
static double f(double t){ // independently integrated cube half-space (1,1,1)
    if(t<=0)return 0;
    if(t>=3)return 1;
    auto q=[](double x){return x>0?x*x*x:0.;};
    return (q(t)-3*q(t-1)+3*q(t-2))/6.;
}
static double exact(const std::array<int,3>& q,double phase,int n){
    double a=0;
    for(int k=-4;k<=5;++k){
       const auto z=phase+double(k*n)-q[0]-q[1]-q[2];
       a+=f(15.75+z)-f(4.5+z);
    }
    return a;
}
int main() try {
    const Grid g(24);
    std::vector<State> initial(g.count());
    long double w0=0,a0=0;
    for(std::size_t i=0;i<initial.size();++i){
        const auto a=exact(g.coord(i),0,g.n);
        initial[i]={a,{density(a)*velocity[0],density(a)*velocity[1],density(a)*velocity[2]}};
        w0+=a;a0+=1-a;
    }
    const auto req=[](bool pass,const char* why){if(!pass)throw std::runtime_error(why);};
    for(const auto d:{V{.75,-.625,.5},V{-.5,.875,-.75}}){
        auto old=initial;
        double phase=0,alpha_error=0,velocity_error=0;
        long double max_w=0,max_a=0;
        std::size_t pieces=0,fallback=0;
        for(unsigned j=0;j<16;++j){
            V step=d;if(j>=8)for(auto& x:step)x=-x;
            auto s=remap(g,old,step,rw,ra);old=std::move(s.cells);
            phase+=step[0]+step[1]+step[2];pieces+=s.diagonal_pieces;fallback+=s.normal_fallbacks;
            long double w=0,air=0;
            for(std::size_t i=0;i<old.size();++i){
                const auto x=old[i];
                req(x.a>=0&&x.a<=1,"arrival bounds");
                alpha_error=std::max(alpha_error,std::abs(x.a-exact(g.coord(i),phase,g.n)));
                for(unsigned q=0;q<3;++q)velocity_error=std::max(velocity_error,std::abs(x.p[q]/density(x.a)-velocity[q]));
                w+=x.a;air+=1-x.a;
            }
            max_w=std::max(max_w,std::abs(w-w0));max_a=std::max(max_a,std::abs(air-a0));
        }
        double reverse=0;
        for(std::size_t i=0;i<old.size();++i)reverse=std::max(reverse,std::abs(old[i].a-initial[i].a));
        std::cout<<std::scientific<<std::setprecision(9)<<"max_alpha="<<alpha_error<<" return="<<reverse
                 <<" max_velocity_tracer_error="<<velocity_error<<" water_LU="<<max_w<<" air_LU="<<max_a
                 <<" diagonal_pieces="<<pieces<<" normal_fallbacks="<<fallback<<'\n';
        req(alpha_error<5.e-13&&reverse<5.e-13,"oblique plane translation or reversal");
        req(velocity_error<5.e-12&&max_w<2.e-10&&max_a<2.e-10&&pieces>0,"separate phase and momentum audit");
    }
    // A marked donor at the periodic seam: exactly 8 recipients, including
    // a corner across all 3 seams. No other cell can receive liquid.
    std::vector<State> marker(g.count(),{0,{0,0,0}});
    marker[g.id(23,0,23)]={1,{.25*rw,0,0}};
    const auto marked=remap(g,marker,{.5,-.5,.5},rw,ra);
    for(std::size_t i=0;i<marked.cells.size();++i){
        const auto q=g.coord(i);
        const bool receives=(q[0]==0||q[0]==23)&&(q[1]==0||q[1]==23)&&(q[2]==0||q[2]==23);
        const double a=receives?.125:0.;
        req(marked.cells[i].a==a&&marked.cells[i].p[0]==.25*rw*a,"seam/corner material ownership");
    }
    bool ok=false;
    try{(void)remap(g,initial,{1.001,0,0},rw,ra);}catch(const std::invalid_argument&){ok=true;}
    req(ok,"out-of-stencil displacement accepted");
    ok=false;
    try{(void)remap(g,initial,{0,std::numeric_limits<double>::quiet_NaN(),0},rw,ra);}catch(const std::invalid_argument&){ok=true;}
    req(ok,"NaN displacement accepted");
    std::cout<<"PASS: simultaneous 3D periodic remap by disjoint donor pieces, no split or aggregate-CFL clipping. Spatially constant mapping only.\n";
    return 0;
}catch(std::exception const& e){std::cerr<<"remap FAIL "<<e.what()<<'\n';return 1;}
