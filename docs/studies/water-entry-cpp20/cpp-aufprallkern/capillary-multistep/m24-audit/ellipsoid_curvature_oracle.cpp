#define AUDIT_NO_MAIN
#include "inspect.cpp"
#include "m27_geometry.hpp"

namespace {
using m27_geometry::R;
using m27_geometry::ellipsoid;
using m27_geometry::q2;
constexpr double sigma=.0728,rw=998.2,ra=1.204;
using XYZ=std::array<double,3>;
struct ExactCurvature {
    XYZ B;
    double radius;
    explicit ExactCurvature(double e):
        B{std::pow(R/std::sqrt(1.+e),-2),std::pow(R/std::sqrt(1.+e),-2),
          std::pow(R*(1.+e),-2)},radius(R) {}
    auto implicit(const XYZ& y) const{
        return B[0]*y[0]*y[0]+B[1]*y[1]*y[1]+B[2]*y[2]*y[2];
    }
    double curvature(const XYZ& y)const{
        if(std::abs(implicit(y)-1.)>2e-13)
            throw std::runtime_error("analytic curvature queried off surface");
        XYZ n{B[0]*y[0],B[1]*y[1],B[2]*y[2]};
        double norm=std::hypot(n[0],n[1],n[2]);
        return (B[0]+B[1]+B[2]-
                (B[0]*n[0]*n[0]+B[1]*n[1]*n[1]+B[2]*n[2]*n[2])/(norm*norm))/norm;
    }
    XYZ radial(XYZ x)const{
        const double s=std::sqrt(implicit(x));
        if(!(s>0))throw std::runtime_error("undefined ray");
        for(double& y:x)y/=s;
        return x;
    }
    XYZ normal(const XYZ& x)const{
        // Closest surface on the positive-definite multiplier branch.
        // On this bracket a feasible stationary point is the unique nearest
        // point by positive definiteness of the Lagrangian Hessian.
        const auto Point=[&](double l){
            return XYZ{x[0]/(1.+l*B[0]),x[1]/(1.+l*B[1]),x[2]/(1.+l*B[2])};
        };
        double lo=-.5/(*std::max_element(B.begin(),B.end())),hi=radius*radius;
        if(!(implicit(Point(lo))>=1.&&implicit(Point(hi))<=1.))
            throw std::runtime_error("nearest point outside declared bracket");
        for(int it=0;it<56;++it){
            const auto m=.5*(lo+hi);
            if(implicit(Point(m))>1.)lo=m;else hi=m;
        }
        return Point(.5*(lo+hi));
    }
};

double face_difference(const Faces& a,const Faces& b){
    double p=0;for(int d=0;d<3;++d)for(std::size_t i=0;i<a[d].size();++i)
        p=std::max(p,std::abs(a[d][i]-b[d][i]));
    return p;
}
void run_oracle(int n,double eps,int quad){
    const Grid g{n,n,n,1./n};
    const auto alpha=ellipsoid(g,eps,quad);
    const auto rho=density(alpha);
    const auto hf=height_faces(g,alpha);
    const ExactCurvature geom(eps);
    const auto yz=geom.radial({0.,0.,1.});
    const auto equator=geom.radial({1.,0.,0.});
    const double rxy=R/std::sqrt(1+eps),rz=R*(1+eps);
    if(std::abs(geom.curvature(yz)-2*rz/(rxy*rxy))>1e-12 ||
       std::abs(geom.curvature(equator)-(1/rxy+rxy/(rz*rz)))>1e-12)
        throw std::runtime_error("ellipsoid pole/equator analytic check");
    Faces kr{Field(g.n(),2/R),Field(g.n(),2/R),Field(g.n(),2/R)},kf=kr;
    const Faces rest{Field(g.n()),Field(g.n()),Field(g.n())};
    constexpr double dt=.01;
    const auto Q=q2(g,alpha);
    long double denom=0;
    Field weights(g.n());
    for(std::size_t i=0;i<g.n();++i){
        XYZ x{(i%n+.5)*g.dx-.493,(i/n%n+.5)*g.dx-.481,(i/(n*n)+.5)*g.dx-.517};
        double r2=std::inner_product(x.begin(),x.end(),x.begin(),0.);
        weights[i]=2*x[2]*x[2]-x[0]*x[0]-x[1]*x[1]-Q*r2;
        denom+=alpha[i]*r2;
    }
    long double sum=0,err=0,extension=0;
    std::size_t active=0;
    for(int d=0;d<3;++d)for(std::size_t i=0;i<g.n();++i){
        const auto j=g.neighbor(i,d,1);
        const auto delta=std::abs(alpha[i]-alpha[j]);
        if(delta==0.)continue;
        XYZ x{(i%n+.5)*g.dx-.493,(i/n%n+.5)*g.dx-.481,(i/(n*n)+.5)*g.dx-.517};
        x[d]+=.5*g.dx;
        kr[d][i]=geom.curvature(geom.radial(x));
        kf[d][i]=geom.curvature(geom.normal(x));
        const double b=hf.value[d][i]-kf[d][i],c=kr[d][i]-kf[d][i];
        sum+=delta;err+=delta*b*b;extension+=delta*c*c;++active;
    }
    const auto solve=[&](const Faces& K){
        const auto u=aufprall::capillary::predictor(g,rho,alpha,rest,K,sigma,dt);
        return project(g,rho,u,dt).flux;
    };
    const auto a=solve(hf.value),b=solve(kf),c=solve(kr);
    const auto mode=[&](const Faces& u){
        long double rate=0;
        for(int d=0;d<3;++d)for(std::size_t i=0;i<g.n();++i){
            const auto j=g.neighbor(i,d,1);
            rate+=(.5L*alpha[i]+.5L*alpha[j])*(weights[j]-weights[i])*u[d][i];
        }
        return double(rate/(denom*g.dx*dt));
    };
    const double rhs=-24*sigma/(R*R*R*(3*rw+2*ra))*Q;
    if(!(active>0&&sum>0&&maxabs(div(g,b))<1e-9))
        throw std::runtime_error("unbalanced setup");
    if(eps==0.&&face_difference(b,rest)>1e-12)
        throw std::runtime_error("spherical constant-curvature gauge failed");
    if(eps!=0.&&rhs*mode(b)<=0.)
        throw std::runtime_error("wrong exact projected restoring sign");
    double face_max=-1;
    std::size_t imax=0;
    int dmax=0;
    for(int d=0;d<3;++d)for(std::size_t i=0;i<g.n();++i){
        const double err_face=std::abs(a[d][i]-b[d][i])/dt;
        if(err_face>face_max){face_max=err_face;imax=i;dmax=d;}
    }
    const auto jm=g.neighbor(imax,dmax,1);
    std::cout<<n<<','<<eps<<','<<quad<<','<<active<<','<<hf.supported<<','<<hf.max_omitted_jump
             <<','<<std::sqrt(err/sum)<<','<<std::sqrt(extension/sum)<<','<<mode(a)<<','<<mode(b)
             <<','<<mode(c)<<','<<rhs<<','<<face_difference(a,b)/dt<<','<<face_difference(b,c)/dt<<','<<Q<<','<<dmax<<','<<imax%n<<','<<imax/n%n<<','<<imax/(n*n)
             <<','<<alpha[imax]<<','<<alpha[jm]<<','<<hf.value[dmax][imax]<<','<<kf[dmax][imax]<<'\n';
}
}
int main(int argc,char** argv)try{
    if(argc>2||(argc==2&&std::string(argv[1])!="smoke"))throw std::invalid_argument("ellipsoid oracle [smoke]");
    std::cout<<std::setprecision(17)<<"N,epsilon,quad,active,HF_support,omitted_alpha,HF_curvature_rms,extension_rms,HF_modal_accel,exact_normal_modal_accel,exact_radial_modal_accel,continuum_linear_Q_accel,HF_face_accel_diff,oracle_extension_face_accel_diff,Q,peak_axis,peak_x,peak_y,peak_z,peak_alpha_L,peak_alpha_R,peak_HF_k,peak_exact_k\n";
    if(argc==2){run_oracle(24,.02,24);return 0;}
    for(int n:{24,32,48})for(double e:{-.02,-.01,0.,.01,.02}){
        run_oracle(n,e,24);
        if(n<=32&&(e==-.02||e==0||e==.02))run_oracle(n,e,48);
    }
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
