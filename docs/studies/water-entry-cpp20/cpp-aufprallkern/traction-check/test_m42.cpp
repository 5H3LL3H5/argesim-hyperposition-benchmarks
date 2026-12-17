#define main m38_reference_main
#include "../moving-solid-check/test_m38.cpp"
#undef main
#include "sphere_traction.hpp"

namespace {
using Tr=cp2::traction::Vec;
using Gr=std::array<::Vec,3>; // one column per derivative
Gr gradient(const Field& f,::Vec x){
    Gr grad{};
    for(std::size_t k=0;k<f.source.size();++k) {
        const auto d=x-f.source[k],F=f.weights[k];
        const double r=magnitude(d);
        const auto e=d*(1./r);
        const double eF=dot(e,F);
        for(unsigned j=0;j<3;++j) {
            const double ej=dot(e,basis[j]),Fj=dot(F,basis[j]);
            grad[j]=grad[j]+(F*(-ej)+basis[j]*eF+e*(Fj-3.*eF*ej))*(1./(r*r));
        }
    }
    return grad;
}
double field_pressure(const Field& f,::Vec x){
    double p=0.;
    for(std::size_t k=0;k<f.source.size();++k){
        const auto d=x-f.source[k];
        const double r=magnitude(d);
        p+=2.*dot(f.weights[k],d)/(r*r*r);
    }
    return p;
}
cp2::traction::Stress stress(const Field& f,Tr x,double mu,double scale,double radius){
    const ::Vec pt{x.x/radius,x.y/radius,x.z/radius};
    const auto g=gradient(f,pt);
    const double factor=mu*scale/radius;
    cp2::traction::Stress out;
    out.pressure=factor*field_pressure(f,pt);
    for(unsigned i=0;i<3;++i){
        std::array<double,3> row{};
        for(unsigned j=0;j<3;++j)row[j]=factor*(dot(basis[i],g[j])+dot(basis[j],g[i]));
        out.viscous[i]={row[0],row[1],row[2]};
    }
    return out;
}
}
int main()try{
    constexpr double R=.0286,mu=.2,U=1e-4,base=std::numbers::pi_v<double>*mu*R*U;
    double previous=10.;
    for(int n:{32,64,112}){
        const auto field=fit(n,{1,0,0},{},false);
        const auto result=cp2::traction::integrate(Tr{},R,64,128,Tr{},.01,
            [&](Tr a,Tr){return stress(field,a,mu,U,R);});
        const auto f=result.viscous.force,p=result.pressure.force;
        const double d=cp2::traction::norm(f-Tr{4.*base,0,0})/(4.*base);
        const double dp=cp2::traction::norm(p-Tr{2.*base,0,0})/(2.*base);
        const double total=cp2::traction::norm(f+p-Tr{6.*base,0,0})/(6.*base);
        if(d+dp>=previous)throw std::runtime_error("traction error did not improve");
        previous=d+dp;
        std::cout<<"nodes="<<n<<" pressure_N="<<p.x<<" viscous_N="<<f.x<<" errors="
                 <<dp<<","<<d<<" total_relative_error="<<total<<'\n';
        if(n==112){
            const auto x=::Vec{.25,.875,1.};constexpr double h=1e-5;
            const auto grad=gradient(field,x);
            double diff=0.;
            for(unsigned j=0;j<3;++j){
                const auto fd=(field.at(x+basis[j]*h)-field.at(x-basis[j]*h))*(.5/h);
                diff=std::max(diff,magnitude(fd-grad[j]));
            }
            if(d>.003||dp>.003||total>.003||diff>1.e-9||dp+total>=.3)
                throw std::runtime_error("independent force/gradient envelope");
            if(cp2::traction::norm(f-Tr{6.*base,0,0})/(6.*base)<.25)
                throw std::runtime_error("pressure omission unnoticed");
            std::cout<<"gradient FD discrepancy="<<diff<<" (dimensionless); omitted pressure rejected\n";
        }
    }
    std::cout<<"M42 PASS: separately resolved Stokes pressure and shear traction from computed field\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
