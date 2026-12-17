// Fixed 10-step sensitivity window, chosen after the 32^3/256 baseline.
// Quantifies an initial transient, never a full-horizon acceptance test.
#define AUDIT_NO_MAIN
#include "inspect.cpp"
#include "preflight.hpp"
constexpr double rw=998.2,R=.2,sigma=.0728;
struct Volumes {long double m{},gas{};};
static Volumes volumes(const Field& f) {
    Volumes s;
    for(const double x:f){s.m+=x; s.gas+=1.L-x;}
    return s;
}
int main() try {
    constexpr int n=32;
    const Grid g{n,n,n,1./n};
    const double dt=std::sqrt(rw*R*R*R/sigma)/256;
    std::cout<<std::setprecision(17)<<"n,quad,step,peak_m_s,gcl,water_rel,air_rel\n";
    for(int q:{24,48,96}) {
        auto a=sphere_fill(g,R,q);
        const auto initial=volumes(a);
        Faces u{Field(g.n()),Field(g.n()),Field(g.n())};
        for(int step=1;step<=10;++step) {
            check_core(g,a);
            const auto rho=density(a);
            const auto h=height_faces(g,a);
            auto p=project(g,rho,aufprall::capillary::predictor(g,rho,a,u,h.value,sigma,dt),dt);
            if(max_gcl(g,integrated(p.flux,dt,g.dx))>limit)
                throw std::domain_error("separate projection correction needed");
            auto t=sharp(g,a,integrated(p.flux,dt,g.dx));
            auto info=volumes(t.alpha);
            double peak=0.;
            for(const auto& f:p.flux)peak=std::max(peak,maxabs(f));
            std::cout<<n<<','<<q<<','<<step<<','<<peak<<','<<t.max_gcl<<','
                     <<std::abs(info.m/initial.m-1)<<','<<std::abs(info.gas/initial.gas-1)<<std::endl;
            u=std::move(p.flux); a=std::move(t.alpha);
        }
    }
    return 0;
} catch(const std::exception& e){ std::cerr<<e.what()<<'\n'; return 1; }
