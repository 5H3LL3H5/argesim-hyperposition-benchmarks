#include "phase_transport.hpp"
#include "pressure_mac.hpp"

int main(){
    using namespace aufprall;
    constexpr double rw=998.2,ra=1.204,tol=1.e-11;
    Grid g{32,4,4,1.}; constexpr double dt=1.;
    const auto overlap=[](double a,double b,double s){
        double v=0.;
        for(int p=-2;p<=2;++p) {
            const double l=4.+s+32.*p;
            v+=std::max(0.,std::min(b,l+8.)-std::max(a,l));
        }
        return v;
    };
    for(int dir:{-1,1}){
        const double C=dir*3./16.;
        std::vector<Cell> cells(g.n());
        std::vector<double> vol(g.n(),1.);
        for(std::size_t i=0;i<g.n();++i){
            const auto x=double(i%g.nx),w=overlap(x,x+1.,0.);
            cells[i]={1.,w,{C*(rw*w+ra*(1.-w)),0.,0.}};
        }
        double max_mass=0.,max_div=0.,max_p=0.,max_u=0.;
        for(int n=0;n<64;++n){
            std::vector<Face> faces;
            faces.reserve(g.n());
            for(std::size_t i=0;i<g.n();++i){
                const double b=double(i%g.nx)+1.;
                const double w=C>0?overlap(b-C,b,C*n):-overlap(b,b-C,C*n);
                faces.push_back({i,g.neighbor(i,0,1),C,w,{C,0.,0.}});
            }
            cells=step(cells,vol,faces,rw,ra,tol);
            Field rho(g.n());
            Faces star{Field(g.n(),0.),Field(g.n(),0.),Field(g.n(),0.)};
            double total=0.;
            for(std::size_t i=0;i<g.n();++i){
                rho[i]=ra+(rw-ra)*cells[i].water;
                total+=cells[i].water;
            }
            for(std::size_t i=0;i<g.n();++i)
                for(int q=0;q<3;++q){
                    const auto j=g.neighbor(i,q,1);
                    star[q][i]=.5*(cells[i].momentum[q]/rho[i]+cells[j].momentum[q]/rho[j]);
                }
            const auto p=project(g,rho,star,dt);
            max_mass=std::max(max_mass,std::abs(total-8.*g.ny*g.nz));
            max_div=std::max(max_div,maxabs(div(g,p.flux)));
            max_p=std::max(max_p,maxabs(p.p));
            for(std::size_t i=0;i<g.n();++i)max_u=std::max(max_u,std::abs(p.flux[0][i]-C));
        }
        if(!(max_mass<tol&&max_div<tol&&max_p<tol&&max_u<tol))
            throw std::runtime_error("coupled uniform translating interface control failed");
        std::cout<<"C="<<C<<" water_volume_error="<<max_mass<<" max_div="<<max_div
                 <<" max_spurious_pressure="<<max_p<<" max_velocity_error="<<max_u<<'\n';
    }
    std::cout<<"PASS: coupled ledger -> density -> MAC projection; exact imposed slab geometry only\n";
    return 0;
}
