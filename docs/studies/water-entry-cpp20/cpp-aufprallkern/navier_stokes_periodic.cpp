#include "pressure_mac.hpp"

// Constant-density prototype: conservative centered dual-face convection,
// central viscosity and MAC pressure projection. No boundaries/capillarity.
static Faces advance(const Grid& g,const Faces& u,double dt,double nu) {
    auto next=u;
    double maxu=0;
    for(const auto& f:u)maxu=std::max(maxu,maxabs(f));
    if(dt*3*maxu/g.dx>=.4||dt*nu/(g.dx*g.dx)>=1./8.)
        throw std::invalid_argument("explicit time step outside prototype envelope");
    const auto face_flux=[&](std::size_t i,int q,int d){
        const auto iq=g.neighbor(i,q,+1),id=g.neighbor(i,d,+1);
        return .25*(u[d][i]+u[d][iq])*(u[q][i]+u[q][id]);
    };
    for(std::size_t i=0;i<g.n();++i)for(int q=0;q<3;++q){
        double conv=0.,lap=0.;
        for(int d=0;d<3;++d) {
            const auto back=g.neighbor(i,d,-1), forward=g.neighbor(i,d,+1);
            conv+=(face_flux(i,q,d)-face_flux(back,q,d))/g.dx;
            lap+=(u[q][forward]-2*u[q][i]+u[q][back])/(g.dx*g.dx);
        }
        next[q][i]+=dt*(nu*lap-conv);
    }
    return project(g,Field(g.n(),1.),next,dt).flux;
}
static Faces vortex(const Grid& g,double t,double nu) {
    Faces result{Field(g.n()),Field(g.n()),Field(g.n(),0.)};
    const double a=std::exp(-2*nu*t);
    for(int z=0;z<g.nz;++z)for(int y=0;y<g.ny;++y)for(int x=0;x<g.nx;++x) {
       const auto i=g.id(x,y,z);
       result[0][i]=a*std::sin((x+1)*g.dx)*std::cos((y+.5)*g.dx);
       result[1][i]=-a*std::cos((x+.5)*g.dx)*std::sin((y+1)*g.dx);
    }
    return result;
}
int main() {
    constexpr double nu=.05,time=.2;
    double previous=1.;
    for(int n:{16,32}) {
        Grid g{n,n,4,2*std::numbers::pi/n};
        const int steps=n;
        const double dt=time/steps;
        auto u=vortex(g,0,nu);
        const auto ref=vortex(g,time,nu);
        for(int k=0;k<steps;++k)u=advance(g,u,dt,nu);
        double err2=0.,norm2=0.,maxmean=0.;
        for(int q=0;q<3;++q) {
            maxmean=std::max(maxmean,std::abs(std::accumulate(u[q].begin(),u[q].end(),0.)/g.n()));
            for(std::size_t i=0;i<g.n();++i){const double e=u[q][i]-ref[q][i];err2+=e*e;norm2+=ref[q][i]*ref[q][i];}
        }
        const double err=std::sqrt(err2/norm2),defect=maxabs(div(g,u));
        if(!(err<previous&&err<.005&&defect<1e-8&&maxmean<1e-10))throw std::runtime_error("periodic NS control failed");
        std::cout<<"grid="<<n<<"x"<<n<<"x4 steps="<<steps<<" relative_L2="<<err<<" max_div="<<defect<<" max_mean_velocity="<<maxmean<<"\n";
        previous=err;
    }
    std::cout<<"PASS: one-phase periodic NS Taylor-Green only; not water entry\n";
    return 0;
}
