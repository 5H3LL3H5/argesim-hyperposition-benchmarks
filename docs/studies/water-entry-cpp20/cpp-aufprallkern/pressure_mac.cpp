#include "pressure_mac.hpp"
int main(){
    const auto test=[](double density_ratio){
        Grid g{12,10,8,.01};constexpr double dt=.002;
        Field rho(g.n()),exactp(g.n());
        Faces exact{Field(g.n()),Field(g.n()),Field(g.n())};
        for(int z=0;z<g.nz;++z)for(int y=0;y<g.ny;++y)for(int x=0;x<g.nx;++x) {
            const auto i=g.id(x,y,z);
            const double X=2*std::numbers::pi*x/g.nx,Y=2*std::numbers::pi*y/g.ny,Z=2*std::numbers::pi*z/g.nz;
            rho[i]=y<g.ny/2?density_ratio:1.;
            exactp[i]=std::sin(X)*std::cos(Y)+.25*std::cos(Z);
            exact[0][i]=.2*std::sin(Y);
            exact[1][i]=.1*std::cos(Z);
            exact[2][i]=.13*std::cos(X);
        }
        mean0(exactp);
        auto u=exact,gradient=grad_flux(g,mobility(g,rho),exactp);
        for(int q=0;q<3;++q)for(std::size_t i=0;i<g.n();++i)u[q][i]+=dt*gradient[q][i];
        auto res=project(g,rho,u,dt);
        double pe=0.,ue=0.;
        for(std::size_t i=0;i<g.n();++i){
            pe=std::max(pe,std::abs(res.p[i]-exactp[i]));
            for(int q=0;q<3;++q)ue=std::max(ue,std::abs(res.flux[q][i]-exact[q][i]));
        }
        const double before=maxabs(div(g,u)),after=maxabs(div(g,res.flux));
        if(!(before>.01&&after<1.e-8&&pe<1.e-8&&ue<1.e-9))
            throw std::runtime_error("manufactured projection not recovered");
        auto again=project(g,rho,res.flux,dt);
        double idem=0.;
        for(int q=0;q<3;++q)for(std::size_t i=0;i<g.n();++i)idem=std::max(idem,std::abs(again.flux[q][i]-res.flux[q][i]));
        if(idem>1.e-9)throw std::runtime_error("projection not idempotent");
        rho.front()=0;
        bool rejected=false;
        try{(void)project(g,rho,u,dt);}catch(const std::invalid_argument&){rejected=true;}
        if(!rejected)throw std::runtime_error("zero density was accepted");
        std::cout<<"density_ratio="<<density_ratio<<" pressure_iterations="<<res.iterations<<" div_before="<<before
                 <<" div_after="<<after<<" max_p_error="<<pe<<" max_u_error="<<ue<<" second_projection_diff="<<idem<<"\n";
    };
    test(1.0); test(998.2/1.204);
    std::cout<<"PASS: pressure/flux/decomposition, discrete divergence, idempotency, invalid-density control\n";
    return 0;
}
