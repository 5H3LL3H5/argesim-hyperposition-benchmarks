#include "bounded_upwind.hpp"
#include <iomanip>
#include <iostream>

using namespace aufprall::deformation;
constexpr double rw=998.2,ra=1.204;
constexpr V tracer{.125,-.3125,.0625};
double density(double a){return rw*a+ra*(1-a);}
double omega(double r2){return 1.8+6*r2;}
double psi(double x,double y){
    const auto r2=(x-.5)*(x-.5)+(y-.5)*(y-.5);
    return .9*r2+1.5*r2*r2;
}
// Analytic characteristic of differential rotation away from periodic seam.
double exact(double x,double y,double time){
    const auto A=x-.5,B=y-.5,r2=A*A+B*B;
    const auto w=-time*omega(r2),c=std::cos(w),s=std::sin(w);
    const auto x0=.5+c*A-s*B,y0=.5+s*A+c*B;
    const auto r0=((x0-.65)*(x0-.65)+(y0-.50)*(y0-.50))/(.16*.16);
    return .07+.73*std::pow(std::max(0.,1.-r0),2);
}
double exact_cell(int x,int y,int n,double t){
    // Deterministic subcell quadrature of the independent continuum characteristic.
    constexpr int q=16; double a=0;
    for(int i=0;i<q;++i)for(int j=0;j<q;++j)
        a+=exact((x+(i+.5)/q)/n,(y+(j+.5)/q)/n,t);
    return a/(q*q);
}
Carrier carrier(Grid g,double dt){
    Carrier c{std::vector<double>(g.count()),std::vector<double>(g.count()),std::vector<double>(g.count())};
    const auto n=g.n;
    const auto p=[&](int i,int j){return psi(double(i%n)/n,double(j%n)/n);};
    for(std::size_t i=0;i<g.count();++i){
        const auto q=g.coord(i);const auto x=q[0],y=q[1];
        c[0][i]=-(p(x+1,y+1)-p(x+1,y))*dt*n*n;
        c[1][i]= (p(x+1,y+1)-p(x,y+1))*dt*n*n;
    }
    return c;
}
using Budget=std::array<long double,6>;
Budget sums(std::span<const State> s){
    Budget b{};
    for(const auto& q:s){
        const auto v=1.L/s.size();
        b[0]+=v*rw*q.a;b[1]+=v*ra*(1-q.a);
        long double p2=0;
        for(int i=0;i<3;++i){b[i+2]+=v*q.p[i];p2+=static_cast<long double>(q.p[i])*q.p[i];}
        b[5]+=.5L*v*p2/density(q.a);
    }
    return b;
}
struct Report {double forward,return_error;};
Report verify(int n,int steps){
    Grid g(n);constexpr double T=.4;const double dt=T/steps;
    auto c=carrier(g,dt);
    std::vector<State> a(g.count());std::vector<double> initial(a.size()),forward(a.size());
    for(std::size_t i=0;i<a.size();++i){
        auto q=g.coord(i);initial[i]=exact_cell(q[0],q[1],n,0);
        forward[i]=exact_cell(q[0],q[1],n,T);
        a[i].a=initial[i];
        for(int k=0;k<3;++k)a[i].p[k]=tracer[k]*density(a[i].a);
    }
    const auto base=sums(a);
    Budget maxerr{};double vmax=0,defects[2]{};
    for(int leg=0;leg<2;++leg){
        if(leg)for(auto& f:c)for(auto& u:f)u=-u;
        for(int j=0;j<steps;++j){
            a=update(g,a,c,rw,ra);
            const auto b=sums(a);
            for(std::size_t k=0;k<6;++k)maxerr[k]=std::max(maxerr[k],std::abs(b[k]-base[k]));
            for(const auto& q:a)for(int k=0;k<3;++k)vmax=std::max(vmax,std::abs(q.p[k]/density(q.a)-tracer[k]));
        }
        const auto& ref=leg?initial:forward;
        for(std::size_t i=0;i<a.size();++i)defects[leg]+=std::abs(a[i].a-ref[i])/a.size();
    }
    if(!std::ranges::all_of(maxerr,[](long double x){return x<1.e-9L;})||vmax>1.e-11)
        throw std::runtime_error("general-flux mass/momentum audit failed");
    std::cout<<"N="<<n<<" dt="<<dt<<" forward_L1="<<defects[0]<<" return_L1="<<defects[1]
      <<" water_max="<<maxerr[0]<<" air_max="<<maxerr[1]<<" momentum_x_max="<<maxerr[2]
      <<" kinetic_max="<<maxerr[5]<<" uniform_mixture_velocity_err="<<vmax<<'\n';
    return {defects[0],defects[1]};
}
int main() try {
    std::cout<<std::scientific<<std::setprecision(9);
    auto a=verify(16,32),b=verify(32,64),c=verify(32,128);
    if(!(b.forward<a.forward&&b.return_error<a.return_error&&std::abs(c.forward-b.forward)<.01))
        throw std::runtime_error("deformation sweep failed refinement envelope");
    const Grid g(16);std::vector<State> x(g.count(),{.25,{0,0,0}});
    auto f=carrier(g,.5); bool reject=false;
    try{(void)update(g,x,f,rw,ra);}catch(const std::domain_error&){reject=true;}
    if(!reject)throw std::runtime_error("large simultaneous outflow not caught");
    f=carrier(g,.01);f[0][0]+=.001;reject=false;
    try{(void)update(g,x,f,rw,ra);}catch(const std::domain_error&){reject=true;}
    if(!reject)throw std::runtime_error("discrete geometric imbalance not caught");
    std::cout<<"PASS: variable two-component divergence-free deformation and reversal, conservative first-order reference only.\n";
    return 0;
}catch(std::exception const& e){std::cerr<<"deformation FAIL: "<<e.what()<<'\n';return 1;}
