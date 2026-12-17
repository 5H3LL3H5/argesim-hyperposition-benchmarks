#include "height.hpp"

#include <algorithm>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numbers>
#include <numeric>
#include <vector>

using wall_height::Row;
constexpr double pi=std::numbers::pi_v<double>;
template<class F> std::array<Row,2> heights(int n, int q, double y0,double xleft,F surface){
    const double h=1./n;
    std::array<Row,2> out{};
    for(int j=0;j<2;++j)for(int i=0;i<5;++i){
        std::vector<long double> a(n);
        for(int p=0;p<q;++p)for(int r=0;r<q;++r){
            double y=y0+((i-2)-.5+(p+.5)/q)*h, z=(j+(r+.5)/q)*h;
            double x=surface(y,z);
            if(!(x>xleft+h&&x<xleft+1-h))
                throw std::runtime_error("graph exits qualified column");
            for(int k=0;k<n;++k)
                a[k]+=std::clamp((x-xleft)/h-k,0.,1.);
        }
        // Reject columns that do not start inside liquid and end in gas.
        if(a.front()!=q*q||a.back()!=0)throw std::runtime_error("incomplete column");
        for(int k=1;k<n;++k)if(a[k]>a[k-1])throw std::runtime_error("nonmonotone column");
        out[j][i]=static_cast<double>(std::accumulate(a.begin(),a.end(),0.L)*h/(q*q))+xleft;
    }
    return out;
}
int main(){
    std::cout<<std::setprecision(12);
    std::cout<<"theta_deg,n,y0,plane_curvature,plane_bad_angle_curvature,cap_curvature,exact,abs_error,wall_normal_z\n";
    for(double theta:{68.,120.})for(double y0:{0.,.20}){
        double worst=1.;
        for(int n:{32,64,128}){
            const double cos=std::cos(theta*pi/180.), plane_y=.31;
            const double plane_z=-cos/std::sqrt(1.-cos*cos)*std::hypot(1.,plane_y);
            auto ph=heights(n,8,y0,0.,[&](double y,double z){return .5+plane_y*y+plane_z*z;});
            auto flat=wall_height::evaluate(ph[0],ph[1],1./n,cos);
            auto bad=wall_height::evaluate(ph[0],ph[1],1./n,-cos);
            const double R=.42,zc=-R*cos;
            auto ch=heights(n,8,y0,0.,[&](double y,double z){
                double rad=R*R-y*y-(z-zc)*(z-zc);
                if(rad<=0.)throw std::runtime_error("column crosses graph singularity");
                return std::sqrt(rad);
            });
            auto cap=wall_height::evaluate(ch[0],ch[1],1./n,cos);
            double exact=2/R,e=std::abs(cap.curvature-exact);
            if(std::abs(flat.curvature)>1e-10||std::abs(bad.curvature)<1.||
               std::abs(cap.normal_wall_z-cos)>2e-14||e>=worst)
                {std::cerr<<theta<<" "<<n<<" "<<y0<<" "<<flat.curvature<<" "<<bad.curvature<<" "<<e<<" "<<worst<<" "<<cap.normal_wall_z-cos<<"\n";
                throw std::runtime_error("wall consistency");}
            worst=e;
            std::cout<<theta<<','<<n<<','<<y0<<','<<flat.curvature<<','<<bad.curvature<<','
                     <<cap.curvature<<','<<exact<<','<<e<<','<<cap.normal_wall_z<<'\n';
        }
        if(worst>.12)throw std::runtime_error("finest cap tolerance");
    }
    bool rejected=false;
    Row invalid{},valid{};
    invalid[3]=std::numeric_limits<double>::quiet_NaN();
    try{(void)wall_height::evaluate(invalid,valid,.05,.4);}
    catch(const std::invalid_argument&){rejected=true;}
    if(!rejected)throw std::runtime_error("missing stencil accepted");
}
