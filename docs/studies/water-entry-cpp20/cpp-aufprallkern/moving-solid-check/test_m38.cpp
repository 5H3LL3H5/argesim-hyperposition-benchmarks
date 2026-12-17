#include "moving_solid.hpp"
#include <numbers>
#include <array>
#include <iomanip>
#include <iostream>
using cp2::moving::Vec;
using cp2::moving::magnitude;
static constexpr double dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static constexpr std::array<Vec,3> basis{{{1,0,0},{0,1,0},{0,0,1}}};
static Vec node(int j,int n,double azimuth_shift){
    const double z=1.-2.*(j+.5)/n;
    const auto r=std::sqrt(1.-z*z);
    const auto t=std::numbers::pi_v<double>*(3.-std::sqrt(5.))*(j+azimuth_shift);
    return {r*std::cos(t),r*std::sin(t),z};
}
// Dimensionless free-space Stokeslet; 1/(8 pi mu) absorbed into unknowns.
static Vec kernel(Vec d,Vec force){
    const auto r=magnitude(d);
    if(!(r>0.))throw std::invalid_argument("singular field evaluation");
    const auto e=d*(1./r);
    return (force+e*dot(e,force))*(1./r);
}
static std::vector<double> solve(std::vector<double> a,std::vector<double> b){
    const auto n=b.size();
    for(std::size_t k=0;k<n;++k){
        std::size_t p=k;
        for(std::size_t j=k+1;j<n;++j)if(std::abs(a[j*n+k])>std::abs(a[p*n+k]))p=j;
        if(std::abs(a[p*n+k])<1e-12)throw std::runtime_error("unresolved collocation pivot");
        for(std::size_t j=k;j<n;++j)std::swap(a[k*n+j],a[p*n+j]);
        std::swap(b[k],b[p]);
        for(std::size_t i=k+1;i<n;++i){
            const auto v=a[i*n+k]/a[k*n+k];
            for(std::size_t j=k+1;j<n;++j)a[i*n+j]-=v*a[k*n+j];
            b[i]-=v*b[k];
        }
    }
    for(std::size_t i=n;i-->0;){
        for(std::size_t j=i+1;j<n;++j)b[i]-=a[i*n+j]*b[j];
        b[i]/=a[i*n+i];
    }
    return b;
}
struct Field {
    Vec far;
    std::vector<Vec> source,weights;
    Vec at(Vec x)const{
        auto u=far;
        for(std::size_t i=0;i<source.size();++i)u=u+kernel(x-source[i],weights[i]);
        return u;
    }
};
static Field fit(int n,Vec far,Vec solid,bool omit_slip){
    const auto size=static_cast<std::size_t>(3*n);
    Field f{far,{},{}};
    std::vector<Vec> points;
    for(int i=0;i<n;++i){points.push_back(node(i,n,0));f.source.push_back(points.back()*.35);}
    std::vector<double> a(size*size),b(size);
    for(int i=0;i<n;++i){
        const auto normal=points[i];
        const auto target=omit_slip?normal*dot(solid-far,normal):solid-far;
        for(int k=0;k<3;++k)b[3*i+k]=dot(basis[k],target);
        for(int j=0;j<n;++j)for(int c=0;c<3;++c){
            const auto col=kernel(normal-f.source[j],basis[c]);
            for(int k=0;k<3;++k)a[(3*i+k)*size+3*j+c]=dot(col,basis[k]);
        }
    }
    const auto x=solve(std::move(a),std::move(b));
    for(int j=0;j<n;++j)f.weights.push_back({x[3*j],x[3*j+1],x[3*j+2]});
    return f;
}
static Vec analytic(Vec point,Vec infinity,Vec moving){
    const auto r=magnitude(point),i=1./r;
    const auto normal=point*i,rel=infinity-moving;
    return moving+rel*(1.-.75*i-.25*i*i*i)+normal*(dot(rel,normal)*(-.75*i+.75*i*i*i));
}
struct Stats {double max_n{},max_t{},rms_n{},rms_t{},off_surface{};};
static Stats measure(const Field& f,Vec moving){
    Stats s{};
    constexpr int n=251;
    for(int j=0;j<n;++j){
        const auto p=node(j,n,.463),sample=f.at(p)-moving;
        const double normal=dot(sample,p),t=magnitude(sample-p*normal);
        s.max_n=std::max(s.max_n,std::abs(normal));s.rms_n+=normal*normal/n;
        s.max_t=std::max(s.max_t,t);s.rms_t+=t*t/n;
        s.off_surface=std::max(s.off_surface,magnitude(f.at(p*1.5)-analytic(p*1.5,f.far,moving)));
    }
    s.rms_n=std::sqrt(s.rms_n);s.rms_t=std::sqrt(s.rms_t);
    return s;
}
int main()try{
    constexpr double characteristic_velocity=1e-4;
    std::cout<<std::setprecision(9);
    for(bool moving:{false,true}){
        const auto ub=moving?Vec{1.,-.25,.5}:Vec{};
        const auto far=moving?Vec{}:Vec{1.,-.25,.5};
        double previous=10.,previous_exterior=10.;
        for(int n:{32,64,112}){
            const auto s=measure(fit(n,far,ub,false),ub);
            if(!(s.max_n+s.max_t<previous&&s.off_surface<previous_exterior))
                throw std::runtime_error("boundary or analytic exterior comparison did not converge");
            previous=s.max_n+s.max_t;previous_exterior=s.off_surface;
            std::cout<<"moving="<<moving<<" nodes="<<n<<" unit=m/s max_normal="
                     <<s.max_n*characteristic_velocity<<" rms_normal="<<s.rms_n*characteristic_velocity
                     <<" max_tangential="<<s.max_t*characteristic_velocity<<" rms_tangential="
                     <<s.rms_t*characteristic_velocity<<" max_exterior="
                     <<s.off_surface*characteristic_velocity<<'\n';
        }
        const auto negative=measure(fit(64,far,ub,true),ub);
        if(previous>2e-4||previous_exterior>2e-5||negative.max_t<.2)
            throw std::runtime_error("no-slip tolerance or tangential negative control failed");
        std::cout<<"moving="<<moving<<" normal_only_negative max_tangential="<<negative.max_t*characteristic_velocity<<" m/s\n";
    }
    std::cout<<"M38 PASS: two separately solved exterior Stokes fields; 251 off-collocation wall samples each\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
