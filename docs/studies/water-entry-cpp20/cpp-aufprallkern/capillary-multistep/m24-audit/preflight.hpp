#pragma once
#include "sharp.hpp"
namespace audit {
// Protect M23's isolated-drop scope. A connected, axis-convex resolved core
// is necessary, not sufficient to rule out unresolved thin films.
inline void check_core(const Grid& g,const Field& a) {
    std::vector<unsigned char> mark(a.size(),0);
    std::vector<std::size_t> bag;
    std::size_t count=0;
    for(std::size_t i=0;i<a.size();++i) if(a[i]>.5){
        if(!count){bag.push_back(i);mark[i]=1;}
        ++count;
    }
    for(std::size_t k=0;k<bag.size();++k) for(int d=0;d<3;++d) for(int s:{-1,1}){
        const auto j=g.neighbor(bag[k],d,s);
        if(!mark[j] && a[j]>.5) {mark[j]=1;bag.push_back(j);}
    }
    if(!count || count!=bag.size()) throw std::domain_error("expected one connected liquid core");
    for(int d=0;d<3;++d) for(int j=0;j<g.nx;++j) for(int k=0;k<g.nx;++k) {
        std::array<int,3> q{}; q[(d+1)%3]=j; q[(d+2)%3]=k;
        bool seen=false,after=false;
        for(int i=0;i<g.nx;++i) {
            q[d]=i;
            if(a[g.id(q[0],q[1],q[2])]>.5) {
                if(after || i==0 || i==g.nx-1) throw std::domain_error("unexpected second core or seam");
                seen=true;
            } else if(seen) after=true;
        }
    }
}
}
