// Reuse the exact M23 estimators. Deliberately do not run the M23 driver.
#define main archived_m23_main
#include "../test_m23.cpp"
#undef main
#include "sharp.hpp"
#include <fstream>
#include <iomanip>
#include <string>
using namespace audit;

static Faces integrated(Faces u,double dt,double dx) {
    for(auto& d:u) for(auto& x:d) x*=dt/dx;
    return u;
}
static void local(const Grid& g,const Field& a,const Faces& c,std::size_t i,int face,
                  int attempted,double dt,const std::string& stage) {
    const aufprall::deformation::Grid wrap(g.nx);
    const auto [x,y,z]=wrap.coord(i);
    std::cout<<stage<<" attempt="<<attempted<<" dt_s="<<dt<<" t_pre_s="<<(attempted-1)*dt
             <<" index="<<i<<" xyz="<<x<<','<<y<<','<<z<<" alpha="<<a[i];
    if(face>=0) {
        const auto j=g.neighbor(i,face,1);
        std::cout<<" positive_axis="<<face<<" neighbor="<<j<<" alpha_neighbor="<<a[j]
                 <<" abs_jump="<<std::abs(a[i]-a[j]);
    }
    const auto b=budget(g,c,i);
    std::cout<<" out="<<b.out<<" in="<<b.in<<" defect="<<b.defect()<<" limit="<<limit
             <<" flux_order=-x,+x,-y,+y,-z,+z_outward_cell_volumes=";
    for(int d=0;d<3;++d) std::cout<<-c[d][g.neighbor(i,d,-1)]<<','<<c[d][i]<<(d==2?'\n':',');
    std::ofstream out(stage+".csv");
    out.exceptions(std::ios::badbit|std::ios::failbit);
    out<<std::setprecision(17)<<"id,x,y,z,alpha,positive_x,positive_y,positive_z\n";
    for(std::size_t j=0;j<a.size();++j) {
        const auto [l,m,n]=wrap.coord(j);
        out<<j<<','<<l<<','<<m<<','<<n<<','<<a[j]<<','<<c[0][j]<<','<<c[1][j]<<','<<c[2][j]<<'\n';
    }
    out.close();
    for(int k=-1;k<=1;++k) for(int j=-1;j<=1;++j) {
        std::cout<<"stencil dz="<<k<<" dy="<<j<<" dx=-1,0,1";
        for(int l=-1;l<=1;++l) std::cout<<' '<<a[wrap.id(x+l,y+j,z+k)];
        std::cout<<'\n';
    }
}
// Reconstruct support independently, at the exact pre-predictor time level.
// The radius-6 union is sufficient to test existence; the M23 weights are irrelevant here.
static void inspect_support(const Grid& g,const Field& a,const Faces& previous,
                            int attempt,double dt,const std::string& tag) {
    const aufprall::deformation::Grid wrap(g.nx);
    std::vector<std::size_t> sources;
    std::size_t active=0,uncovered=0,largest_id=0;
    int largest_d=0;
    double largest=0.;
    for(std::size_t i=0;i<g.n();++i) if(a[i]>=1e-10 && a[i]<=1-1e-10) {
        const auto [x,y,z]=wrap.coord(i);
        const auto n=aufprall::plic::estimate_normal([&](int u,int v,int w){
            return a[wrap.id(x+u,y+v,z+w)];},6);
        if(n && n->curvature_times_dx) sources.push_back(i);
    }
    for(std::size_t i=0;i<a.size();++i) for(int d=0;d<3;++d) {
        const double jump=std::abs(a[i]-a[g.neighbor(i,d,1)]);
        if(jump<=1e-14) continue;
        ++active;
        const auto p=wrap.coord(i);
        int nearest=3*g.nx*g.nx;
        for(auto j:sources) {
            const auto q=wrap.coord(j);
            int ds=0;
            for(int k=0;k<3;++k) {
                int s=std::abs(q[k]-p[k]);
                s=std::min(s,g.nx-s);
                ds+=s*s;
            }
            nearest=std::min(nearest,ds);
        }
        if(nearest>36) {
            if(!uncovered) {
                local(g,a,previous,i,d,attempt,dt,tag);
                std::cout<<"nearest_height_distance_cells="<<std::sqrt(nearest)<<" flux_time_level=last_accepted\n";
            }
            ++uncovered;
            if(jump>largest) {largest=jump; largest_id=i; largest_d=d;}
        }
    }
    std::cout<<"height_sources="<<sources.size()<<" active="<<active<<" uncovered="<<uncovered
             <<" largest_uncovered="<<largest<<" at="<<largest_id<<" axis="<<largest_d<<'\n';
    if(!uncovered) throw std::runtime_error("support diagnosis disagrees with M23");
}
static double max_gcl(const Grid& g,const Faces& c) {
    double val=0;
    for(std::size_t i=0;i<g.n();++i) val=std::max(val,budget(g,c,i).defect());
    return val;
}
static Field density(Field a) {for(auto& x:a)x=1.204+(998.2-1.204)*x;return a;}
static double mixedness(const Field& a) {
    long double m=0;
    for(auto x:a)m+=x*(1.L-x);
    return static_cast<double>(m);
}
[[maybe_unused]] static void diagnose() {
    const Grid g{24,24,24,1./24};
    const aufprall::deformation::Grid dg(24);
    const auto initial=sphere_fill(g,.20,24);
    Field a=initial;
    const double tau=std::sqrt(998.2*.20*.20*.20/.0728),dt=tau/256;
    Faces u{Field(g.n()),Field(g.n()),Field(g.n())};
    std::vector<aufprall::deformation::State> s(g.n());
    for(std::size_t i=0;i<g.n();++i)s[i].a=a[i];
    const auto r=density(a);
    const auto k0=height_faces(g,a);
    const auto p0=project(g,r,aufprall::capillary::predictor(g,r,a,u,k0.value,.0728,2*dt),2*dt);
    const auto c0=integrated(p0.flux,2*dt,g.dx);
    std::size_t first=g.n(),bad=0; double max_out=0.;
    for(std::size_t i=0;i<g.n();++i) {
        const auto b=budget(g,c0,i);
        max_out=std::max(max_out,b.out);
        if(b.defect()>limit) {if(!bad)first=i; ++bad;}
    }
    if(!bad || max_out>1.) throw std::runtime_error("wrong GCL failure class");
    local(g,a,c0,first,-1,1,2*dt,"gcl128");
    const auto corrected=project(g,r,p0.flux,2*dt);
    const auto reduced=integrated(corrected.flux,2*dt,g.dx);
    std::cout<<"failed_cells="<<bad<<" max_GCL="<<max_gcl(g,c0)<<" max_out="<<max_out
             <<" GCL_reprojected="<<max_gcl(g,reduced)<<" additional_PCG="<<corrected.iterations<<'\n';
    if(max_gcl(g,reduced)>limit) throw std::runtime_error("pressure control failed");
    // Only the missing snapshot is reconstructed, in lockstep with an independent
    // advected field under identical, frozen-per-stage carriers. No new pilot sweep.
    Field geom=initial;
    for(int step=1;step<=28;++step) {
        const auto rho=density(a);
        Curv k;
        try { k=height_faces(g,a); }
        catch(const std::runtime_error& e) {
            if(step!=28 || std::string(e.what())!="uncovered real interfacial face") throw;
            std::cout<<"reject_before_predictor="<<e.what()<<'\n';
            inspect_support(g,a,integrated(u,dt,g.dx),step,dt,"height256");
            std::cout<<"mixedness initial="<<mixedness(initial)<<" upwind="<<mixedness(a)
                     <<" PLIC_same_carriers="<<mixedness(geom)<<'\n';
            const auto other=height_faces(g,geom);
            std::cout<<"PLIC_same_carriers_height_support="<<other.supported<<" max_omitted="<<other.max_omitted_jump<<'\n';
            return;
        }
        if(step==28) throw std::runtime_error("unexpected acceptance at historical failure");
        auto p=project(g,rho,aufprall::capillary::predictor(g,rho,a,u,k.value,.0728,dt),dt);
        auto c=integrated(p.flux,dt,g.dx);
        geom=sharp(g,geom,c).alpha;
        s=aufprall::deformation::update(dg,s,c,998.2,1.204);
        for(std::size_t i=0;i<g.n();++i)a[i]=s[i].a;
        if(step==1 || step==16 || step==27)
            std::cout<<"accepted="<<step<<" GCL="<<max_gcl(g,c)<<" height_sources_before="<<k.supported
                     <<" mixedness_after="<<mixedness(a)<<" PLIC="<<mixedness(geom)<<'\n';
        u=std::move(p.flux);
    }
}
#ifndef AUDIT_NO_MAIN
int main() try { std::cout<<std::setprecision(17); diagnose(); return 0; }
catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
#endif
