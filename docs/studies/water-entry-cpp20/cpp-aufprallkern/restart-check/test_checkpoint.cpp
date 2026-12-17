#include "shear_checkpoint.hpp"
#include <iostream>
#include <sstream>
using namespace aufprall::checkpoint;
int main() try {
    constexpr double dt=1./32.,rw=998.2,ra=1.204;constexpr U profile=114020;
    const Grid g(16);
    std::vector<State> orig(g.count());std::vector<double> c(g.count());
    for(std::size_t i=0;i<orig.size();++i){
        const auto q=g.coord(i);const auto a=q[0]>=3&&q[0]<8?1.:0.;
        const auto u=q[1]<8?.125:-.1875;
        orig[i]={a,{u*(rw*a+ra*(1-a)),0.,0.}};
        c[i]=u*g.n*dt;
    }
    const auto run=[&](auto s,U start,U finish){for(;start<finish;++start)s=aufprall::row_shear::sweep(g,s,c,rw,ra);return s;};
    const auto uninterrupted=run(orig,0,50);
    std::ostringstream file(std::ios::binary);
    emit(file,g,{23,profile,dt,run(orig,0,23)});
    const auto bytes=file.str();
    auto receive=[&](std::string const& b,U wanted){
        std::istringstream read(b,std::ios::binary);
        return load(read,g,wanted,dt);
    };
    const auto r=receive(bytes,profile);
    auto resumed=run(r.s,r.step,50);
    if(r.step!=23)throw std::runtime_error("resume step lost");
    std::size_t found=0;
    for(std::size_t i=0;i<resumed.size();++i){
        const auto same=[](double a,double b){return std::bit_cast<U>(a)==std::bit_cast<U>(b);};
        if(!same(resumed[i].a,uninterrupted[i].a))++found;
        for(int d=0;d<3;++d)if(!same(resumed[i].p[d],uninterrupted[i].p[d]))++found;
    }
    if(found)throw std::runtime_error("resumed results not bit equal");
    auto rejects=[&](auto const& x,U p){try{(void)receive(x,p);}catch(const std::runtime_error&){return true;}return false;};
    auto broken=bytes;broken[250]^=1;
    if(!rejects(broken,profile)||!rejects(bytes.substr(0,bytes.size()-1),profile)||
       !rejects(bytes+"!",profile)||!rejects(bytes,profile+1))
        throw std::runtime_error("checkpoint accepted corrupt or wrong case");
    std::cout<<"PASS: restart byte-state bit exact, "<<resumed.size()*4
             <<" scalars; wrong profile, corrupt, truncated, appended bytes rejected. "
             <<"Shear reference only, unqualified for coupled impact.\n";
    return 0;
} catch(std::exception const& e){std::cerr<<e.what()<<'\n';return 1;}
