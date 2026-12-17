#include "../cpp-aufprallkern/wall-balance/balanced.hpp"
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <utility>
#include <bit>
#include <cstdint>

using namespace sealed;
int main(int argc,char** argv) try {
    if(argc!=3)throw std::invalid_argument("provide SHA-verified binary alpha and face list");
    static_assert(std::endian::native==std::endian::little && sizeof(double)==8);
    const Grid g({64,64,64},1./64);
    V a(g.size()),rho(g.size());
    std::ifstream bin(argv[1],std::ios::binary);
    bin.read(reinterpret_cast<char*>(a.data()),std::streamsize(a.size()*sizeof(double)));
    if(!bin||bin.peek()!=std::char_traits<char>::eof())throw std::invalid_argument("alpha shape");
    for(std::size_t i=0;i<a.size();++i){
        if(!(a[i]>=0&&a[i]<=1))throw std::invalid_argument("invalid alpha");
        rho[i]=1.204+(998.2-1.204)*a[i];
    }
    const auto b=beta(g,rho);
    std::map<std::pair<std::size_t,std::size_t>,std::size_t> index;
    for(std::size_t e=0;e<g.edges.size();++e){
        auto [l,r]=g.edges[e];
        index.emplace(std::pair{l,r},e);
    }
    std::ifstream in(argv[2]);
    V base(g.edges.size(),8.),perturbed=base,weak=base;
    std::size_t l,r;
    int strong,ns=0,nw=0;
    double k, max_da=0.;
    std::vector<bool> used(g.edges.size());
    while(in>>l>>r>>strong>>k){
        auto e=index.at({l,r});
        if(used[e]||!std::isfinite(k)||strong<0||strong>1||
           strong!=(std::abs(a[r]-a[l])>1e-8))throw std::invalid_argument("invalid face receipt");
        used[e]=true;
        if(strong){perturbed[e]=k;++ns;}
        else{weak[e]=16.; max_da=std::max(max_da,std::abs(a[r]-a[l])); ++nw;}
    }
    if(!in.eof()||ns!=53||nw!=58)throw std::invalid_argument("invalid inventory");
    index.clear();
    constexpr double dt=.002,sigma=.0728;
    auto u=capillary(g,rho,a,base,sigma,dt);
    const auto p0=project(g,rho,u,dt);
    long double su=0.,sa=0.;std::size_t n_u=0,n_a=0;
    for(std::size_t i=0;i<a.size();++i){
        if(a[i]==1){su+=p0.pressure[i];++n_u;}
        if(a[i]==0){sa+=p0.pressure[i];++n_a;}
    }
    if(n_u==0||n_a==0)throw std::runtime_error("missing bulk phase");
    if(std::abs(double(su/n_u-sa/n_a)-8*sigma)>1e-10||peak(p0.flux)>1e-12)
        throw std::runtime_error("analytic constant-curvature null test failed");
    auto result=[&](const V& ks){
        auto diff=capillary(g,rho,a,ks,sigma,dt);
        double norm=0., max_local=0.;
        for(std::size_t e=0;e<diff.size();++e){
            diff[e]-=u[e];norm+=diff[e]*diff[e]/b[e];
            max_local=std::max(max_local,std::abs(diff[e]));
        }
        const auto sol=project(g,rho,diff,dt);
        double post=0.;
        for(std::size_t e=0;e<sol.flux.size();++e)post+=sol.flux[e]*sol.flux[e]/b[e];
        if(!(post<=norm*(1.+1e-10)))throw std::runtime_error("failed energy contraction");
        std::cout<<max_local<<','<<peak(sol.flux)<<','<<std::sqrt(norm)<<','<<std::sqrt(post)<<','
                 <<sol.divmax<<','<<sol.it<<'\n';
    };
    std::cout<<std::setprecision(16)<<"base_peak,base_div,base_jump,weak_max_alpha_jump\n"
             <<peak(p0.flux)<<','<<p0.divmax<<','<<double(su/n_u-sa/n_a)<<','<<max_da<<'\n'
             <<"force_peak,projected_peak,weighted_input_l2,weighted_output_l2,max_div,pcg\n";
    result(perturbed);
    result(weak);
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
