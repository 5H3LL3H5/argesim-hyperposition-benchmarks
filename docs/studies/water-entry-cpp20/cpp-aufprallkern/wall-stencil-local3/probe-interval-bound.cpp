#include "audited.hpp"
#include <fstream>
#include "../wall-balance/balanced.hpp"
#include "../wall-transport/sealed-plic.hpp"
#include <iostream>
#include <iomanip>
#include <numbers>

using namespace sealed;
using namespace audited_hf;
int main(int argc,char** argv){
    const int q=argc==1?16:std::stoi(argv[1]);
    if(q!=16&&q!=32&&q!=48)throw std::invalid_argument("unsupported quadrature");
    std::cout<<std::setprecision(12);
    std::cout<<"theta,n,mixed,missing,wall_mixed,wall_missing,k_rmse,k_max_error,x_worst,y_worst,z_worst,axis,tilt,active_faces,one_support,both_missing,lifted,remaining,lifted_max_error\n";
    for(double deg:{120.})for(int n:{64})for(double budget:{0.,1e-19}){
        deviation=budget;
        if(q!=16&&n!=64)continue;
        const Grid g({n,n,n},1./n);
        const double C=std::cos(deg*std::numbers::pi_v<double>/180.);
        constexpr double R=.25;
        V a(g.size());
        std::ifstream in("cap120-pre-step7.bin",std::ios::binary);
        in.exceptions(std::ios::badbit|std::ios::failbit);
        in.read(reinterpret_cast<char*>(a.data()),a.size()*sizeof(double));
        for(int step=7;step<=7;++step){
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
            if(ct<2||(max-min)*g.h>.02)return {};
            return sum/ct;
        };
        int active=0,one=0,none=0,lifted=0,strong=0;double le=0.,max_missing=0.;
        long double sq=0.,maxkick=0.;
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
        for(std::size_t e=0;e<K.size();++e){
            auto [i,j]=g.edges[e];
            if(a[i]!=a[j]&&!std::isfinite(K[e])){
                double da=std::abs(a[i]-a[j]);
                max_missing=std::max(max_missing,da);
                if(da>1e-8)++strong;
                // Conditional on a curvature from a finite-volume divergence
                // of unit normals, |k| <= 6/h. No k or phase is altered.
                const long double beta=1.L/(1.204L+.5L*(a[i]+a[j])*(998.2L-1.204L));
                const long double bound=.002L*beta*.0728L*(6.L/g.h)*(da/g.h);
                maxkick=std::max(maxkick,bound);
                sq+=bound*bound/beta*g.h*g.h*g.h;
            }
        }
        std::cerr<<std::setprecision(12)<<"deviation_budget="<<deviation<<" active="<<active
                 <<" missing="<<none-lifted<<" strong_missing="<<strong<<" max_missing="<<max_missing<<" lift_max_error="<<le<<" max_predictor_m_s="<<maxkick
                 <<" hodge_weighted_error_bound_sqrtkg_m_s="<<std::sqrt(sq)
                 <<" stochastic_or_run_acceptance=false"<<std::endl;
        std::cout<<deg<<','<<n<<','<<count<<','<<miss<<','<<wall<<','<<wmiss<<','<<std::sqrt(err/(count-miss))<<','<<maxe<<','<<worst[0]<<','<<worst[1]<<','<<worst[2]<<','<<axis<<','<<tilt<<','<<active<<','<<one<<','<<none<<','<<lifted<<','<<none-lifted<<','<<le<<'\n';
        }
    }
}
