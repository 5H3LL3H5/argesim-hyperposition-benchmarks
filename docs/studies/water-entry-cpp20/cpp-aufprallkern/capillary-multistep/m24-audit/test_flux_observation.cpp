#include "sharp.hpp"
#include <cstring>
#include <iostream>
static void check(bool b,const char* s){if(!b)throw std::runtime_error(s);}
int main(){
    const Grid g{16,16,16,1./16};
    Field a(g.n());
    for(int z=0;z<g.nz;++z)for(int y=0;y<g.ny;++y)for(int x=0;x<g.nx;++x){
        const double r=std::hypot(x-7.25,y-7.5,z-7.75);
        a[g.id(x,y,z)]=std::clamp(4.5-r,0.,1.);
    }
    std::size_t cuts=0,altered=0;
    for(int mask=0;mask<8;++mask){
        Faces c{Field(g.n()),Field(g.n()),Field(g.n())};
        for(int d=0;d<3;++d)std::fill(c[d].begin(),c[d].end(),(mask&(1<<d))?.2:-.2);
        audit::FluxObservation flux;
        auto plain=audit::sharp(g,a,c),measured=audit::sharp(g,a,c,false,&flux);
        check(std::memcmp(plain.alpha.data(),measured.alpha.data(),a.size()*sizeof(double))==0,"audit changed alpha");
        check(plain.limited==measured.limited&&plain.max_gcl==measured.max_gcl&&
              plain.mixed==measured.mixed&&plain.fallback==measured.fallback,"audit changed diagnostics");
        check(flux.size()==a.size(),"lost record");
        cuts+=measured.limited;
        for(std::size_t i=0;i<a.size();++i){
            long double dv=0,dc=0;
            for(int d=0;d<3;++d){
                const auto& f=flux[i][d];
                const auto& pre=flux[g.neighbor(i,d,-1)][d];
                check(f.carrier==c[d][i],"carrier sign or owner");
                check(f.carrier>0?(f.raw_water>=0&&f.accepted_water>=0):
                                  (f.raw_water<=0&&f.accepted_water<=0),"phase sign");
                altered+=f.accepted_water!=f.raw_water;
                dv+=f.accepted_water-pre.accepted_water;
                dc+=f.carrier-pre.carrier;
            }
            const auto update=(a[i]>.5?dc:0.L)-dv;
            check(std::abs((static_cast<long double>(measured.alpha[i])-a[i])-update)<2e-16L,"field/flux closure");
        }
    }
    check(cuts>0&&altered>0,"did not exercise limiter");
    audit::FluxObservation preserved(1);
    preserved.front()[0].carrier=42;
    Faces c{Field(g.n()),Field(g.n()),Field(g.n())};
    c[0][31]=.1; // Partial sweep cannot satisfy periodic carrier continuity.
    bool failed=false;
    try{(void)audit::sharp(g,a,c,false,&preserved);}catch(const std::domain_error&){failed=true;}
    check(failed&&preserved.size()==1&&preserved.front()[0].carrier==42,"rejected step published an observation");
    std::cout<<"eight signed combinations; limited_donors="<<cuts<<" amended_face_fluxes="<<altered
             <<"; identical observed alpha and independent cell balance; rejected step leaves output untouched\n";
}
