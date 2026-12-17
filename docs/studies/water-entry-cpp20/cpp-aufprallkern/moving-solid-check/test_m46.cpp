#define main m38_reference_main
#include "test_m38.cpp"
#undef main

namespace {
constexpr double mass=.17,R=.0286,mu=.2;
constexpr Vec v0{2.e-4,-1.e-4,5.e-5};
constexpr Vec ufar{5.e-5,1.25e-4,-8.e-5};
constexpr double C=6.*std::numbers::pi_v<double>*mu*R;
struct Mobility {
    std::array<Vec,3> force_column{};
    Mobility(){
        for(unsigned j=0;j<3;++j){
            const auto response=fit(112,{},basis[j],false);
            Vec sum{};
            for(const auto w:response.weights)sum=sum+w;
            // Each mathematical source contributes its actual integrated
            // reaction to the far field; sphere reaction is its opposite.
            force_column[j]=sum*(-8.*std::numbers::pi_v<double>*mu*R);
        }
    }
    Vec body_force(Vec v,Vec far)const{
        const auto relative=v-far;
        return force_column[0]*relative.x+force_column[1]*relative.y+force_column[2]*relative.z;
    }
};
}
int main()try{
    const Mobility sf;
    for(unsigned j=0;j<3;++j)if(magnitude(sf.force_column[j]+basis[j]*C)/C>3.e-4)
        throw std::runtime_error("computed steady field has wrong mobility");
    const double tau=mass/C,t_end=2.*tau;
    double prev=10.;
    for(int steps:{8,16,32}){
        const auto dt=t_end/steps;
        Vec x{},v=v0,fluid_impulse{};
        double residual=0.;
        for(int i=0;i<steps;++i){
            const auto mid=v+sf.body_force(v,ufar)*(.5*dt/mass);
            const auto J=sf.body_force(mid,ufar)*dt;
            v=v+J*(1./mass);
            x=x+mid*dt;
            fluid_impulse=fluid_impulse-J;
            residual=std::max(residual,magnitude((v-v0)*mass+fluid_impulse));
        }
        const auto exactv=ufar+(v0-ufar)*std::exp(-t_end/tau);
        const auto exactx=ufar*t_end+(v0-ufar)*(tau*(-std::expm1(-t_end/tau)));
        const auto ev=magnitude(v-exactv)/magnitude(v0-ufar);
        const auto ex=magnitude(x-exactx)/(tau*magnitude(v0-ufar));
        if(ev+ex>=prev||residual>1e-17)throw std::runtime_error("free-body integration or reaction mismatch");
        prev=ev+ex;
        std::cout<<"steps="<<steps<<" dt_s="<<dt<<" normalized_velocity_error="<<ev
                 <<" normalized_position_error="<<ex<<" reaction_residual_Ns="<<residual<<'\n';
    }
    const auto equilibrium=sf.body_force(ufar,ufar);
    if(prev>7.e-4||magnitude(equilibrium)>1e-18||dot(sf.body_force(v0,ufar),v0-ufar)>=0.)
        throw std::runtime_error("quasi-steady comparison or drag direction failed");
    std::cout<<"M46 PASS: free translation in computed quasi-steady Stokes bath, analytic velocity/displacement and fluid impulse control\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
