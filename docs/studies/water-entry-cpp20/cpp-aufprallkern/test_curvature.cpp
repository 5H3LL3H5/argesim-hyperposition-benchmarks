#include "capillary_mac.hpp"
#include "plic_normals.hpp"
#include "droplet_fixture.hpp"
#include <iomanip>
#include <limits>
#include <numeric>
using namespace aufprall::plic;
#ifndef HEIGHT_DROPLET_QUAD
#define HEIGHT_DROPLET_QUAD 48
#endif
namespace {
// Water lies below or above a known quadratic height. Two-point Gauss
// exactly integrates each complete column of this quadratic fixture.
auto graph(bool flip){
    return [flip](int x,int y,int z){
        constexpr double s=.28867513459481288225;
        double a=0;
        for(double sy:{-s,s})for(double sz:{-s,s}){
            const auto ry=y+sy,rz=z+sz;
            const auto H=.3+.1*ry-.07*rz-.04*ry*ry-.03*rz*rz+.015*ry*rz;
            a+=.25*std::clamp(H-x+.5,0.,1.);
        }
        return flip?1-a:a;
    };
}
struct Result{double curvature_rms,jump_rel,vel,res;std::size_t mixed,covered,extensions;};
Result drop(int n){
    const Grid g{n,n,n,1./n};
    constexpr double R=.20,sigma=.0728,dt=.0002;
    const auto alpha=sphere_fill(g,R,HEIGHT_DROPLET_QUAD);
    Field curv(g.n(),std::numeric_limits<double>::quiet_NaN());
    double sq=0;
    std::size_t count=0,mixed=0,extensions=0;
    for(int z=0;z<n;++z)for(int y=0;y<n;++y)for(int x=0;x<n;++x){
        const auto id=g.id(x,y,z);
        if(alpha[id]<=0||alpha[id]>=1)continue;
        ++mixed;
        const auto N=estimate_normal([&](int i,int j,int k){return alpha[g.id((x+i+n)%n,(y+j+n)%n,(z+k+n)%n)];},6);
        if(N&&N->curvature_times_dx){
            curv[id]=*N->curvature_times_dx/g.dx;
            const double e=curv[id]*R/2-1;
            sq+=e*e;++count;
        }
    }
    Faces K{Field(g.n(),0),Field(g.n(),0),Field(g.n(),0)};
    // Single closed interface only. Use adjacent height curvature if available;
    // otherwise extend within 2 cell spacings. No exact-curvature fallback.
    for(std::size_t i=0;i<g.n();++i)for(int d=0;d<3;++d){
        const auto j=g.neighbor(i,d,1);
        if(alpha[i]==alpha[j])continue;
        const bool vi=std::isfinite(curv[i]),vj=std::isfinite(curv[j]);
        if(vi&&vj){K[d][i]=std::midpoint(curv[i],curv[j]);continue;}
        if(vi||vj){K[d][i]=vi?curv[i]:curv[j];continue;}
        double sum=0,weight=0;
        for(auto q:{i,j}) {
            const int x=static_cast<int>(q%n),y=static_cast<int>(q/n%n),z=static_cast<int>(q/(n*n));
            for(int dz=-2;dz<=2;++dz)for(int dy=-2;dy<=2;++dy)for(int dx=-2;dx<=2;++dx){
                const int d2=dx*dx+dy*dy+dz*dz;
                if(d2==0||d2>4)continue;
                auto v=curv[g.id((x+dx+n)%n,(y+dy+n)%n,(z+dz+n)%n)];
                if(std::isfinite(v)){sum+=v/d2;weight+=1./d2;}
            }
        }
        if(!(weight>0)){std::cerr<<"n "<<n<<" covered "<<count<<" mixed "<<mixed<<" failure i "<<i<<" "<<alpha[i]<<" "<<alpha[j]<<"\n";throw std::runtime_error("uncovered capillary face");}
        K[d][i]=sum/weight;++extensions;
    }
    auto rho=alpha;
    for(auto& d:rho)d=1.204+(998.2-1.204)*d;
    const Faces rest{Field(g.n(),0),Field(g.n(),0),Field(g.n(),0)};
    const auto u=aufprall::capillary::predictor(g,rho,alpha,rest,K,sigma,dt);
    const auto q=project(g,rho,u,dt);
    double pw=0,pa=0;std::size_t nw=0,na=0;
    for(std::size_t i=0;i<g.n();++i){
        if(alpha[i]>=1-1.e-14){pw+=q.p[i];++nw;}
        if(alpha[i]<=1.e-14){pa+=q.p[i];++na;}
    }
    if(!count||!nw||!na)throw std::runtime_error("unobserved reference");
    return {std::sqrt(sq/count),std::abs((pw/nw-pa/na)/(2*sigma/R)-1),
        std::max({maxabs(q.flux[0]),maxabs(q.flux[1]),maxabs(q.flux[2])}),
        maxabs(div(g,q.flux)),mixed,count,extensions};
}
}
int main() try {
    const double ex=-((1+.07*.07)*(-.08)-2*.1*(-.07)*.015+(1+.1*.1)*(-.06))/
                   std::pow(1+.1*.1+.07*.07,1.5);
    for(bool f:{false,true}){
        auto g=estimate_normal(graph(f));
        if(!g||g->axis!=0||!g->curvature_times_dx||std::abs(*g->curvature_times_dx-(f?-ex:ex))>1.e-13)
            throw std::runtime_error("independent quadratic curvature failed");
    }
    const auto plane=estimate_normal([](int x,int,int){return x<0?1.:x>0?0.:.25;});
    if(!plane||!plane->curvature_times_dx||*plane->curvature_times_dx!=0)
        throw std::runtime_error("planar curvature not zero");
    const auto unresolved=estimate_normal([](int x,int,int){return x<0?.85:x>0?.15:.5;});
    if(!unresolved||unresolved->curvature_times_dx)throw std::runtime_error("invented curvature for incomplete stencil");
    std::cout<<"Curvature analytic controls: 4 passed\n"<<std::scientific<<std::setprecision(7);
    double first=0,last=0;
    for(int n:{48,56,64}){
        const auto r=drop(n);
        if(!first)first=r.curvature_rms;
        last=r.curvature_rms;
        std::cout<<"N="<<n<<" rms_kappa_rel="<<r.curvature_rms<<" jump_error_rel="<<r.jump_rel
                 <<" max_spurious_face_speed="<<r.vel<<" div="<<r.res
                 <<" mixed="<<r.mixed<<" curvature_supported="<<r.covered<<" extended_faces="<<r.extensions<<std::endl;
        if(!std::isfinite(r.curvature_rms)||r.covered*10<r.mixed*9||!std::isfinite(r.vel)||
           r.jump_rel>.20||r.res>1.e-8)
            throw std::runtime_error("single-drop computed-curvature envelope");
    }
    if(!(last<first))throw std::runtime_error("curvature does not improve from first to finest grid");
    return 0;
}
catch(const std::exception& e){std::cerr<<"curvature control FAIL: "<<e.what()<<'\n'; return 1;}
