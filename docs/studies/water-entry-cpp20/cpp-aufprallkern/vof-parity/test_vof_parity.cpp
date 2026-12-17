#include "../phase_transport.hpp"
#include "../plic.hpp"
#include <algorithm>
#include <iomanip>
#include <iostream>

namespace {
constexpr int N=32, M=256, Q=16, SHIFT=3;
constexpr double ra=1.204/998.2, rw=1., tol=1e-12;
constexpr int mod(int a,int n){return ((a%n)+n)%n;}
// Independent exact integer oracle: count occupied sixteenths of a unit cell.
// Mirror the interval itself for negative velocity; do not mirror the output.
double exact_alpha(int j,int t,int dir){
    const int first = dir>0 ? 5*Q+t*SHIFT : (N-13)*Q-t*SHIFT;
    int occupied=0;
    for(int k=0;k<Q;++k) occupied += mod(j*Q+k-first,N*Q)<8*Q;
    return occupied/double(Q);
}
void require(bool ok,const char* why){if(!ok) throw std::runtime_error(why);}
double density(double a){return ra+(rw-ra)*a;}
void run(int dir){
    using aufprall::Cell; using aufprall::Face;
    const double velocity=dir*.25, cfl=dir*SHIFT/double(Q);
    const int probe=dir>0 ? 18 : N-1-18;
    const std::vector<double> volume(N,1.);
    std::vector<Cell> cells;
    for(int j=0;j<N;++j){
        const double a=exact_alpha(j,0,dir);
        cells.push_back(Cell{1.,a,{density(a)*velocity,0.,0.}});
    }
    int first=0;
    for(int t=1;t<=M;++t){
        std::vector<Face> faces;
        for(int j=0;j<N;++j){
            const int right=mod(j+1,N), donor=dir>0?j:right;
            const double a=cells[donor].water;
            double normal=1.;
            if(a>0 && a<1){
                const auto l=cells[mod(donor-1,N)].water;
                const auto r=cells[mod(donor+1,N)].water;
                require((l==0 && r==1)||(l==1 && r==0),"mixed donor needs pure opposite neighbors");
                normal=l==1 ? 1. : -1.;
            }
            const double f=aufprall::plic::donor_flux({normal,0.,0.},a,0,cfl);
            faces.push_back(Face{static_cast<std::size_t>(j),static_cast<std::size_t>(right),cfl,f,{velocity,0.,0.}});
        }
        cells=aufprall::step(cells,volume,faces,rw,ra,tol);
        double total=0., p=0.;
        for(int j=0;j<N;++j){
            const auto& c=cells[j];
            const double a=exact_alpha(j,t,dir), f=faces[j].liquid;
            require(c.water>=0 && c.water<=1,"VOF boundedness");
            require(c.water==a,"native alpha differs from exact integer oracle");
            require(std::abs(c.momentum[0]-density(a)*velocity)<1e-14,"native local momentum error");
            require(c.momentum[1]==0 && c.momentum[2]==0,"spurious transverse momentum");
            total+=c.water;
            p+=c.momentum[0];
            const double fm=rw*f+ra*(cfl-f);
            std::cout<<dir<<','<<t<<','<<j<<','<<c.water<<','<<density(c.water)<<','
                     <<c.momentum[0]<<','<<f<<','<<fm<<'\n';
        }
        require(total==8.,"native water volume not conserved");
        require(std::abs(p-velocity*(8.+24.*ra))<1e-13,"native global momentum error");
        if(!first && cells[probe].water>=.5) first=t;
    }
    require(first==30,"50% arrival time must be step 30");
}
}
int main(){
    std::cout<<std::setprecision(17)<<"direction,step,cell,alpha,mass,momentum,liquid_flux,mass_flux\n";
    run(1); run(-1);
}
