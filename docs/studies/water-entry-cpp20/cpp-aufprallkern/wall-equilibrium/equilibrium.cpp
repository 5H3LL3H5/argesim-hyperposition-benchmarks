#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <numeric>
#include <stdexcept>
#include <vector>

using V=std::vector<double>;
constexpr double pi=std::numbers::pi_v<double>;
double dot(const V& a,const V& b){return std::inner_product(a.begin(),a.end(),b.begin(),0.);}
struct Eval {double e,vol,area;V g;};
struct Model {
    V s,c;
    double wet;
    Model(int n,double theta):s(n),c(n),wet(std::cos(theta)){
        for(int i=0;i<n;++i){double phi=pi*.5*i/(n-1);s[i]=std::sin(phi);c[i]=std::cos(phi);}
        c.back()=0.;
    }
    Eval operator()(const V& q)const{
        const int n=q.size();
        V a(n),v(n);
        double A=-pi*wet*q.back()*q.back(),W=0.;
        a.back()=-2*pi*wet*q.back();
        for(int i=0;i<n-1;++i){
            int j=i+1;
            double x=q[i]*s[i],y=q[j]*s[j],z=q[i]*c[i],w=q[j]*c[j];
            double d=y-x,jump=z-w,L=std::hypot(d,jump),sum=x+y,H=x*x+x*y+y*y;
            A+=pi*sum*L;
            W+=pi/3*jump*H;
            a[i]+=pi*(s[i]*L+sum*(-d*s[i]+jump*c[i])/L);
            a[j]+=pi*(s[j]*L+sum*( d*s[j]-jump*c[j])/L);
            v[i]+=pi/3*(c[i]*H+jump*(2*x+y)*s[i]);
            v[j]+=pi/3*(-c[j]*H+jump*(x+2*y)*s[j]);
        }
        if(!(W>0.))throw std::runtime_error("nonpositive volume");
        const double scale=std::pow(W,-2./3.);
        for(int i=0;i<n;++i)a[i]=(a[i]-(2./3.)*A/W*v[i])*scale;
        return {A*scale,W,A,a};
    }
};
struct Fit{V q;Eval f;int accepted;double initial;};
Fit solve(const Model& m,V q){
    const int n=q.size()-1; // fixed first radius removes scale null direction
    Eval e=m(q);double initial=e.e;
    V H(n*n);
    auto reset=[&]{std::fill(H.begin(),H.end(),0.);for(int i=0;i<n;++i)H[i*n+i]=1.;};
    reset();
    int k=0;
    for(;k<2000;++k){
        V g(e.g.begin()+1,e.g.end()),d(n);
        if(std::sqrt(dot(g,g))<3e-7)break;
        for(int i=0;i<n;++i)for(int j=0;j<n;++j)d[i]-=H[i*n+j]*g[j];
        double gd=dot(g,d);
        if(!(gd<0.)){reset();for(int i=0;i<n;++i)d[i]=-g[i];gd=-dot(g,g);}
        double alpha=1.;
        V z=q;
        Eval b=e;
        for(;;alpha*=.5){
            if(alpha<1e-14)throw std::runtime_error("line search stalled");
            for(int i=0;i<n;++i)z[i+1]=q[i+1]+alpha*d[i];
            if(*std::min_element(z.begin(),z.end())<=.05)continue;
            b=m(z);if(b.e<=e.e+1e-4*alpha*gd)break;
        }
        V u(n),y(n),Hy(n);
        for(int i=0;i<n;++i){u[i]=z[i+1]-q[i+1];y[i]=b.g[i+1]-g[i];}
        for(int i=0;i<n;++i)for(int j=0;j<n;++j)Hy[i]+=H[i*n+j]*y[j];
        double uy=dot(u,y);
        if(uy>1e-23){
            double coeff=(uy+dot(y,Hy))/(uy*uy);
            for(int i=0;i<n;++i)for(int j=0;j<n;++j)
                H[i*n+j]+=coeff*u[i]*u[j]-(Hy[i]*u[j]+u[i]*Hy[j])/uy;
        }
        q=z;e=b;
    }
    if(k==2000)throw std::runtime_error("did not converge");
    return {q,e,k,initial};
}
void check_gradient(){
    for(double deg:{68.,120.}){
        Model m(13,deg*pi/180.);
        V q(13);
        for(int i=0;i<13;++i)q[i]=1.+.11*std::sin(.4*i);
        const auto e=m(q);
        for(int i=0;i<13;++i){
            V a=q,b=q;a[i]+=1e-6;b[i]-=1e-6;
            if(std::abs((m(a).e-m(b).e)/2e-6-e.g[i])>3e-8)
                throw std::runtime_error("analytic gradient mismatch");
        }
        if(std::abs(dot(q,e.g))>2e-13)
            throw std::runtime_error("energy must be scale invariant");
    }
}
int main(){
    check_gradient();
    std::cout<<std::setprecision(12);
    std::cout<<"theta_deg,n,seed,steps,E_initial,E_final,gradient_L2,volume_error,angle_raw_deg,angle_extrap_deg,pressure_energy,pressure_ref,overhang,overhang_ref\n";
    for(double deg:{68.,120.}){
        double theta=deg*pi/180.,cc=std::cos(theta),R=std::cbrt(3/(pi*(2-3*cc+cc*cc*cc)));
        double prev=1e9,first_seed=0.;
        for(int n:{17,33,65})for(int seed:{0,1}){
            Model m(n,theta);V q(n,1.);
            if(seed)for(int i=0;i<n;++i)q[i]+=0.12*m.s[i]*m.s[i]*(1.+0.2*std::sin(11*pi*i/(n-1)));
            auto f=solve(m,q);double scale=std::cbrt(1./f.f.vol);V x(n),z(n);
            for(int i=0;i<n;++i){x[i]=scale*f.q[i]*m.s[i];z[i]=scale*f.q[i]*m.c[i];}
            double vol=m([&]{V t=f.q;for(auto& i:t)i*=scale;return t;}()).vol;
            auto angle=[&](int i){return std::atan2(z[i]-z[i+1],x[i+1]-x[i]);};
            double angle1=angle(n-2),angle2=angle(n-3),l1=std::hypot(x[n-1]-x[n-2],z[n-2]-z[n-1]),l2=std::hypot(x[n-2]-x[n-3],z[n-3]-z[n-2]);
            double ext=angle1+(angle1-angle2)*l1/(l1+l2);
            double p=2*f.f.e/3., pref=2/R,over=*std::max_element(x.begin(),x.end())-x.back();
            double norm=std::sqrt(dot(f.f.g,f.f.g)),ep=std::abs(p/pref-1);
            if(f.f.e>=f.initial||norm>8e-7||std::abs(vol-1)>2e-14||ep>.004||
               std::abs(ext-theta)>.008||(deg>90 && over<.07)||(deg<90 && over>1e-10))
                throw std::runtime_error("physical checks failed");
            if(!seed){
                if(ep>=prev)throw std::runtime_error("refinement check");
                prev=ep;first_seed=f.f.e;
            }else if(std::abs(f.f.e-first_seed)>2e-11){
                throw std::runtime_error("seed sensitivity");
            }
            std::cout<<deg<<','<<n<<','<<seed<<','<<f.accepted<<','<<f.initial<<','<<f.f.e<<','<<norm<<','<<vol-1<<','<<angle1*180/pi<<','<<ext*180/pi<<','<<p<<','<<pref<<','<<over<<','<<(deg>90?R*(1-std::sin(theta)):0.)<<'\n';
        }
    }
}
