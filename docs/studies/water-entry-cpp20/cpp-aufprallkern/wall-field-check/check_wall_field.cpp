#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <numeric>
#include <stdexcept>
#include <vector>
namespace {
constexpr double pi=std::numbers::pi_v<double>;
struct Estimate{double theta,kappa;};
Estimate infer(std::array<double,3> f,double h){
 if(!std::isfinite(h)||h<=0.)throw std::invalid_argument("invalid layer width");
 for(double x:f)if(!std::isfinite(x)||x<0.)throw std::invalid_argument("invalid liquid area");
 const double A=(11*f[0]-7*f[1]+2*f[2])/6.,A1=(-2*f[0]+3*f[1]-f[2])/h,A2=(f[0]-2*f[1]+f[2])/(h*h);
 if(!(A>0.)||!std::isfinite(A))throw std::invalid_argument("no valid footprint");
 const double r=std::sqrt(A/pi),r1=A1/(2*pi*r),r2=A2/(2*pi*r)-r1*r1/r,q=std::hypot(1.,r1);
 const double theta=std::atan2(1.,-r1),k=1./(r*q)-r2/(q*q*q);
 if(!std::isfinite(k)||!std::isfinite(theta))throw std::invalid_argument("invalid reconstruction");
 return {theta,k};
}
std::vector<double> field_layers(int N,double R,double center,double H,bool incorrect_wall_fill=false){
 constexpr int S=16; const double h=.5/N,s=h/S;
 std::vector<double> v(static_cast<std::size_t>(std::ceil(H/h)));
 for(int i=0;i<N*S;++i)for(int j=0;j<N*S;++j){
  const double x=-.25+(i+.5)*s,y=-.25+(j+.5)*s,d=R*R-x*x-y*y;
  if(d<=0.)continue;
  const double b=std::sqrt(d),lo=incorrect_wall_fill?0.:std::max(0.,center-b),hi=std::min(H,center+b);
  if(hi<=lo)continue;
  for(std::size_t k=static_cast<std::size_t>(std::floor(lo/h));k<v.size()&&k*h<hi;++k)
   v[k]+=std::max(0.,std::min((k+1)*h,hi)-std::max(k*h,lo))*s*s;
 }
 return v;
}
double plane_cell(double theta,double h,int side){
 // Virtual geometry ghost below wall, never a physical mass or flux term.
 constexpr int S=64; double f=0.;const double cot=1./std::tan(theta);
 for(int i=0;i<S;++i){const double z=side*h*(i+.5)/S;f+=std::clamp((-z*cot+h)/(2*h),0.,1.)/S;}
 return f;
}
}
int main(){const auto req=[](bool pass,const char* why){if(!pass)throw std::runtime_error(why);};
 constexpr double R=.20,sigma=.0728;
 std::cout<<std::setprecision(12);
 for(double deg:{68.,120.}){
  const double theta=deg*pi/180.,c=std::cos(theta),center=-R*c,H=R*(1-c),exact=pi*H*H*(R-H/3.);
  const double interior=plane_cell(theta,.01,1),ghost=plane_cell(theta,.01,-1),cot=1./std::tan(theta);
  req(std::abs(interior-(.5-cot/4.))<1e-14&&std::abs(ghost-(.5+cot/4.))<1e-14,"ghost planar fraction");
  req(std::abs(plane_cell(pi-theta,.01,-1)-interior)<1e-14&&std::abs(ghost-interior)>.1,"wall orientation negative");
  for(int N:{16,32,64}){
   const double h=.5/N; const auto v=field_layers(N,R,center,H);
   const double V=std::accumulate(v.begin(),v.end(),0.),vr=std::abs(V/exact-1.);
   const auto E=infer({v.at(0)/h,v.at(1)/h,v.at(2)/h},h);
   const double angle=E.theta*180./pi,dp=sigma*E.kappa,pr=std::abs(dp/(sigma*2/R)-1.);
   req(vr<3e-5&&std::abs(angle-deg)<.05&&pr<.002&&dp>0.,"discretized cap envelope");
   std::cout<<"theta="<<deg<<" N="<<N<<" volume_rel="<<vr<<" recovered_deg="<<angle<<" manufactured_jump_pa="<<dp<<" jump_rel="<<pr<<" wall_fluid="<<interior<<" wall_ghost="<<ghost<<'\n';
  }
  if(deg==120.) {
   auto bad=field_layers(64,R,center,H,true);
   const auto excess=std::accumulate(bad.begin(),bad.end(),0.)/exact-1.;
   req(excess>.03&&excess<.04,"overhang must not be filled to wall");
   std::cout<<"negative: wrong overhang fill excess_volume="<<excess<<'\n';
  }
 }
 bool rejected=false;try{(void)infer({0.,0.,0.},.01);}catch(const std::invalid_argument&){rejected=true;}req(rejected,"empty field must not infer angle");
 std::cout<<"PASS: two cap geometries, three grids per geometry, wall ghost orientation and invalid footprint. No flow/projection solved.\n";
 return 0;
}
