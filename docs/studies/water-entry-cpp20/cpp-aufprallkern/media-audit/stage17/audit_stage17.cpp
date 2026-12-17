#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

struct Codes { std::size_t user_data{}; std::vector<std::uint32_t> gop; };
Codes metadata(const std::string& path){
    std::ifstream f(path,std::ios::binary); if(!f)throw std::runtime_error("cannot open source media");
    std::uint32_t prefix=0xffffffffu,payload=0;
    int todo=0;
    Codes c;std::array<char,65536> buf{};
    while(f){f.read(buf.data(),static_cast<std::streamsize>(buf.size()));for(std::streamsize j=0;j<f.gcount();++j){
        auto b=static_cast<unsigned char>(buf[static_cast<std::size_t>(j)]);
        if(todo){payload=(payload<<8)|b;if(--todo==0)c.gop.push_back(payload>>7);}
        prefix=(prefix<<8)|b;
        if(prefix==0x000001b2u)++c.user_data;
        if(prefix==0x000001b8u){ if(todo)throw std::runtime_error("truncated GOP payload");todo=4;payload=0;}
    }}
    if(!f.eof()||todo)throw std::runtime_error("incomplete media scan");
    return c;
}
std::string code(std::uint32_t v){
    if(!((v>>12)&1))throw std::runtime_error("invalid GOP marker bit");
    std::ostringstream s;
    s<<std::setfill('0')<<std::setw(2)<<((v>>19)&31)<<':'<<std::setw(2)<<((v>>13)&63)
     <<':'<<std::setw(2)<<((v>>6)&63)<<(((v>>24)&1)?';':':')<<std::setw(2)<<(v&63);
    return s.str();
}
struct Sample{int n; long double y;};
std::vector<Sample> read_samples(const std::string& path){
    std::ifstream f(path);if(!f)throw std::runtime_error("cannot open measurement CSV");
    std::string row,field;std::getline(f,row);
    if(!row.starts_with("frame,playback_s,bottom_y_px,"))throw std::runtime_error("unexpected CSV header");
    std::vector<Sample> s;
    while(std::getline(f,row)){std::istringstream r(row);std::getline(r,field,',');int n=std::stoi(field);
      std::getline(r,field,',');std::getline(r,field,',');s.push_back({n,std::stold(field)});}
    return s;
}
using Real=long double;
using Affine=std::pair<Real,Real>; // intercept, slope vs q
std::pair<Real,Real> bound_q(const std::vector<Sample>& in,int first,int last,Real eps){
    std::vector<Real>x,y;
    for(auto [n,v]:in) if(n>=first&&n<=last){ x.push_back((2.L*n-first-last)/(last-first));y.push_back(v);}
    if(x.size()<3)throw std::runtime_error("insufficient samples for curvature");
    std::vector<Affine> lower{{0,2}},upper; // b>=2q for nondecreasing trajectory on [-1,1].
    for(std::size_t i=0;i<x.size();++i)for(std::size_t j=i+1;j<x.size();++j){
      const Real d=x[j]-x[i];if(!(d>0))throw std::runtime_error("nonmonotonic sample indices");
      const Real dy=y[j]-y[i],s=-(x[j]+x[i]);
      lower.emplace_back((dy-2*eps)/d,s);upper.emplace_back((dy+2*eps)/d,s);
    }
    Real lo=0,hi=std::numeric_limits<Real>::infinity();
    for(auto [a,b]:lower)for(auto [c,d]:upper){
      const Real m=b-d,r=c-a;
      if(m>0)hi=std::min(hi,r/m);else if(m<0)lo=std::max(lo,r/m);
      else if(r<-1e-15L)return {1,0};
    }
    return {lo,hi};
}
constexpr Real scale=35.L/.0572L,g=9.80665L;
Real ms(Real q,int n0,int n1){return 2000*std::sqrt(2*q/(g*scale))/(n1-n0);}
Real min_eps(const std::vector<Sample>& s,int a,int b,Real ms_per_encoded){
    const Real dt=ms_per_encoded/1000;
    const Real q=g*scale/2*std::pow(dt*(b-a)/2,2);
    Real l=0,h=4;
    for(int i=0;i<60;++i){const Real m=(l+h)/2;
      const auto [lo,hi]=bound_q(s,a,b,m);
      if(q>=lo && q<=hi) h=m; else l=m;
    }return h;
}
int main(int argc,char**argv){
    if(argc!=4){std::cerr<<"usage: audit-stage17 Cornell.mpg Cornell.m2v silhouette.csv\n";return 2;}
    auto a=metadata(argv[1]),b=metadata(argv[2]);
    if(a.user_data || b.user_data || a.gop.size()!=360 || a.gop!=b.gop ||
       code(a.gop[119])!="00:00:59;15" || code(a.gop[120])!="00:01:00;02")
        throw std::runtime_error("changed authenticated MPEG metadata expectation");
    std::cout<<"MPEG user-data startcodes: "<<a.user_data<<" / "<<b.user_data
     <<"; identical GOP entries: "<<a.gop.size()<<"; first: "<<code(a.gop.front())
     <<"; minute rollover: "<<code(a.gop[119])<<" to "<<code(a.gop[120])<<"; last: "<<code(a.gop.back())<<"\n";
    auto s=read_samples(argv[3]);
    std::cout<<"window_start,window_end,epsilon_px,conditional_step_lower_ms,conditional_step_upper_ms\n";
    std::cout<<std::fixed<<std::setprecision(6);
    for(auto [x,y]:{std::pair{1020,1051},{1024,1051},{1033,1051},{1040,1051},{1043,1052}}){
      for(Real eps:{.5L,.75L,1.L,1.5L}){
       auto [lo,hi]=bound_q(s,x,y,eps);
       std::cout<<x<<','<<y<<','<<eps<<',';
       if(lo>hi+1e-14L)std::cout<<"infeasible";
       else std::cout<<ms(lo,x,y)<<','<<ms(hi,x,y);
       std::cout<<'\n';
      }
    }
    auto [qlo,qhi]=bound_q(s,1033,1051,1);
    if(qlo>0 || ms(qhi,1033,1051)<2.72L || ms(qhi,1033,1051)>2.73L)
        throw std::runtime_error("nominal non-identifiability witness moved");
    std::cout<<"minimax_required_px_at_n1033_1051 for 1.020 and 1.250 ms: "
             <<min_eps(s,1033,1051,1.020L)<<','<<min_eps(s,1033,1051,1.250L)<<"\n";
    std::cout<<"HOLD physical timing: gravitational-only witness conditional and has no positive lower bound; editorial GOP is not a camera timecode.\n";
}
