#include "physical_geometry.hpp"
#include <iostream>

using namespace aufprall::plic;
static std::vector<double> fractions(int n,double lo,double hi,bool liquid_film){
    std::vector<double> f(n);
    for(int i=0;i<n;++i){
        const auto q=n*std::max(0.,std::min(double(i+1)/n,hi)-std::max(double(i)/n,lo));
        f[i]=liquid_film?q:1.-q;
    }
    return f;
}
int main()try{
    constexpr double lo=13./32,hi=15./32;
    unsigned cases=0;
    for(bool water:{true,false})for(int n:{8,16,32,64,128}){
        const auto f=fractions(n,lo,hi,water);
        int pure=0,mixed=0;
        double physical=0.;
        for(auto x:f){
            const auto v=water?x:1.-x;
            pure+=v==1.;mixed+=v>0.&&v<1.;physical+=v/n;
        }
        if(physical!=hi-lo||pure!=(n>=32?n/16:0)||mixed!=(n==8?1:n==16?2:0))
            throw std::runtime_error("analytic sampling/alias count mismatch");
        if(n<32&&n==8){
            // Two different pairs of interfaces inside the same coarse cell
            // have exactly the same observations and width.
            const auto shifted=fractions(n,lo-1./64,hi-1./64,water);
            if(f!=shifted)throw std::runtime_error("independent subcell alias not reproduced");
            const auto center=static_cast<int>(lo*n);
            const auto v=estimate_normal([&](int i,int,int){
                return i+center>=0&&i+center<n?f[i+center]:(water?0.:1.);});
            if(v&&v->curvature_times_dx)throw std::runtime_error("invented thin-layer curvature");
        }
        std::cout<<(water?"water-film":"air-gap")<<" N="<<n<<" pure_support_cells="
                 <<pure<<" mixed_support_cells="<<mixed<<" volume_per_area_m="<<physical
                 <<(pure==0?" UNRESOLVED_TWO_INTERFACES":" sampled_separation")<<'\n';
        ++cases;
    }
    std::cout<<"M28 PASS: "<<cases<<" thin-layer sampling controls; subcell alias explicitly unresolved\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
