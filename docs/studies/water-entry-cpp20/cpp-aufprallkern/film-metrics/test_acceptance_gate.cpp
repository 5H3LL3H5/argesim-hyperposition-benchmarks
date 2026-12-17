#include <array>
#include <cmath>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {
enum class PhaseEvidence {missing,synthetic,physical};
struct Fit {
    std::string_view case_id;
    PhaseEvidence fields;
    bool independent_real_clock,side_registered,top_registered,physical_step_audit;
    std::array<std::optional<double>,4> metrics;
    bool independent_review;
    std::optional<bool> large_air_cavity;
};
using Limits=std::array<std::optional<double>,4>;
std::vector<std::string_view> inspect(const std::array<Fit,2>& cases,const Limits& limits){
    std::vector<std::string_view> failures;
    if(cases[0].case_id!="B-I"||cases[1].case_id!="B-II")failures.push_back("both distinct cases required");
    for(std::size_t i=0;i<cases.size();++i){
        const auto& x=cases[i];
        if(x.fields!=PhaseEvidence::physical)failures.push_back("physical simulated fields missing");
        if(!x.independent_real_clock)failures.push_back("absolute original time mapping is absent");
        if(!x.side_registered||!x.top_registered)failures.push_back("both calibrated views required");
        if(!x.physical_step_audit)failures.push_back("physically audited simulation required");
        if(!x.independent_review)failures.push_back("independent film and metric evidence required");
        if(!x.large_air_cavity|| *x.large_air_cavity!=(i==1))failures.push_back("qualitative cavity contrast not verified");
        for(std::size_t k=0;k<limits.size();++k) {
            if(!limits[k]||!std::isfinite(*limits[k])||*limits[k]<0)failures.push_back("missing or invalid predefined limit");
            else if(!x.metrics[k]||!std::isfinite(*x.metrics[k])||*x.metrics[k]<0||*x.metrics[k]>*limits[k])
                failures.push_back("missing or invalid comparative metric");
        }
    }
    return failures;
}
}
int main() try {
    constexpr Fit a{"B-I",PhaseEvidence::missing,false,false,false,false,{},false,std::nullopt};
    constexpr Fit b{"B-II",PhaseEvidence::missing,false,false,false,false,{},false,std::nullopt};
    if(inspect({a,b},{}).empty())throw std::runtime_error("real study incorrectly qualified");
    // Synthetic gate-input controls for rejection behavior, not physical results.
    constexpr Fit at{"B-I",PhaseEvidence::physical,true,true,true,true,{.01,.02,.03,.004},true,false};
    constexpr Fit bt{"B-II",PhaseEvidence::physical,true,true,true,true,{.01,.02,.03,.004},true,true};
    constexpr Limits limits{.02,.04,.05,.01};
    if(!inspect({at,bt},limits).empty())throw std::runtime_error("passing fixture rejected");
    auto x=at;x.fields=PhaseEvidence::synthetic;
    if(inspect({x,bt},limits).empty())throw std::runtime_error("synthetic render accepted");
    x=at;x.top_registered=false;
    if(inspect({x,bt},limits).empty())throw std::runtime_error("one view accepted");
    x=at;x.metrics[3]=std::nullopt;
    if(inspect({x,bt},limits).empty())throw std::runtime_error("missing metric accepted");
    x=at;x.large_air_cavity=true;
    if(inspect({x,bt},limits).empty())throw std::runtime_error("wrong cavity contrast accepted");
    x=at;x.metrics[0]=.2;
    if(inspect({x,bt},limits).empty())throw std::runtime_error("out-of-tolerance result accepted");
    if(inspect({at,at},limits).empty())throw std::runtime_error("duplicate case accepted");
    std::cout<<"PASS: evidence policy and 8 gate checks. Actual public-film validation remains HOLD. No real thresholds or matches claimed.\n";
    return 0;
} catch(std::exception const& e){std::cerr<<e.what()<<'\n';return 1;}
