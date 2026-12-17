#include <array>
#include <algorithm>
#include <queue>
#include <set>
#include <cmath>
#include <iostream>
#include <stdexcept>

using Cell=std::array<int,3>;
struct Measurement{unsigned components{};double water_m3{},air_m3{},area_m2{};};
static Measurement observe(int r,bool bridge,bool conserve){
    const int nx=8*r,ny=6*r,nz=6*r;
    std::set<Cell> liquid,todo;
    // Exact polycube data: the two removed neck cells are redistributed
    // as one exterior attachment to each lobe, or omitted in the negative.
    for(int z=0;z<nz;++z)for(int y=0;y<ny;++y)for(int x=0;x<nx;++x) {
        const int X=x/r,Y=y/r,Z=z/r;
        const bool block=((X==1||X==2)||(X==5||X==6))&&(Y==2||Y==3)&&(Z==2||Z==3);
        const bool add=(Y==2&&Z==2)&&(bridge?(X==3||X==4):conserve&&(X==0||X==7));
        if(block||add)liquid.insert({x,y,z});
    }
    todo=liquid;
    unsigned face_count=0,components=0;
    for(const auto& seed:liquid){
        for(unsigned j=0;j<3;++j)for(int sign:{-1,1}){
            auto next=seed;next[j]+=sign;
            if(!liquid.contains(next))++face_count;
        }
    }
    while(!todo.empty()){
        std::queue<Cell> q;q.push(*todo.begin());todo.erase(todo.begin());
        ++components;
        while(!q.empty()){
            const auto v=q.front();q.pop();
            for(unsigned j=0;j<3;++j)for(int sign:{-1,1}){
                auto next=v;next[j]+=sign;
                if(todo.erase(next))q.push(next);
            }
        }
    }
    constexpr double coarse=.02;
    const auto h=coarse/r;
    const auto vol=liquid.size()*h*h*h;
    return {components,vol,nx*ny*nz*h*h*h-vol,face_count*h*h};
}
int main()try{
    constexpr double h=.02,v=h*h*h,a=h*h;
    for(int r:{1,2,4,8}){
        const auto connected=observe(r,true,true);
        const auto split=observe(r,false,true);
        const auto deletion=observe(r,false,false);
        if(connected.components!=1||split.components!=2||deletion.components!=2||
           std::abs(connected.water_m3-18*v)>1e-14||
           std::abs(split.water_m3-connected.water_m3)>1e-14||
           std::abs(split.air_m3-connected.air_m3)>1e-14||
           std::abs(connected.area_m2-54*a)>1e-14||
           std::abs(split.area_m2-56*a)>1e-14||
           std::abs(deletion.water_m3-split.water_m3+2*v)>1e-14)
            throw std::runtime_error("analytic topology/area/volume balance failed");
        std::cout<<"refine="<<r<<" liquid_m3="<<split.water_m3<<" air_m3="<<split.air_m3
                 <<" area_before_m2="<<connected.area_m2<<" area_after_m2="<<split.area_m2
                 <<" same_component_count_wrong_volume="<<deletion.water_m3<<'\n';
    }
    std::cout<<"M29 PASS: manufactured neck removal on four grids; conserved phase volume and independently measured surface area\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
