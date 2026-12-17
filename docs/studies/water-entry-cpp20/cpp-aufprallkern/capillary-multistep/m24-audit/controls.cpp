#include "preflight.hpp"
#include <iomanip>
using namespace audit;

static void require(bool ok,const char* why) { if(!ok) throw std::runtime_error(why); }
static long double total(const Field& f,bool gas) {
    long double m=0;
    for(auto x:f) m+=gas ? 1.L-x : x;
    return m;
}
int main() try {
    constexpr int n=16;
    const Grid g{n,n,n,1./n};
    const aufprall::deformation::Grid box(n);
    std::cout<<std::setprecision(12);
    for(int d=0;d<3;++d) for(int s:{-1,1}) {
        auto slab=[&](double shift) {
            Field f(g.n());
            for(std::size_t i=0;i<g.n();++i) {
                const double x=box.coord(i)[d];
                f[i]=std::max(0.,std::min(x+1.,10.75+shift)-std::max(x,5.25+shift));
            }
            return f;
        };
        auto a=slab(0);
        std::vector<aufprall::deformation::State> low(g.n());
        for(std::size_t i=0;i<g.n();++i) low[i].a=a[i];
        double err=0.,diff=0.;
        for(int k=0;k<16;++k) {
            Faces c{Field(g.n()),Field(g.n()),Field(g.n())};
            std::ranges::fill(c[d],(k<8?1.:-1.)*s*.25);
            const auto exact=slab(s*.25*(k<8?k+1:15-k));
            a=sharp(g,a,c).alpha;
            low=aufprall::deformation::update(box,low,c,998.2,1.204);
            for(std::size_t i=0;i<a.size();++i) {
                err=std::max(err,std::abs(a[i]-exact[i]));
                diff=std::max(diff,std::abs(low[i].a-exact[i]));
            }
            for(bool gas:{false,true}) require(std::abs(total(a,gas)-total(exact,gas))<1e-10,"mass");
        }
        require(err<1e-12 && diff>.1,"sharp translated slab or diffusive control");
        std::cout<<"axis="<<d<<" sign="<<s<<" L_inf_PLIC="<<err<<" L_inf_upwind="<<diff<<'\n';
    }
    // Multiaxial solenoidal shear with opposing signs and stagnant rows.
    Field a(g.n());
    Faces c{Field(g.n()),Field(g.n()),Field(g.n())};
    for(std::size_t i=0;i<a.size();++i) {
        const auto [x,y,z]=box.coord(i);
        a[i]=std::clamp(8.125-x+.125*y-.125*z,0.,1.); // initial planar test shape
        c[0][i]=(y-8)/32.; c[1][i]=(z-8)/32.; c[2][i]=(x-8)/32.;
    }
    const auto f=sharp(g,a,c);
    require(f.mixed>0 && f.limited>0 && f.max_gcl==0 && f.max_out>.5 && f.alpha!=a,"multiaxial shear");
    for(bool gas:{false,true}) require(std::abs(total(f.alpha,gas)-total(a,gas))<1.e-10,"shear mass");
    auto reject=[&](const Faces& bad) {
        try{ (void)sharp(g,a,bad); }catch(const std::domain_error&){return;}
        throw std::runtime_error("bad local flux accepted");
    };
    auto bad=c;
    bad[2][19]+=2*limit;
    reject(bad);
    for(auto& d:bad) std::ranges::fill(d,.375);
    reject(bad);
    std::cout<<"shear_maxout="<<f.max_out<<" donor_limited="<<f.limited
             <<" two phase budgets checked; GCL-only and outflow-only faults caught\n";
    Field ambiguous(g.n(),.5);
    bool caught=false;
    try{(void)sharp(g,ambiguous,c);}catch(const DonorFailure&){caught=true;}
    require(caught,"flat mixed field accepted");
    Field tiny(g.n(),0x1p-55);
    const auto kept=sharp(g,tiny,c);
    require(kept.alpha==tiny && kept.donor_mean>0,"tiny homogeneous donor changed");
    Field core(g.n());
    core[g.id(4,4,4)]=1.;
    check_core(g,core);
    core[g.id(7,7,7)]=1.;
    caught=false;
    try{check_core(g,core);}catch(const std::domain_error&){caught=true;}
    require(caught,"diagonal secondary core not rejected");
    // A sub-threshold carrier defect need not be exactly conservative.
    // Quantify the difference between complement and direct water updates.
    Faces eps{Field(g.n()),Field(g.n()),Field(g.n())};
    eps[0][g.id(4,4,4)]=limit/2;
    const auto test=sharp(g,core,eps);
    const auto loss=total(test.alpha,false)-total(core,false);
    require(loss==limit/2,"expected measured GCL-dependent defect");
    std::cout<<"flat mixed field and diagonal second core rejected. Tiny field unchanged."
             <<" GCL witness cell volumes="<<loss<<'\n';
    for(int x:{-1,1}) for(int y:{-1,1}) for(int z:{-1,1}) for(bool reverse:{false,true}) {
        const auto corner=directional_moment([&](int i,int j,int k) {
            const double v=(x==i && y==j && z==k)?.25:0x1p-46;
            return reverse?1.-v:v;
        });
        require(corner.has_value(),"corner orientation missing");
        const auto dir=*corner;
        const double alignment=(x*dir[0]+y*dir[1]+z*dir[2])/std::sqrt(3.);
        require(std::abs(alignment-(reverse?1.:-1.))<1e-14,"wrong orientation");
    }
    require(!directional_moment([](int,int,int){return .5;}),"flat stencil accepted");
    require(!directional_moment([](int i,int j,int k){return (i==j && j==k && i!=0)?.25:1e-14;}),
            "opposing corners accepted");
    std::cout<<"PASS directional moment: 16 oriented and two ambiguous controls\n";
    std::cout<<"PASS sharp transport controls\n";
    return 0;
} catch(const std::exception& e){ std::cerr<<e.what()<<'\n'; return 1; }
