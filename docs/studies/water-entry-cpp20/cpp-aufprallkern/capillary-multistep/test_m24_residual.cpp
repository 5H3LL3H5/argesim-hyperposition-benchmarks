#define main m23_fixture_main
#include "test_m23.cpp"
#undef main
#include <limits>
#include <iomanip>
static double radial_moment(const Grid& g,const Field& a){
    long double m=0.,r=0.;
    for(std::size_t i=0;i<g.n();++i){
        const double x=((i%g.nx)+.5)*g.dx-.493,y=((i/g.nx%g.ny)+.5)*g.dx-.481,z=((i/(g.nx*g.ny))+.5)*g.dx-.517;
        m+=a[i];r+=a[i]*(x*x+y*y+z*z);
    }
    return r/m;
}
static double jump(const Grid& g,const Field& a,const Field& p){
    double water=0.,air=0.;std::size_t nw=0,na=0;
    for(int z=0;z<g.nz;++z)for(int y=0;y<g.ny;++y)for(int x=0;x<g.nx;++x){
        const double X=(x+.5)*g.dx-.493,Y=(y+.5)*g.dx-.481,Z=(z+.5)*g.dx-.517;
        const double r=std::hypot(X,Y,Z);
        const auto i=g.id(x,y,z);
        if(r<.09&&a[i]>.95){water+=p[i];++nw;}
        if(r>.32&&a[i]<.05){air+=p[i];++na;}
    }
    if(!nw||!na)throw std::runtime_error("unobservable bulk pressure");
    return water/nw-air/na;
}
int main(int argc,char** argv){
    int step=0,n=24,count=128;
    try{
        if(argc>1)n=std::stoi(argv[1]);
        if(argc>2)count=std::stoi(argv[2]);
        if(n<24||n>40||count<64||count>1024)throw std::invalid_argument("out of laboratory budget");
        constexpr double rw=998.2,ra=1.204,R=.20,sigma=.0728;
        const double tau=std::sqrt(rw*R*R*R/sigma),dt=tau/count;
        const Grid g{n,n,n,1./n};
        const aufprall::deformation::Grid dg(n);
        auto a=sphere_fill(g,R,24);
        const auto r0=radial_moment(g,a);
        const long double m0=std::accumulate(a.begin(),a.end(),0.L);
        Faces u{Field(g.n()),Field(g.n()),Field(g.n())};
        std::vector<aufprall::deformation::State> s(g.n());
        for(std::size_t i=0;i<a.size();++i)s[i].a=a[i];
        double u_max=0.,j_min=std::numeric_limits<double>::infinity(),j_max=-j_min,r_max=0.,m_max=0.;
        std::cout<<std::setprecision(9)<<"N="<<n<<" steps="<<count<<" tau="<<tau<<" s dt="<<dt<<" s\n"<<std::flush;
        for(step=0;step<count;++step){
            Field rho=a;
            for(auto& d:rho)d=ra+(rw-ra)*d;
            const auto k=height_faces(g,a);
            const auto star=aufprall::capillary::predictor(g,rho,a,u,k.value,sigma,dt);
            auto p=project(g,rho,star,dt);
            const auto before=maxabs(div(g,p.flux))*dt;
            // Keep the original geometric acceptance tolerance. Solve the
            // residual pressure equation only if balance exceeds it.
            if(before>32*0x1p-52){
                auto correction=project(g,rho,p.flux,dt);
                const auto after=maxabs(div(g,correction.flux))*dt;
                if(after>32*0x1p-52||!(after<before))throw std::runtime_error("pressure residual correction failed");
                for(std::size_t ii=0;ii<g.n();++ii) p.p[ii]+=correction.p[ii];
                p.flux=std::move(correction.flux);
                const auto combined=grad_flux(g,mobility(g,rho),p.p);
                double force_res=0.;
                for(unsigned j=0;j<3;++j)for(std::size_t ii=0;ii<g.n();++ii)
                    force_res=std::max(force_res,std::abs(star[j][ii]-dt*combined[j][ii]-p.flux[j][ii]));
                if(force_res>1e-14)throw std::runtime_error("residual pressure was not consistently accumulated");
                std::cout<<"residual_projection="<<step+1<<" old_GCL="<<before<<" new_GCL="<<after
                         <<" PCG="<<correction.iterations<<" velocity_pressure_match="<<force_res<<'\n'<<std::flush;
            }
            const auto pj=jump(g,a,p.p);
            j_min=std::min(j_min,pj);j_max=std::max(j_max,pj);
            for(const auto& f:p.flux)u_max=std::max(u_max,maxabs(f));
            auto flux=p.flux;
            for(auto& f:flux)for(auto& x:f)x*=dt/g.dx;
            double gcl=0.,maxout=0.;
            for(std::size_t ii=0;ii<g.n();++ii){
                double leaving=0.,incoming=0.;
                for(unsigned axis=0;axis<3;++axis)for(int side:{-1,1}){
                    const auto f=side>0?flux[axis][ii]:-flux[axis][g.neighbor(ii,axis,-1)];
                    if(f>=0.)leaving+=f;else incoming-=f;
                }
                gcl=std::max(gcl,std::abs(leaving-incoming));
                maxout=std::max(maxout,leaving);
            }
            if(step==0||gcl>32*0x1p-52||maxout>1.)
                std::cout<<"GCL="<<gcl<<" limit="<<32*0x1p-52<<" max_out="<<maxout
                         <<" projected_div="<<maxabs(div(g,p.flux))<<" 1/s\n"<<std::flush;
            s=aufprall::deformation::update(dg,s,flux,rw,ra);
            for(std::size_t i=0;i<a.size();++i)a[i]=s[i].a;
            r_max=std::max(r_max,std::abs(radial_moment(g,a)/r0-1.));
            m_max=std::max(m_max,static_cast<double>(std::abs(std::accumulate(a.begin(),a.end(),0.L)-m0)/m0));
            u=std::move(p.flux);
            if(step==0||(step+1)%16==0)
                std::cout<<"completed="<<step+1<<" jump_Pa="<<pj<<" exact_Pa="<<2*sigma/R
                         <<" relative_shape_moment_drift_max="<<r_max<<" max_speed_m_s="<<u_max
                         <<" relative_mass_defect="<<m_max<<'\n'<<std::flush;
        }
        std::cout<<"M24 observation completed: min/max jump="<<j_min<<","<<j_max
                 <<" max shape drift="<<r_max<<" passive flow="<<u_max<<'\n';
        return 0;
    } catch(const std::exception& e){std::cerr<<"M24 stopped at attempted step "<<step+1<<": "<<e.what()<<'\n';return 1;}
}
