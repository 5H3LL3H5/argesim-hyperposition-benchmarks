#include "capillary_mac.hpp"
#include <iomanip>

// Deterministic subcell quadrature of sphere geometry; this is prescribed
// volume fraction, not evolved VOF. Off-grid center exercises mixed cells.
Field sphere_fill(Grid g,double radius) {
    Field alpha(g.n());
    constexpr int quad=10;
    const auto rs=radius*radius;
    const std::array<double,3> center{.493,.481,.517};
    for(int z=0;z<g.nz;++z) for(int y=0;y<g.ny;++y) for(int x=0;x<g.nx;++x) {
        double f=0;
        for(int j=0;j<quad;++j) for(int i=0;i<quad;++i) {
            const double X=g.dx*(x+(i+.5)/quad)-center[0],Y=g.dx*(y+(j+.5)/quad)-center[1];
            const double r=rs-X*X-Y*Y;
            if(r<=0) continue;
            const double h=std::sqrt(r);
            const double lo=g.dx*z-center[2],hi=g.dx*(z+1)-center[2];
            f+=std::max(0.,std::min(h,hi)-std::max(-h,lo))/g.dx;
        }
        alpha[g.id(x,y,z)]=std::clamp(f/(quad*quad),0.,1.); // sampling roundoff only
    }
    return alpha;
}
static Faces make(Grid g,double v){return {Field(g.n(),v),Field(g.n(),v),Field(g.n(),v)};}
static double velocity(Faces const& u){return std::max({maxabs(u[0]),maxabs(u[1]),maxabs(u[2])});}
int main(){
    std::size_t count=0;
    const auto req=[&](bool v,const char* why){if(!v)throw std::runtime_error(why);++count;};
    constexpr double sigma=.0728,dt=.0002;
    std::cout<<std::scientific<<std::setprecision(7);
    for(const int n:{16,24,32}) for(double radius:{.17,.23}) {
        Grid g{n,n,n,1./n};
        auto alpha=sphere_fill(g,radius);
        const auto mixed=std::ranges::count_if(alpha,[](double a){return a>1e-14&&a<1-1e-14;});
        req(mixed>0,"sphere must have mixed phase cells");
        auto rho=alpha;
        for(auto& d:rho)d=1.204+(998.2-1.204)*d;
        const double jump=2*sigma/radius;
        auto initial=make(g,0),k=make(g,2/radius);
        auto star=aufprall::capillary::predictor(g,rho,alpha,initial,k,sigma,dt);
        req(velocity(star)>1e-6,"force is actually applied");
        auto p=project(g,rho,star,dt);
        double liquid=0,air=0;
        std::size_t nw=0,na=0;
        for(std::size_t i=0;i<g.n();++i) {
            if(alpha[i]>=1-1e-14){liquid+=p.p[i];++nw;}
            if(alpha[i]<=1e-14){air+=p.p[i];++na;}
        }
        req(nw>0 && na>0,"pressure sampled in both phase interiors");
        const double delta=liquid/nw-air/na;
        const auto vel=velocity(p.flux), residual=maxabs(div(g,p.flux));
        req(std::abs(delta-jump)<1e-9,"positive Laplace pressure jump");
        req(vel<1e-10,"balanced interface numerical velocity");
        req(residual<1e-8,"divergence after projection");
        std::cout<<"N="<<n<<" R="<<radius<<" mixed="<<mixed<<" delta_p="<<delta
                 <<" abs_error="<<std::abs(delta-jump)<<" max_u_face="<<vel
                 <<" max_div="<<residual<<" pcg_iters="<<p.iterations<<"\n";
        if(n==16&&radius==.17) {
            auto negative=project(g,rho,aufprall::capillary::predictor(g,rho,alpha,initial,make(g,-2/radius),sigma,dt),dt);
            req(negative.p[g.id(n/2,n/2,n/2)]<negative.p[g.id(0,0,0)],"inverted curvature makes wrong pressure");
            auto inconsistent=k;
            for(std::size_t i=0;i<g.n();++i)
                if(i%static_cast<std::size_t>(n)<static_cast<std::size_t>(n/2)) for(auto& f:inconsistent) f[i]*=1.1;
            auto current=project(g,rho,aufprall::capillary::predictor(g,rho,alpha,initial,inconsistent,sigma,dt),dt);
            req(velocity(current.flux)>1e-8,"nonbalanced force must create motion");
            auto no=project(g,rho,aufprall::capillary::predictor(g,rho,alpha,initial,k,0,dt),dt);
            req(velocity(no.flux)==0&&maxabs(no.p)==0,"disabled capillarity");
            auto bad=alpha;bad[0]=1.01;
            bool rejected=false;
            try{(void)aufprall::capillary::predictor(g,rho,bad,initial,k,sigma,dt);}
            catch(const std::invalid_argument&){rejected=true;}
            req(rejected,"invalid alpha");
            std::cout<<"negative controls: inverted pressure; nonbalanced max_u_face="
                     <<velocity(current.flux)<<"\n";
        }
    }
    std::cout<<"Capillary manufactured controls "<<count<<" checks passed\n";
    return 0;
}
