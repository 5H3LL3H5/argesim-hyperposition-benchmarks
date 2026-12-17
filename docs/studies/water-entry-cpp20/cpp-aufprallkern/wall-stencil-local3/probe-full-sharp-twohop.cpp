#include "adaptive.hpp"
#include "../wall-balance/balanced.hpp"
#include "../wall-transport/sealed-plic.hpp"
#include <iostream>
#include <iomanip>
#include <numbers>

using namespace sealed;
using namespace adaptive_hf;
int main(int argc,char** argv){
    const int q=argc==1?16:std::stoi(argv[1]);
    if(q!=16&&q!=32&&q!=48)throw std::invalid_argument("unsupported quadrature");
    std::cout<<std::setprecision(12);
    std::cout<<"theta,n,mixed,missing,wall_mixed,wall_missing,k_rmse,k_max_error,x_worst,y_worst,z_worst,axis,tilt,active_faces,one_support,both_missing,lifted,remaining,lifted_max_error\n";
    for(double deg:{120.})for(int n:{32,48,64}){
        if(q!=16&&n!=64)continue;
        const Grid g({n,n,n},1./n);
        const double C=std::cos(deg*std::numbers::pi_v<double>/180.);
        constexpr double R=.25,X=.503,Y=.491;
        const double Z=-R*C;
        V a(g.size());
        for(int j=0;j<n;++j)for(int i=0;i<n;++i){
            for(int k=0;k<n;++k){
                double v=0.;
                for(int l=0;l<q;++l)for(int m=0;m<q;++m){
                    double x=(i+(l+.5)/q)*g.h-X,y=(j+(m+.5)/q)*g.h-Y;
                    double Rz=R*R-x*x-y*y;
                    if(Rz<=0.)continue;
                    double zr=std::sqrt(Rz),lo=Z-zr,hi=Z+zr;
                    double w=k*g.h,t=(k+1)*g.h;
                    if(lo<=w&&hi>=t)v+=1.;
                    else if(lo<t&&hi>w)v+=(std::min(t,hi)-std::max(w,lo))/g.h;
                }
                a[g.id(i,j,k)]=v/(q*q);
            }
        }
        V previous(g.edges.size(),0.);
        for(int step=1;step<=12;++step){
        std::vector<bool> supported(a.size());
        V kapp(a.size(),NAN);
        int count=0,miss=0,wall=0,wmiss=0;double err=0,maxe=0.,tilt=0.; Cell worst{}; int axis=-1;
        for(int k=0;k<n;++k)for(int j=0;j<n;++j)for(int i=0;i<n;++i){
            double v=a[g.id(i,j,k)];
            if(!(v>=0&&v<=1))throw std::runtime_error("invalid integrated volume");
            if(v==0||v==1)continue;
            ++count;if(k==0)++wall;
            auto s=select(g,a,{i,j,k},C);
            if(!s){++miss;if(k==0)++wmiss;continue;}
            supported[g.id(i,j,k)]=true; kapp[g.id(i,j,k)]=s->k;
            double e=s->k-2/R;err+=e*e;if(std::abs(e)>maxe){maxe=std::abs(e);worst={i,j,k};axis=s->axis;tilt=s->tilt;}
        }
        if(wall==0||count-miss==0||!std::isfinite(err))throw std::runtime_error("degenerate probe");
        using Vec=std::array<double,3>;
        auto xyz=[&](std::size_t n0){return Cell{int(n0%n),int(n0/n%n),int(n0/(n*n))};};
        auto id=[&](Cell v){return g.id(v[0],v[1],v[2]);};
        auto interior=[&](Cell p){for(auto x:p)if(x<1||x>=n-1)return false;return true;};
        auto normal=[&](std::size_t ix){
            Vec v{};const auto p=xyz(ix);
            if(!interior(p))return v;
            for(int d=0;d<3;++d){auto x=p,y=p;--x[d];++y[d];v[d]=a[id(x)]-a[id(y)];}
            double l=std::hypot(v[0],v[1],v[2]);
            if(l>0.)for(double& x:v)x/=l;
            return v;
        };
        auto lift=[&](std::size_t ix)->std::optional<double>{
            if(!(a[ix]>0.&&a[ix]<1.)||!interior(xyz(ix)))return {};
            const auto v=normal(ix);
            double sum=0.,min=INFINITY,max=-INFINITY;int ct=0;
            const auto p=xyz(ix);
            for(int d=0;d<3;++d)for(int sign:{-1,1}){
                auto q=p;q[d]+=sign;
                auto j=id(q);
                if(!supported[j])continue;
                const auto w=normal(j);
                if(v[0]*w[0]+v[1]*w[1]+v[2]*w[2]<.90)return {};
                double K=kapp[j];
                min=std::min(min,K);max=std::max(max,K);sum+=K;++ct;
            }
            if(ct<2){
                // Local mixed-cell connectivity, two hops; never cross a pure
                // phase cell and never reuse a previously inferred curvature.
                std::vector<std::size_t> sources;
                auto similar=[](const Vec& a,const Vec& b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]>=.94;};
                for(int d=0;d<3;++d)for(int sign:{-1,1}){
                    auto q=p;q[d]+=sign;
                    if(!interior(q))continue;
                    auto j=id(q);
                    if(!(a[j]>0.&&a[j]<1.)||!similar(v,normal(j)))continue;
                    for(int e=0;e<3;++e)for(int t:{-1,1}){
                        auto w=q;w[e]+=t;if(!interior(w))continue;
                        auto k=id(w);
                        if(k==ix||!supported[k]||!similar(v,normal(k)))continue;
                        if(std::find(sources.begin(),sources.end(),k)==sources.end())
                            sources.push_back(k);
                    }
                }
                if(sources.size()<3)return {};
                min=INFINITY;max=-INFINITY;sum=0.;ct=0;
                for(auto j:sources){double K=kapp[j];min=std::min(min,K);max=std::max(max,K);sum+=K;++ct;}
            }
            if(ct<2||(max-min)*g.h>.02)return {};
            return sum/ct;
        };
        int active=0,one=0,none=0,lifted=0;double le=0.;
        V K(g.edges.size(),NAN);
        for(std::size_t e=0;e<g.edges.size();++e){
            auto [i,j]=g.edges[e]; if(a[i]==a[j])continue;
            if(supported[i]&&supported[j])K[e]=.5*(kapp[i]+kapp[j]);
            else if(supported[i])K[e]=kapp[i];
            else if(supported[j])K[e]=kapp[j];
            ++active;
            if(supported[i]!=supported[j])++one;
            if(!supported[i]&&!supported[j]){
                ++none;
                auto a0=lift(i), a1=lift(j);
                if(a0&&a1&&std::abs(*a0-*a1)*g.h>.02)continue;
                if(a0||a1){++lifted;const double k=a0&&a1?.5*(*a0+*a1):(a0?*a0:*a1);le=std::max(le,std::abs(k-2/R)); K[e]=k;}
            }
        }
        if(n==64&&q==48){
            if(lifted!=none){
                double mn=1.,mx=0.,total=0.;int count=0,large=0;
                for(std::size_t e=0;e<K.size();++e){
                    auto [i,j]=g.edges[e];
                    if(a[i]!=a[j]&&!std::isfinite(K[e])){
                        double d=std::abs(a[i]-a[j]);
                        mn=std::min(mn,d);mx=std::max(mx,d);total+=d;++count;
                        if(d>1e-8)++large;
                        const auto x=xyz(i),y=xyz(j);
                        std::cout<<"hole,"<<x[0]<<','<<x[1]<<','<<x[2]<<','<<y[0]<<','<<y[1]<<','<<y[2]<<','<<a[i]<<','<<a[j]<<','<<d<<'\n';
                    }
                }
                std::cerr<<"theta="<<deg<<" step="<<step<<" missing="<<count<<" min_delta="<<mn<<" max_delta="<<mx<<" total_delta="<<total<<" over_1e-8="<<large<<std::endl;
                break;
            }
            V rho(g.size());
            for(std::size_t i=0;i<rho.size();++i)rho[i]=1.204+a[i]*(998.2-1.204);
            constexpr double dt=.002,sigma=.0728;
            auto f=capillary(g,rho,a,K,sigma,dt);
            for(std::size_t e=0;e<f.size();++e)f[e]+=previous[e];
            auto p=project(g,rho,f,dt);
            previous=p.flux;
            double H=0.,L=0.;int ng=0,nw=0;
            for(std::size_t i=0;i<a.size();++i){
                if(a[i]==1.){H+=p.pressure[i];++nw;}
                if(a[i]==0.){L+=p.pressure[i];++ng;}
            }
            std::cerr<<std::setprecision(12)<<"theta="<<deg<<" step="<<step<<" pcg="<<p.it<<" jump="<<H/nw-L/ng
                     <<" expected="<<2*sigma/R<<" rest_speed="<<peak(p.flux)<<" div="<<p.divmax<<std::endl;
            for(auto& x:p.flux)x*=dt/g.h;
            try{
                auto exact=reconcile_graph(g,p.flux); std::cerr<<"face_correction="<<double(exact.max_change)<<std::endl; auto s=sharp(g,a,exact.flux,C); std::cerr<<"limited="<<s.limited<<" fallback="<<s.fallback<<" max_minor="<<double(s.max_minor)<<std::endl; auto next=std::move(s.t);
                std::cerr<<"phase_step=accepted water_delta="<<double(next.water_delta)<<" air_delta="
                         <<double(next.air_delta)<<" max_gcl="<<double(next.max_gcl)<<std::endl; a=std::move(next.alpha);
            }catch(const std::domain_error& e){std::cerr<<"phase_step=HOLD "<<e.what()<<std::endl;break;}
        }
        std::cout<<deg<<','<<n<<','<<count<<','<<miss<<','<<wall<<','<<wmiss<<','<<std::sqrt(err/(count-miss))<<','<<maxe<<','<<worst[0]<<','<<worst[1]<<','<<worst[2]<<','<<axis<<','<<tilt<<','<<active<<','<<one<<','<<none<<','<<lifted<<','<<none-lifted<<','<<le<<'\n';
        }
    }
}
