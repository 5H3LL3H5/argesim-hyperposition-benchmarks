#include "../capillary_mac.hpp"
#include "../droplet_fixture.hpp"
#include "../plic_normals.hpp"
#include "../deformation-check/bounded_upwind.hpp"
#include <iostream>

struct Curv {Faces value;std::size_t supported{},extended{};double sum{},max_omitted_jump{};};
static Curv height_faces(const Grid& g,const Field& alpha){
    using aufprall::plic::estimate_normal;
    Field k(g.n(),NAN);
    auto wrap=[](int x,int n){return (x%n+n)%n;};
    const auto at=[&](int x,int y,int z){return g.id(wrap(x,g.nx),wrap(y,g.ny),wrap(z,g.nz));};
    Curv out{{Field(g.n()),Field(g.n()),Field(g.n())}};
    for(int z=0;z<g.nz;++z)for(int y=0;y<g.ny;++y)for(int x=0;x<g.nx;++x) {
        const auto i=at(x,y,z);
        if(alpha[i]<1e-10||alpha[i]>1.-1e-10)continue; // do not estimate height in roundoff-sized slivers
        const auto n=estimate_normal([&](int a,int b,int c){return alpha[at(x+a,y+b,z+c)];},6);
        if(n&&n->curvature_times_dx){k[i]=*n->curvature_times_dx/g.dx;++out.supported;}
    }
    for(std::size_t i=0;i<g.n();++i)for(int d=0;d<3;++d){
        const auto j=g.neighbor(i,d,1);
        if(alpha[i]==alpha[j])continue;
        if(std::isfinite(k[i])||std::isfinite(k[j])){
            out.value[d][i]=std::isfinite(k[i])?(std::isfinite(k[j])?std::midpoint(k[i],k[j]):k[i]):k[j];
        }else{
            // The benchmark contains only one isolated closed interface.
            // Extend only from actually resolved height samples, never exact 2/R.
            double num=0.,den=0.;
            for(int r:{2,4,6}){
                const int x=static_cast<int>(i%g.nx),y=static_cast<int>(i/g.nx%g.ny),z=static_cast<int>(i/(g.nx*g.ny));
                for(int dz=-r;dz<=r;++dz)for(int dy=-r;dy<=r;++dy)for(int dx=-r;dx<=r;++dx){
                    const int ds=dx*dx+dy*dy+dz*dz;
                    if(ds==0||ds>r*r)continue;
                    const auto h=k[at(x+dx,y+dy,z+dz)];
                    if(std::isfinite(h)){num+=h/ds;den+=1./ds;}
                }
                if(den>0.)break;
            }
            if(!(den>0.)){
                const auto jump=std::abs(alpha[i]-alpha[j]);
                if(jump>1e-14){
#ifdef WATER_DIAGNOSE_UNCOVERED
                    const int x=static_cast<int>(i%g.nx),y=static_cast<int>(i/g.nx%g.ny),z=static_cast<int>(i/(g.nx*g.ny));
                    std::cerr.precision(17);
                    std::cerr<<"uncovered xyz="<<x<<","<<y<<","<<z<<" axis="<<d
                             <<" alpha_left="<<alpha[i]<<" alpha_right="<<alpha[j]
                             <<" volume_fraction_jump="<<jump<<" supports="<<out.supported<<'\n';
                    for(int axis=0;axis<3;++axis){
                        std::cerr<<"axis "<<axis<<":";
                        for(int k=-6;k<=6;++k)std::cerr<<" "<<alpha[at(x+(axis==0?k:0),y+(axis==1?k:0),z+(axis==2?k:0))];
                        std::cerr<<'\n';
                    }
#endif
                    throw std::runtime_error("uncovered real interfacial face");
                }
                // Record unresolved arithmetic tails; do not modify transported alpha.
                out.max_omitted_jump=std::max(out.max_omitted_jump,jump);
                continue;
            }
            out.value[d][i]=num/den;
            ++out.extended;
        }
        out.sum+=out.value[d][i]*static_cast<double>(i+1)*(d+1);
    }
    return out;
}
static void run(int cells,double dt){
    constexpr double sigma=.0728,R=.20,rw=998.2,ra=1.204;
    using aufprall::deformation::State;
    const Grid g{cells,cells,cells,1./cells};
    const aufprall::deformation::Grid dg(cells);
    auto alpha=sphere_fill(g,R,24);
    std::vector<State> phase(g.n());
    for(std::size_t i=0;i<g.n();++i)phase[i].a=alpha[i];
    Faces u{Field(g.n(),.02),Field(g.n()),Field(g.n())};
    const auto initial=alpha;
    const long double m0=std::accumulate(alpha.begin(),alpha.end(),0.L);
    double max_m=0.,max_div=0.,max_diff=0.,last_k=0.,last_p=0.,dk=0.,dp=0.,omitted=0.;
    std::size_t least=g.n();
    for(int step=0;step<5;++step){
        Field rho=alpha;
        for(auto& d:rho)d=ra+(rw-ra)*d;
        const auto k=height_faces(g,alpha);least=std::min(least,k.supported);omitted=std::max(omitted,k.max_omitted_jump);
        auto p=project(g,rho,aufprall::capillary::predictor(g,rho,alpha,u,k.value,sigma,dt),dt);
        max_div=std::max(max_div,maxabs(div(g,p.flux)));
        const auto pn=maxabs(p.p);
        if(step){dk=std::max(dk,std::abs(last_k-k.sum));dp=std::max(dp,std::abs(last_p-pn));}
        last_k=k.sum;last_p=pn;
        auto swept=p.flux;
        for(auto& a:swept)for(auto& x:a)x*=dt/g.dx;
        phase=aufprall::deformation::update(dg,phase,swept,rw,ra);
        for(std::size_t i=0;i<g.n();++i){
            alpha[i]=phase[i].a;
            max_diff=std::max(max_diff,std::abs(alpha[i]-initial[i]));
        }
        max_m=std::max(max_m,static_cast<double>(
            std::abs(std::accumulate(alpha.begin(),alpha.end(),0.L)-m0)/m0));
        u=std::move(p.flux);
    }
    if(max_m>1e-13||max_div>1e-8||max_diff<1e-5||dk<1e-7||dp<1e-8||least==0)
        throw std::runtime_error("coupling, budget or material phase update missing");
    std::cout<<"N="<<cells<<" dt="<<dt<<" max_mass_relative="<<max_m<<" max_div="<<max_div
             <<" phase_change="<<max_diff<<" pressure_change="<<dp
             <<" curvature_checksum_change="<<dk<<" min_height_support="<<least<<" omitted_roundoff_jump_max="<<omitted<<'\n';
}
int main()try{
    run(24,.00025);
    run(32,.000125);
    std::cout<<"M23 PASS: projected face velocity changes phase; updated height curvature and pressure used on all five steps\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
