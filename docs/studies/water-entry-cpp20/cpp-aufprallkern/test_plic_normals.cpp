#include "plic_normals.hpp"
#include <iostream>
#include <iomanip>
#include <limits>
#include <random>
using namespace aufprall::plic;

// Independent positive-part convolution oracle for a plane in a unit cube.
// Chosen normals are non-degenerate and bounded away from zero in random tests.
static double analytic(V n,double t) {
    for(auto& k:n) if(k<0){t-=k;k=-k;}
    if(t<=0) return 0;
    if(t>=n[0]+n[1]+n[2]) return 1;
    const auto cube=[](double x){return x>0?x*x*x:0.;};
    const auto [a,b,c]=n;
    return std::clamp((cube(t)-cube(t-a)-cube(t-b)-cube(t-c)+cube(t-a-b)+
        cube(t-a-c)+cube(t-b-c)-cube(t-a-b-c))/(6*a*b*c),0.,1.);
}

int main(){
    std::size_t count=0;
    const auto req=[&](bool v,const char* s){if(!v) throw std::runtime_error(s);++count;};
    std::mt19937_64 rng(23109);
    std::uniform_real_distribution<double> lateral(.08,.38), alpha_span(.30,.70);
    double max_n=0,max_f=0;
    for(std::size_t ax=0;ax<3;++ax) for(double sign:{-1.,1.}) for(unsigned i=0;i<120;++i){
        V expected{};
        expected[ax]=sign;
        expected[(ax+1)%3]=lateral(rng)*(i%2?1.:-1.);
        expected[(ax+2)%3]=lateral(rng)*(i%5?1.:-1.);
        double c=0;
        for(double x:expected)c+=std::min(x,0.);
        c+=alpha_span(rng);
        const auto sample=[&](int x,int y,int z){return analytic(expected,c-x*expected[0]-y*expected[1]-z*expected[2]);};
        const auto got=estimate_normal(sample);
        req(got && got->method==NormalMethod::height && got->axis==ax,"height-orientation admission");
        const double norm=std::hypot(expected[0],expected[1],expected[2]);
        for(std::size_t j=0;j<3;++j) {
            double e=std::abs(expected[j]/norm-got->local[j]);
            req(e<2e-13,"oblique normal");max_n=std::max(max_n,e);
        }
        const auto f=sample(0,0,0);
        const auto p=reconstruct(got->local,f);
        for(std::size_t j=0;j<3;++j) for(double s:{.125,-.125}){
            const auto frac=axis_flux(p,j,s);
            const auto lo=s>0?1-s:0.;
            auto n=expected; n[j]*=std::abs(s);
            const auto ref=s*analytic(n,c-expected[j]*lo);
            const double e=std::abs(ref-frac);
            req(e<2e-13,"signed flux from unknown normal versus independent oracle");max_f=std::max(max_f,e);
        }
    }
    const auto axis=estimate_normal([](int, int y, int){return y<0?1.:y>0?0.:.25;});
    req(axis && axis->method==NormalMethod::height && axis->local==V{0,1,0},"axis aligned");
    const auto fallback=estimate_normal([](int x,int,int){return x<0?.85:x>0?.15:.5;});
    req(fallback && fallback->method==NormalMethod::centered && fallback->local==V{1,0,0},"truncated height fallback");
    const auto topology=estimate_normal([](int x,int,int){if(x==-2) return .1;if(x==-1)return .8;return x<0?1.:x>0?0.:.5;});
    req(topology && topology->method==NormalMethod::centered,"nonmonotone height fallback");
    req(!estimate_normal([](int,int,int){return .5;}),"undefined mixed-cell gradient");
    req(!estimate_normal([](int,int,int){return 1.;}),"pure water");
    bool rejected=false;
    try{(void)estimate_normal([](int x,int,int){return x==1?std::numeric_limits<double>::quiet_NaN():.5;});}
    catch(const std::invalid_argument&){rejected=true;}
    req(rejected,"bad neighbor");
    std::cout<<std::scientific<<std::setprecision(6)<<"PLIC normals "<<count
      <<" checks passed; max normal component error "<<max_n
      <<", max signed swept volume error "<<max_f<<'\n';
    return 0;
}
