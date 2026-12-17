#define AUDIT_NO_MAIN
#include "inspect.cpp"
#include "preflight.hpp"

namespace {
constexpr double rw=998.2,ra=1.204,R=.20,sigma=.0728;
Field ellipsoid(const Grid& g,double e,int q){
    const double r_z=R*(1.+e),r_x=R/std::sqrt(1.+e);
    Field f(g.n());
    for(int k=0;k<g.nz;++k)for(int j=0;j<g.ny;++j)for(int i=0;i<g.nx;++i){
        long double piece=0.;
        for(int v=0;v<q;++v)for(int u=0;u<q;++u){
            const auto x=((i+(u+.5)/q)*g.dx-.493)/r_x;
            const auto y=((j+(v+.5)/q)*g.dx-.481)/r_x;
            const auto v2=1.-x*x-y*y;
            if(v2<=0.)continue;
            const auto hi=.517+r_z*std::sqrt(v2),lo=.517-r_z*std::sqrt(v2);
            const auto a=k*g.dx,b=a+g.dx;
            if(lo<=a&&hi>=b)piece+=1.L;
            else if(hi>a&&lo<b)piece+=(std::min(b,hi)-std::max(a,lo))/g.dx;
        }
        const auto value=piece/(q*q);
        if(value<0.||value>1.)throw std::runtime_error("invalid ellipsoid start without clipping");
        f[g.id(i,j,k)]=static_cast<double>(value);
    }
    return f;
}
double q2(const Grid& g,const Field& a){
    long double s=0.,r=0.;
    for(std::size_t i=0;i<a.size();++i){
        const auto x=((i%g.nx)+.5)*g.dx-.493,y=((i/g.nx%g.ny)+.5)*g.dx-.481,
                   z=((i/(g.nx*g.ny))+.5)*g.dx-.517;
        s+=a[i]*(2*z*z-x*x-y*y);
        r+=a[i]*(z*z+x*x+y*y);
    }
    if(!(r>0.))throw std::runtime_error("undefined quadrupole");
    return static_cast<double>(s/r);
}
struct Stats {
    long double m{},gas{},moment{},water_pressure{},air_pressure{};
    std::size_t nw{},na{};
};
Stats sample(const Grid& g,const Field& a,const Field* p=nullptr) {
    Stats s{};
    for(std::size_t i=0;i<g.n();++i) {
        const double x=((i%g.nx)+.5)*g.dx-.493,y=((i/g.nx%g.ny)+.5)*g.dx-.481,
                     z=((i/(g.nx*g.ny))+.5)*g.dx-.517;
        const double rr=x*x+y*y+z*z;
        if(!(a[i]>=0 && a[i]<=1)) throw std::domain_error("invalid fraction");
        s.m+=a[i]; s.gas+=1.L-a[i]; s.moment+=a[i]*rr;
        if(p) {
            if(!std::isfinite((*p)[i])) throw std::domain_error("invalid pressure");
            if(rr<.09*.09 && a[i]>.95) { s.water_pressure+=(*p)[i]; ++s.nw; }
            if(rr>.32*.32 && a[i]<.05) { s.air_pressure+=(*p)[i]; ++s.na; }
        }
    }
    if(!(s.m>0 && s.gas>0)) throw std::domain_error("missing phase");
    s.moment/=s.m;
    const auto dv=g.dx*g.dx*g.dx;
    s.m*=rw*dv; s.gas*=ra*dv;
    return s;
}
int trial(int n,int count,bool corner) {
    const double tau=2*std::numbers::pi_v<double>/std::sqrt(24*sigma/(R*R*R*(3*rw+2*ra))),dt=tau/count;
    const Grid g{n,n,n,1./n};
    auto a=ellipsoid(g,.02,24);
    const auto q0=q2(g,a);
    std::ofstream quadrupole("quadrupole-24-640.csv");
    quadrupole.exceptions(std::ios::badbit|std::ios::failbit);
    quadrupole<<"time_s,q2,normalized,reference"<<std::endl;
    quadrupole<<std::setprecision(17)<<0<<","<<q0<<","<<1<<","<<1<<std::endl;
    const auto ref=sample(g,a);
    Faces u{Field(g.n()),Field(g.n()),Field(g.n())};
    const std::string tag=std::string(corner?"corner-":"trial-")+std::to_string(n)+"-"+std::to_string(count);
    std::ofstream trace(tag+".csv"); trace.exceptions(std::ios::badbit|std::ios::failbit);
    trace<<std::setprecision(17)<<"step,t_pre_s,t_post_s,jump_Pa,err_jump_rel,drift_moment_rel,max_u_m_s,water_kg,air_kg,water_err_rel,air_err_rel,gcl_raw,gcl_used,max_out,pcg_extra,height_sources,extended,omitted_jump,limited_donors,unoriented,minor_max\n";
    double err=0.,speed=0.,worst_gcl=0.,jmin=INFINITY,jmax=-INFINITY;
    long double mw=0.,mg=0.,drift=0.;
    std::size_t extra=0;
    long double ledger_max=0,ledger_sum=0,ledger_abs=0;
    int accepted=0;
    std::string failure;
    std::cout<<std::setprecision(15)<<"N="<<n<<" planned="<<count<<" dt_s="<<dt<<" tau_s="<<tau
             <<" initial_water_kg="<<ref.m<<" initial_air_kg="<<ref.gas<<std::endl;
    try {
        for(int k=0;k<count;++k) {
            check_core(g,a);
            const auto h=height_faces(g,a);
            const auto rho=density(a);
            auto p=project(g,rho,aufprall::capillary::predictor(g,rho,a,u,h.value,sigma,dt),dt);
            const auto raw=max_gcl(g,integrated(p.flux,dt,g.dx));
            int iterations=0;
            if(raw>limit) {
                auto correction=project(g,rho,p.flux,dt);
                iterations=correction.iterations; ++extra;
                p.flux=std::move(correction.flux);
                for(std::size_t i=0;i<a.size();++i)p.p[i]+=correction.p[i];
            }
            const auto before=sample(g,a,&p.p);
            if(!before.nw || !before.na)throw std::runtime_error("unobservable jump");
            const auto jump=static_cast<double>(before.water_pressure/before.nw-before.air_pressure/before.na);
            const auto rel=std::abs(jump/(2*sigma/R)-1);
            double peak=0.;
            for(const auto& f:p.flux)peak=std::max(peak,maxabs(f));
            const auto carrier=integrated(p.flux,dt,g.dx);
            Step t;
            try { t=sharp(g,a,carrier,corner); }
            catch(const DonorFailure& e) {
                local(g,a,carrier,e.cell,-1,k+1,dt,tag+"-donor");
                throw;
            }
            if(t.oriented) std::cout<<"oriented_step="<<k+1<<" donors="<<t.oriented<<'\n';
            // Direct water versus complementary gas representation.
            // Their exact difference on alpha>1/2 is net outward carrier.
            long double correction_cells=0;
            for(std::size_t i=0;i<a.size();++i) if(a[i]>.5)
                for(int d=0;d<3;++d)
                    correction_cells+=static_cast<long double>(carrier[d][i])-carrier[d][g.neighbor(i,d,-1)];
            ledger_max=std::max(ledger_max,std::abs(correction_cells));
            ledger_sum+=correction_cells;
            ledger_abs+=std::abs(correction_cells);
            const auto s=sample(g,t.alpha);
            const auto w=std::abs(s.m/ref.m-1),air=std::abs(s.gas/ref.gas-1),r=std::abs(s.moment/ref.moment-1);
            trace<<k+1<<','<<k*dt<<','<<(k+1)*dt<<','<<jump<<','<<rel<<','<<r<<','<<peak<<','<<s.m<<','<<s.gas
                 <<','<<w<<','<<air<<','<<raw<<','<<t.max_gcl<<','<<t.max_out<<','<<iterations<<','<<h.supported<<','<<h.extended
                 <<','<<h.max_omitted_jump<<','<<t.limited<<','<<t.donor_mean<<','<<t.max_unoriented_minor<<std::endl;
            speed=std::max(speed,peak);err=std::max(err,rel);drift=std::max(drift,r);
            jmin=std::min(jmin,jump);jmax=std::max(jmax,jump);
            mw=std::max(mw,w);mg=std::max(mg,air);worst_gcl=std::max(worst_gcl,t.max_gcl);
            u=std::move(p.flux);a=std::move(t.alpha);++accepted;
            const auto q=q2(g,a);
            quadrupole<<accepted*dt<<","<<q<<","<<q/q0<<","<<std::cos(2*std::numbers::pi_v<double>*accepted/count)<<std::endl;
        }
        check_core(g,a);
        const auto final_height=height_faces(g,a);
        std::cout<<"terminal_height_sources="<<final_height.supported<<'\n';
    } catch(const std::exception& e) {
        failure=e.what();
        std::cout<<"stop="<<failure<<" accepted_before_stop="<<accepted<<'\n';
        if(failure=="uncovered real interfacial face")
            inspect_support(g,a,integrated(u,dt,g.dx),accepted+1,dt,tag+"-stop");
    }
    std::cout<<"GCL contribution in cell volumes: max_abs_step="<<ledger_max
             <<" sum_signed="<<ledger_sum<<" sum_abs_steps="<<ledger_abs<<'\n';
    const bool ok=failure.empty() && accepted==count && err<=.05 && drift<=.001L &&
                  speed<=.05*R/tau && mw<=1e-12 && mg<=1e-12 && worst_gcl<=limit;
    std::cout<<"completed="<<accepted<<" end_s="<<accepted*dt<<" p_min_Pa="<<jmin<<" p_max_Pa="<<jmax
             <<" max_rel_jump_error="<<err<<" max_shape_drift="<<drift<<" max_face_speed_m_s="<<speed
             <<" speed_limit="<<.05*R/tau<<" max_water_relative="<<mw<<" max_air_relative="<<mg
             <<" max_gcl="<<worst_gcl<<" corrections="<<extra<<'\n'
             <<(ok?"internal trial gates satisfied":"HOLD")<<'\n';
    return ok?0:2;
}
}
int main(int argc,char** argv) try {
    const bool corner=argc==4 && std::string(argv[3])=="corner";
    if(argc!=3 && !corner)throw std::invalid_argument("trial N steps [corner]");
    const int n=std::stoi(argv[1]),count=std::stoi(argv[2]);
    if(n!=24 || count!=640)throw std::invalid_argument("outside plan");
    return trial(n,count,corner);
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
