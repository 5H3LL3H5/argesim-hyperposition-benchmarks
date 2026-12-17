// Initial-data sensitivity only. No transport and no second time step.
#define AUDIT_NO_MAIN
#include "inspect.cpp"
int main() try {
    constexpr double sigma=.0728,R=.20,rw=998.2;
    const double dt=std::sqrt(rw*R*R*R/sigma)/256;
    std::cout<<std::setprecision(13)
        <<"n,subcells_per_axis,height_sources,extended,abs_volume_relative,"
        <<"jump_weighted_curvature_rmse_per_m,pre_speed_m_s,post_speed_m_s,GCL_first,GCL_final,extra_iterations\n";
    for(int n:{24,32,40}) for(int q:{12,24,48,96}) {
        const Grid g{n,n,n,1./n};
        const auto a=sphere_fill(g,R,q);
        const auto h=height_faces(g,a);
        const auto rho=density(a);
        const Faces zero{Field(g.n()),Field(g.n()),Field(g.n())};
        const auto pred=aufprall::capillary::predictor(g,rho,a,zero,h.value,sigma,dt);
        auto p=project(g,rho,pred,dt);
        const double first=max_gcl(g,integrated(p.flux,dt,g.dx));
        int extra=0;
        if(first>limit) {
            auto correction=project(g,rho,p.flux,dt);
            extra=correction.iterations;
            p.flux=std::move(correction.flux);
        }
        const double final=max_gcl(g,integrated(p.flux,dt,g.dx));
        long double weights=0,error=0;
        double pre=0,post=0;
        for(int d=0;d<3;++d) {
            pre=std::max(pre,maxabs(pred[d]));
            post=std::max(post,maxabs(p.flux[d]));
            for(std::size_t i=0;i<g.n();++i) {
                const auto w=std::abs(a[i]-a[g.neighbor(i,d,1)]);
                const auto e=h.value[d][i]-2./R; // score only, never fed to the predictor
                weights+=w;
                error+=w*e*e;
            }
        }
        if(!(weights>0 && std::isfinite(error) && final<=limit && post>0))
            throw std::runtime_error("invalid initial field, GCL or zero residual flow");
        const auto vol=std::accumulate(a.begin(),a.end(),0.L)*g.dx*g.dx*g.dx;
        const auto exact=4.L*std::numbers::pi_v<long double>*R*R*R/3;
        std::cout<<n<<','<<q<<','<<h.supported<<','<<h.extended<<','<<std::abs(vol/exact-1)<<','
                 <<std::sqrt(error/weights)<<','<<pre<<','<<post<<','<<first<<','<<final<<','<<extra<<std::endl;
    }
    return 0;
} catch(const std::exception& e){ std::cerr<<e.what()<<'\n'; return 1; }
