#include "balanced.hpp"
#include "../wall-height/height.hpp"
#include <iomanip>
#include <iostream>
#include <numbers>

using namespace sealed;
using wall_height::Row;
constexpr double sig=.0728,R=.42,dt=.004,pi=std::numbers::pi_v<double>;
struct Cap {
    double c;
    double H(double y,double z)const{
        auto a=R*R-y*y-(z+R*c)*(z+R*c);
        if(!(a>0))throw std::invalid_argument("unqualified height sample");
        return std::sqrt(a);
    }
};
template<class F> void integrate(const Grid& g,const Cap& f,int j,int k,F emit){
    constexpr int q=16;
    V a(g.n[0]);
    for(int p=0;p<q;++p)for(int r=0;r<q;++r){
        double y=(j-g.n[1]/2+(p+.5)/q-.5)*g.h,z=(k+(r+.5)/q)*g.h;
        double x=f.H(y,z)/g.h;
        if(x<1||x>g.n[0]-1)throw std::invalid_argument("unqualified phase endpoints");
        for(int i=0;i<g.n[0];++i)a[i]+=std::clamp(x-i,0.,1.);
    }
    for(int i=0;i<g.n[0];++i)emit(i,a[i]/(q*q));
}
int main(){
    std::cout<<std::setprecision(12);
    std::cout<<"theta,n,mode,interface_faces,max_k_error,p_jump,max_u,max_div,pressure_work,energy_defect\n";
    for(double angle:{68.,120.})for(int n:{32,64,128}){
        const Grid g({n,n/4+1,n/8},1./n);
        const Cap f{std::cos(angle*pi/180.)};
        const int ny=g.n[1],nz=g.n[2];
        V a(g.size()),rho(g.size()),height((ny+4)*(nz+1)),kappa(g.size());
        auto hh=[&](int j,int k)->double&{return height[k*(ny+4)+j+2];};
        for(int k=0;k<=nz;++k)for(int j=-2;j<ny+2;++j){
            integrate(g,f,j,k,[&](int i,double x){
                hh(j,k)+=x*g.h;
                if(j>=0&&j<ny&&k<nz){auto ix=g.id(i,j,k);a[ix]=x;rho[ix]=1.204+x*(998.2-1.204);}
            });
        }
        double ek=0.;
        for(int k=0;k<nz;++k)for(int j=0;j<ny;++j){
            double K;
            if(k==0){
                Row r0{},r1{};
                for(int u=-2;u<=2;++u){r0[u+2]=hh(j+u,0);r1[u+2]=hh(j+u,1);}
                K=wall_height::evaluate(r0,r1,g.h,f.c).curvature;
            }else{
                double h=g.h,y=(hh(j+1,k)-hh(j-1,k))/(2*h),z=(hh(j,k+1)-hh(j,k-1))/(2*h);
                double yy=(hh(j+1,k)-2*hh(j,k)+hh(j-1,k))/(h*h),zz=(hh(j,k+1)-2*hh(j,k)+hh(j,k-1))/(h*h);
                double yz=(hh(j+1,k+1)-hh(j+1,k-1)-hh(j-1,k+1)+hh(j-1,k-1))/(4*h*h);
                K=-((1+z*z)*yy-2*y*z*yz+(1+y*y)*zz)/std::pow(1+y*y+z*z,1.5);
            }
            ek=std::max(ek,std::abs(K-2/R));
            for(int i=0;i<n;++i)kappa[g.id(i,j,k)]=K;
        }
        const auto mobility=beta(g,rho);
        for(bool variable:{false,true}){
            const auto nan=std::numeric_limits<double>::quiet_NaN();
            V ks(g.edges.size(),nan);
            int count=0;std::size_t first=ks.size();
            for(std::size_t e=0;e<ks.size();++e){
                auto [i,j]=g.edges[e];if(a[i]!=a[j]){++count;first=std::min(first,e);ks[e]=variable?.5*(kappa[i]+kappa[j]):2/R;}
            }
            if(count==0||count>=static_cast<int>(ks.size()))throw std::runtime_error("no mask test");
            auto star=capillary(g,rho,a,ks,sig,dt);
            auto out=project(g,rho,star,dt);
            auto correction=grad(g,mobility,out.pressure);
            long double pw=0.,ke=0.,impulsew=0.;
            for(std::size_t i=0;i<star.size();++i){
                auto u=out.flux[i],b=mobility[i];
                pw+=dt*u*correction[i]/b;
                impulsew+=u*star[i]/b;
                ke+=.5*u*u/b;
            }
            double dw=0.,da=0.;int nw=0,na=0;
            for(std::size_t i=0;i<a.size();++i){
                if(a[i]==1.){dw+=out.pressure[i];++nw;}
                if(a[i]==0.){da+=out.pressure[i];++na;}
            }
            if(nw==0||na==0)throw std::runtime_error("missing bulk");
            auto pjump=dw/nw-da/na, umax=peak(out.flux);
            const auto defect=std::abs(2*ke-impulsew+pw);
            if(out.divmax>3e-9||std::abs(pw)>1e-10||defect>1e-12||
                (variable&&(std::abs(pjump-2*sig/R)>1e-3||umax>1e-6||ek>.05))||
                (!variable&&(std::abs(pjump-2*sig/R)>1e-8||umax>3e-10)))
                throw std::runtime_error("projection balance failed");
            ks[first]=nan;bool rejected=false;
            try{(void)capillary(g,rho,a,ks,sig,dt);}catch(const std::invalid_argument&){rejected=true;}
            if(!rejected)throw std::runtime_error("missing active curvature accepted");
            std::cout<<angle<<','<<n<<','<<(variable?"reconstructed":"constant")<<','<<count<<','
                     <<(variable?ek:0.)<<','<<pjump<<','<<umax<<','<<out.divmax<<','<<pw<<','<<defect<<'\n';
        }
    }
}
