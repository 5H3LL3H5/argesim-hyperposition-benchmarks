#include "../cpp-aufprallkern/pressure_mac.hpp"
#include <chrono>
#include <iomanip>
#include <sys/resource.h>
int main()try{
 for(int n:{24,32,48,64}){
    Grid g{n,n,n,1./n};
    Field rho(g.n()),pressure(g.n());
    Faces exact{Field(g.n(),.02),Field(g.n()),Field(g.n())};
    for(std::size_t x=0;x<g.n();++x){
      const auto i=x%n,j=x/n%n,k=x/(n*n);
      rho[x]=i<static_cast<std::size_t>(n/2)?998.2:1.204;
      pressure[x]=std::sin(2*std::numbers::pi_v<double>*i/n)+.5*std::cos(2*std::numbers::pi_v<double>*j/n)+.25*std::sin(2*std::numbers::pi_v<double>*k/n);
    }
    const auto c=grad_flux(g,mobility(g,rho),pressure);
    Faces raw=exact;
    constexpr double dt=.001;
    for(unsigned a=0;a<3;++a)for(std::size_t i=0;i<g.n();++i)raw[a][i]+=dt*c[a][i];
    const auto begin=std::chrono::steady_clock::now();
    const auto v=project(g,rho,raw,dt);
    const auto duration=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
    rusage stats{};if(getrusage(RUSAGE_SELF,&stats))throw std::runtime_error("RSS unavailable");
    const auto d=maxabs(div(g,v.flux));
    if(!std::isfinite(d)||d>1e-8)throw std::runtime_error("pilot incompressibility regression");
    std::cout<<std::setprecision(7)<<"N="<<n<<" cells="<<g.n()<<" iterations="<<v.iterations
             <<" wall_s="<<duration<<" cumulative_max_rss_KiB="<<stats.ru_maxrss<<" max_div="<<d<<'\n';
 }
 return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
