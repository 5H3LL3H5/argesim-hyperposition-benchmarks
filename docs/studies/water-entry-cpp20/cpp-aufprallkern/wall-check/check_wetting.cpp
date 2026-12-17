#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numbers>
#include <stdexcept>
namespace wall_wetting {
using Vec = std::array<double,3>;
double dot(Vec a, Vec b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
Vec unit(Vec a){const double z=std::hypot(a[0],a[1],a[2]); if(!std::isfinite(z)||z<=0.) throw std::invalid_argument("invalid vector"); for(auto& d:a)d/=z; return a;}
// Wall normal points from solid into fluid; interface normal from water to air.
// Angle is measured through the liquid. A reliable tangent is required.
Vec oriented_normal(Vec wall, Vec guess, double theta){
  constexpr double pi=std::numbers::pi_v<double>;
  if(!std::isfinite(theta)||!(theta>0.&&theta<pi)) throw std::invalid_argument("invalid contact angle");
  const Vec w=unit(wall),g=unit(guess); Vec t{};
  const double p=dot(w,g); for(unsigned j=0;j<3;++j)t[j]=g[j]-p*w[j];
  if(std::hypot(t[0],t[1],t[2])<1e-12)throw std::invalid_argument("undefined contact-line orientation");
  t=unit(t); Vec n{}; for(unsigned j=0;j<3;++j)n[j]=std::sin(theta)*t[j]+std::cos(theta)*w[j];
  return n;
}
}
int main(){using namespace wall_wetting; constexpr double pi=std::numbers::pi_v<double>; const Vec w{0.,0.,1.};
  const auto req=[](bool pass,const char* why){if(!pass)throw std::runtime_error(why);};
  std::cout<<std::setprecision(15);
  for(double degrees:{68.,120.}){
    const double theta=degrees*pi/180.,r=.2,s=std::sin(theta),c=std::cos(theta),a=r*s,h=r*(1.-c),zc=-r*c;
    const double volume=pi*h*h*(r-h/3.);
    const auto area=[&](double z){return pi*(r*r-(z-zc)*(z-zc));};
    const double dz=h/64.;double integral=area(0.)+area(h);
    for(int i=1;i<64;++i)integral+=(i%2?4.:2.)*area(i*dz);
    req(std::abs(integral*dz/3.-volume)<2e-15,"cap quadrature");
    req(std::abs(std::hypot(a,zc)-r)<2e-15,"contact point on sphere");
    const auto energy=[&](double angle,double y){const double q=std::cos(angle),rr=std::cbrt(3*volume/(pi*(1-q)*(1-q)*(2+q)));return pi*rr*rr*(2*(1-q)-y*(1-q*q));};
    for(int d=5;d<=175;++d)if(d!=int(degrees))req(energy(d*pi/180.,c)>energy(theta,c),"Young fixed-volume energy minimum");
    req(energy(pi-theta,-c)<energy(theta,-c),"wrong Young sign should prefer complementary angle");
    for(double az:{0.,.765,2.4}){
      const Vec radial{std::cos(az),std::sin(az),0.};
      const Vec analytic{s*radial[0],s*radial[1],c};
      const Vec n=oriented_normal(w,{radial[0],radial[1],.22},theta);
      req(std::abs(dot(n,analytic)-1.)<2e-15,"analytic cap normal");
      req(std::abs(dot(n,w)-c)<2e-15,"angle through water");
      req(dot(n,radial)>0.,"radial wet-to-dry direction");
      const Vec wrong=oriented_normal({0.,0.,-1.},radial,theta);
      req(std::abs(dot(wrong,w)+c)<2e-15&&std::abs(dot(wrong,w)-c)>.5,"reversed wall must not pass angle");
    }
    std::cout<<degrees<<"deg: a="<<a<<", H="<<h<<", V="<<volume<<", wetting_energy_per_area_div_sigma="<<-c<<'\n';
  }
  auto reject=[&](Vec w0,Vec n0,double theta){bool failed=false;try{(void)oriented_normal(w0,n0,theta);}catch(const std::invalid_argument&){failed=true;}req(failed,"invalid boundary data was accepted");};
  const double nan=std::numeric_limits<double>::quiet_NaN(),inf=std::numeric_limits<double>::infinity();
  reject(w,{0.,0.,1.},1.);reject({0.,0.,0.},{1.,0.,0.},1.);reject(w,{nan,0.,0.},1.);reject(w,{1.,0.,0.},inf);reject(w,{1.,0.,0.},0.);reject(w,{1.,0.,0.},pi);
  std::cout<<"PASS: geometric wall normal and cap volume, 340 fixed-volume competitor shapes and reversed Young-energy sign; no equilibrium simulation.\n";
  return 0;
}
