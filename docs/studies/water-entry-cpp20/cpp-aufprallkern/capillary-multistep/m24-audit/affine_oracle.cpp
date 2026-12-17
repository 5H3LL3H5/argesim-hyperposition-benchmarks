#include "sharp.hpp"
#include <iomanip>
#include <numbers>
namespace {
constexpr double cx=.493,cy=.481,cz=.517,R=.20,a0=.01980262729617973;
constexpr double tau=2*std::numbers::pi_v<double>;
Field sample(const Grid& g,double a,int q){
    const double rz=R*std::exp(a),rxy=R*std::exp(-.5*a);
    Field f(g.n());
    for(int y=0;y<g.ny;++y)for(int x=0;x<g.nx;++x)for(int z=0;z<g.nz;++z){
        long double volume=0;
        for(int v=0;v<q;++v)for(int u=0;u<q;++u){
            const auto dx=((x+(u+.5)/q)*g.dx-cx)/rxy;
            const auto dy=((y+(v+.5)/q)*g.dx-cy)/rxy;
            const auto r2=1.-dx*dx-dy*dy;
            if(r2<=0.)continue;
            const double b=z*g.dx,t=(z+1)*g.dx;
            const double lo=cz-rz*std::sqrt(r2),hi=cz+rz*std::sqrt(r2);
            if(lo<=b&&hi>=t)volume+=1.;
            else if(lo<t&&hi>b)volume+=(std::min(t,hi)-std::max(b,lo))/g.dx;
        }
        f[g.id(x,y,z)]=double(volume/(q*q));
    }
    return f;
}
double q2(const Grid& g,const Field& a){
    long double p=0,m=0;
    for(std::size_t i=0;i<g.n();++i){
        const auto x=(i%g.nx+.5)*g.dx-cx,y=(i/g.nx%g.ny+.5)*g.dx-cy,z=(i/(g.nx*g.ny)+.5)*g.dx-cz;
        p+=a[i]*(2*z*z-x*x-y*y);m+=a[i]*(z*z+x*x+y*y);
    }
    if(!(m>0))throw std::runtime_error("missing ellipsoid");
    return double(p/m);
}
std::array<Field,3> shape(const Grid& g){
    Faces edge{Field(g.n()),Field(g.n()),Field(g.n())};
    Faces c=edge;
    // Edges on the periodic shared vertex lattice, positive orientation.
    // Vector potential -cross(r,M*r)/3, M=diag(-1/2,-1/2,1).
    for(int x=0;x<g.nx;++x)for(int y=0;y<g.ny;++y)for(int z=0;z<g.nz;++z)for(int d=0;d<3;++d){
        const double X=(x+.5*(d==0))*g.dx-cx,Y=(y+.5*(d==1))*g.dx-cy,
                     Z=(z+.5*(d==2))*g.dx-cz;
        const double R0=std::max({std::abs(X),std::abs(Y),std::abs(Z)});
        const double t=std::clamp((R0-.28)/.16,0.,1.);
        const auto chi=1-t*t*(3-2*t);
        edge[d][g.id(x,y,z)]=d==0?-.5*Y*Z*chi:d==1?.5*X*Z*chi:0.;
    }
    for(std::size_t i=0;i<g.n();++i)for(int d=0;d<3;++d){
        const auto p=g.neighbor(i,d,1);
        const int e=(d+1)%3,f=(d+2)%3;
        c[d][i]=(edge[f][g.neighbor(p,e,1)]-edge[f][p]-edge[e][g.neighbor(p,f,1)]+edge[e][p])/(g.dx*g.dx);
    }
    return c;
}
double analytic(double a){
    return 2*std::expm1(3*a)/(std::exp(3*a)+2);
}
}
int main(int argc,char** argv){
    if(argc!=3)throw std::invalid_argument("affine_oracle N steps_per_period");
    const int n=std::stoi(argv[1]),nt=std::stoi(argv[2]);
    if((n!=16&&n!=24)||(nt!=64&&nt!=128))throw std::invalid_argument("bounded diagnostic grid/time");
    const Grid g{n,n,n,1./n};
    const auto base=shape(g);
    // Verify the exact affine carrier in an interior subset that contains
    // the swept ellipsoid with a margin of more than a grid cell.
    const std::array<double,3> C={cx,cy,cz};
    double err=0.;
    for(std::size_t i=0;i<g.n();++i)for(int d=0;d<3;++d){
        std::array<double,3> P={(i%n+.5)*g.dx,(i/n%n+.5)*g.dx,(i/(n*n)+.5)*g.dx};
        P[d]+=.5*g.dx;
        for(int j=0;j<3;++j)P[j]-=C[j];
        if(std::max({std::abs(P[0]),std::abs(P[1]),std::abs(P[2])})>.23)continue;
        err=std::max(err,std::abs(base[d][i]-(d==2?1.:-.5)*P[d]/g.dx));
    }
    if(err>1e-12)throw std::runtime_error("discrete affine velocity mismatch");
    auto a=sample(g,a0,24);
    const auto a00=std::accumulate(a.begin(),a.end(),0.L);
    std::cout<<std::setprecision(17)<<"s,analytic,sampled_native,advected_native,max_gcl,volume_error,limited\n";
    std::cout<<0<<','<<analytic(a0)<<','<<q2(g,a)<<','<<q2(g,a)<<",0,0,0\n";
    for(int k=1;k<=nt*5/16;++k){
        const auto s=double(k)/nt;
        const double prev=a0*std::cos(tau*(k-1)/nt),next=a0*std::cos(tau*s);
        auto Cstep=base;
        for(auto& d:Cstep)for(auto& x:d)x*=next-prev;
        audit::Step update;
        try{update=audit::sharp(g,a,Cstep);}
        catch(const audit::DonorFailure& e){std::cerr<<"HOLD step="<<k<<" donor="<<e.cell<<'\n';return 2;}
        a=std::move(update.alpha);
        const auto vol=std::abs(std::accumulate(a.begin(),a.end(),0.L)-a00)/a00;
        if(vol>1e-12L)throw std::runtime_error("global volume balance");
        double oracle=NAN;
        if(k%(nt/64)==0)oracle=q2(g,sample(g,next,24));
        std::cout<<s<<','<<analytic(next)<<','<<oracle<<','<<q2(g,a)<<','
                 <<update.max_gcl<<','<<vol<<','<<update.limited<<'\n';
    }
}
