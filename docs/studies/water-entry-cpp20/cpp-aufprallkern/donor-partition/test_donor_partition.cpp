#include "donor_partition.hpp"
#include <iostream>
#include <limits>
#include <random>
#include <string>

using namespace aufprall::donor_partition;
namespace {
int checked=0;
constexpr double tol=8e-14;
void close(double actual,double expected,const char* label){
    ++checked;
    if(!(std::abs(actual-expected)<=tol))
        throw std::runtime_error(std::string(label)+": failed numeric comparison");
}
void close(Volume a,Volume b,const char* label){
    close(a.carrier,b.carrier,label); close(a.liquid,b.liquid,label); close(a.gas,b.gas,label);
}
void nonnegative(Volume a){
    ++checked;
    if(std::min({a.carrier,a.liquid,a.gas}) < -tol) throw std::runtime_error("negative measure");
    close(a.liquid+a.gas,a.carrier,"phase sum");
}
void check_ledger(const Ledger& q,const Widths& w){
    Volume assigned, removed, requested, by_count, overlap, excess;
    for(unsigned i=0;i<6;++i){
        close(q.face_requested[i].carrier,w[i],"face carrier width");
        Volume part=q.face_assigned[i]; part+=q.face_removed[i];
        close(q.face_requested[i],part,"face assignment plus removal");
        nonnegative(q.face_requested[i]); nonnegative(q.face_assigned[i]); nonnegative(q.face_removed[i]);
        assigned+=q.face_assigned[i]; removed+=q.face_removed[i]; requested+=q.face_requested[i];
    }
    for(unsigned i=0;i<=6;++i){
        by_count+=q.multiplicity[i];
        if(i>1){
            overlap+=q.multiplicity[i];
            for(unsigned k=1;k<i;++k) excess+=q.multiplicity[i];
        }
    }
    Volume split=q.united; split+=q.outside;
    close(split,q.available,"union plus outside");
    close(by_count,q.available,"distribution of multiplicity");
    close(q.multiplicity[0],q.outside,"uncovered exactly multiplicity zero");
    close(assigned,q.united,"disjoint assignment closes union");
    close(requested,q.requested,"raw face sum");
    close(overlap,q.multiply_requested,"overlap histogram");
    close(excess,q.excess,"weighted overlap histogram");
    close(removed,q.excess,"removal ledger");
    close(requested-assigned,q.excess,"request minus union");
    close(q.sum_face_cfl,q.requested.carrier,"sum outgoing CFL");
    nonnegative(q.available-q.united);
}
template<class F> void reject(F f){
    ++checked;
    try{f();}catch(const std::invalid_argument&){return;}
    throw std::runtime_error("invalid input accepted");
}
void complement(Volume a,Volume b){
    close(a,{b.carrier,b.gas,b.liquid},"complement preserves carrier and swaps phases");
}
}
int main(){
    const aufprall::plic::Plane half{{1.,0.,0.},.5};
    const Widths corner{.4,0.,.5,0.,.25,0.};
    const Priority reverse{5,4,3,2,1,0};
    const auto q=partition(half,corner,coordinate_order);
    const auto r=partition(half,corner,reverse);
    check_ledger(q,corner);
    check_ledger(r,corner);
    close(q.available,{1.,.5,.5},"whole half-filled donor");
    close(q.requested,{1.15,.775,.375},"raw corner requests");
    close(q.united,{.775,.4625,.3125},"union via independent complement product");
    close(q.multiplicity[3],{.05,.05,0.},"triple intersection entirely water");
    close(q.multiplicity[2],{.275,.2125,.0625},"exactly two covering faces");
    close(q.excess,{.375,.3125,.0625},"duplicate phase volume");
    close(q.over_availability,{.15,.275,0.},"raw gas availability not breached");
    close(q.face_assigned[0],{.4,.4,0.},"x first");
    close(q.face_assigned[2],{.3,.05,.25},"y after x");
    close(q.face_assigned[4],{.075,.0125,.0625},"z last");
    close(r.face_assigned[4],{.25,.125,.125},"z first");
    close(r.face_assigned[2],{.375,.1875,.1875},"y after z");
    close(r.face_assigned[0],{.15,.15,0.},"x last");
    close(q.united,r.united,"union independent of priority");

    const Widths opposing{.7,.7,0.,0.,0.,0.};
    const auto o=partition(half,opposing,coordinate_order);
    check_ledger(o,opposing);
    close(o.united,{1.,.5,.5},"opposing widths cover cell");
    close(o.multiplicity[2],{.4,.2,.2},"opposing faces overlap");
    close(o.face_assigned[0],{.7,.5,.2},"negative x first");
    close(o.face_assigned[1],{.3,0.,.3},"positive x gets residue");

    const Widths below_one{.25,0.,.25,0.,0.,0.};
    const auto b=partition(half,below_one,coordinate_order);
    check_ledger(b,below_one);
    close(b.over_availability,{},"aggregate carrier and both requests fit");
    close(b.excess,{.0625,.0625,0.},"sum CFL below one does not prevent overlap");
    check_ledger(partition(half,{},coordinate_order),{});
    const Widths tiled{.5,.5,0.,0.,0.,0.};
    const auto c=partition(half,tiled,coordinate_order);
    check_ledger(c,tiled);
    close(c.excess,{},"opposite adjacent sweeps do not overlap");
    const Widths all{1.,1.,1.,1.,1.,1.};
    const auto a=partition(half,all,coordinate_order);
    check_ledger(a,all);
    close(a.multiplicity[6],{1.,.5,.5},"all six unit requests coincide");
    close(a.excess,{5.,2.5,2.5},"sixfold multiplicity excess");
    auto bad=corner;
    for(double value:{-.01,1.01,std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity()}){
        bad[1]=value;
        reject([&]{(void)partition(half,bad,coordinate_order);});
    }
    reject([&]{(void)partition(half,corner,{0,0,2,3,4,5});});
    reject([&]{(void)partition(half,corner,{0,1,2,3,4,6});});
    reject([&]{(void)partition({{0.,0.,0.},.5},{},coordinate_order);});
    reject([&]{(void)partition({{1.,0.,0.},std::numeric_limits<double>::infinity()},corner,coordinate_order);});

    // Deterministic off-axis and mixed-sign geometry, across arbitrary priority permutations.
    std::mt19937 rng(62403);
    for(unsigned n=0;n<64;++n){
        Widths w{};
        for(auto& width:w) width=(rng()%33)/32.;
        const double cut=(rng()%65)/32.-.875;
        const aufprall::plic::Plane p{{.75,-.5,.25},cut}, inverse{{-.75,.5,-.25},-cut};
        auto priority=coordinate_order;
        std::shuffle(priority.begin(),priority.end(),rng);
        const auto x=partition(p,w,priority), y=partition(inverse,w,priority);
        check_ledger(x,w);
        check_ledger(y,w);
        complement(x.available,y.available);
        complement(x.requested,y.requested);
        complement(x.united,y.united);
        complement(x.excess,y.excess);
        complement(x.over_availability,y.over_availability);
        for(unsigned j=0;j<6;++j) complement(x.face_assigned[j],y.face_assigned[j]);
    }
    std::cout<<"PASS "<<checked<<" checks; corner union, opposing faces, sixfold overlap, complement and bad input\n";
    return 0;
}
