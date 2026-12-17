#include "stencil.hpp"
#include <iostream>
#include <iomanip>
#include <numbers>

using namespace sealed;
using namespace automatic_hf;
int main(int argc,char** argv){
    const int q=argc==1?16:std::stoi(argv[1]);
    if(q!=16&&q!=32&&q!=48)throw std::invalid_argument("unsupported quadrature");
    std::cout<<std::setprecision(12);
    std::cout<<"theta,n,mixed,missing,wall_mixed,wall_missing,k_rmse,k_max_error,x_worst,y_worst,z_worst,axis,tilt\n";
    for(double deg:{68.,120.})for(int n:{32,48,64}){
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
        int count=0,miss=0,wall=0,wmiss=0;double err=0,maxe=0.,tilt=0.; Cell worst{}; int axis=-1;
        for(int k=0;k<n;++k)for(int j=0;j<n;++j)for(int i=0;i<n;++i){
            double v=a[g.id(i,j,k)];
            if(!(v>=0&&v<=1))throw std::runtime_error("invalid integrated volume");
            if(v==0||v==1)continue;
            ++count;if(k==0)++wall;
            auto s=select(g,a,{i,j,k},4,C);
            if(!s){++miss;if(k==0)++wmiss;continue;}
            double e=s->k-2/R;err+=e*e;if(std::abs(e)>maxe){maxe=std::abs(e);worst={i,j,k};axis=s->axis;tilt=s->tilt;}
        }
        if(wall==0||count-miss==0||!std::isfinite(err))throw std::runtime_error("degenerate probe");
        std::cout<<deg<<','<<n<<','<<count<<','<<miss<<','<<wall<<','<<wmiss<<','<<std::sqrt(err/(count-miss))<<','<<maxe<<','<<worst[0]<<','<<worst[1]<<','<<worst[2]<<','<<axis<<','<<tilt<<'\n';
    }
}
