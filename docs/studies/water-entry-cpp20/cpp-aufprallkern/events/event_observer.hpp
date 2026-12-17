#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <optional>
#include <span>
#include <stdexcept>
#include <vector>

namespace impact_events {

// Contiguous z,y,x order, x is the fastest index; x,y horizontal and z vertical.
struct Grid { std::size_t nz, ny, nx; };
using Mask = std::span<const std::uint8_t>; // explicitly binary: 0 or 1
struct Snapshot {
    double t_s, gap_m;
    bool upper_to_vent, upper_to_lower, cavity_resolved;
    std::optional<double> min_component_section_m2;
};
struct ObservationOptions {
    std::span<const std::size_t> levels;
    double dx_m;
    double alpha = 0.5;
    std::size_t min_component_cells = 8;
};
struct Bracket { double lower_s, upper_s; };
struct ContactCandidate { Bracket bracket; double linear_estimate_s; };
struct ConnectivityCandidate { Bracket bracket; double confirmed_s; };
struct Events {
    std::optional<ContactCandidate> contact;
    // These are topology candidates, not physically certified seals:
    std::optional<ConnectivityCandidate> upper_to_vent_loss;
    std::optional<ConnectivityCandidate> upper_to_lower_loss;
};

inline std::size_t checked_multiply(std::size_t a, std::size_t b) {
    if (a == 0 || b == 0 || a > std::numeric_limits<std::size_t>::max()/b)
        throw std::invalid_argument("grid dimensions must be nonzero and fit size_t");
    return a*b;
}

inline Snapshot observe(Grid g, double t_s, double gap_m, std::span<const double> water,
                        Mask solid, Mask upper, Mask lower, Mask vents,
                        ObservationOptions opt) {
    const auto plane = checked_multiply(g.ny,g.nx);
    const auto cells = checked_multiply(g.nz,plane);
    if (water.size()!=cells || solid.size()!=cells || upper.size()!=cells ||
        lower.size()!=cells || vents.size()!=cells)
        throw std::invalid_argument("all fields must have matching z,y,x grid size");
    const double cell_area=opt.dx_m*opt.dx_m;
    if (!std::isfinite(t_s) || !std::isfinite(gap_m) || !std::isfinite(opt.dx_m) ||
        opt.dx_m<=0. || !std::isfinite(cell_area) || cell_area<=0. ||
        !std::isfinite(cell_area*static_cast<double>(plane)) ||
        !(opt.alpha>0. && opt.alpha<1.) || opt.min_component_cells==0 || opt.levels.empty())
        throw std::invalid_argument("invalid observation time, gap, spacing, threshold or sampling");
    for (auto z : opt.levels)
        if (z>=g.nz) throw std::invalid_argument("sampling level outside grid");

    constexpr std::uint8_t Up=1, Down=2, Outer=4;
    constexpr auto unseen=std::numeric_limits<std::size_t>::max();
    std::vector<std::size_t> labels(cells,0);
    for (std::size_t i=0; i<cells; ++i) {
        if (!(water[i]>=0. && water[i]<=1.))
            throw std::invalid_argument("invalid water fraction");
        if (solid[i]>1 || upper[i]>1 || lower[i]>1 || vents[i]>1)
            throw std::invalid_argument("masks must contain only zero and one");
        if (upper[i]+lower[i]+vents[i]>1)
            throw std::invalid_argument("upper/lower/vent masks must be disjoint");
        if (water[i]<opt.alpha && solid[i]==0) labels[i]=unseen;
    }

    std::vector<std::size_t> frontier;
    std::vector<std::uint8_t> component_bits{0}; // zero is non-gas
    bool up_exists=false, down_exists=false, up_down=false, up_vent=false;
    for (std::size_t seed=0; seed<cells; ++seed) {
        if (labels[seed]!=unseen) continue;
        const auto id=component_bits.size();
        frontier.clear();
        const auto append = [&](std::size_t j) {
            if (labels[j]==unseen) { labels[j]=id; frontier.push_back(j); }
        };
        append(seed);
        std::uint8_t probes=0;
        for (std::size_t k=0; k<frontier.size(); ++k) {
            const auto i=frontier[k];
            if (upper[i]) probes|=Up;
            if (lower[i]) probes|=Down;
            if (vents[i]) probes|=Outer;
            const auto x=i%g.nx, y=(i%plane)/g.nx, z=i/plane;
            if (x!=0) append(i-1);
            if (x+1<g.nx) append(i+1);
            if (y!=0) append(i-g.nx);
            if (y+1<g.ny) append(i+g.nx);
            if (z!=0) append(i-plane);
            if (z+1<g.nz) append(i+plane);
        }
        if (frontier.size()<opt.min_component_cells) probes=0;
        component_bits.push_back(probes);
        up_exists|=(probes&Up)!=0;
        down_exists|=(probes&Down)!=0;
        up_down|=(probes&(Up|Down))==(Up|Down);
        up_vent|=(probes&(Up|Outer))==(Up|Outer);
    }

    std::optional<double> area;
    if (up_down) {
        std::size_t min_count=plane;
        for (auto z : opt.levels) {
            std::size_t count=0;
            const auto begin=z*plane;
            for(std::size_t i=begin;i<begin+plane;++i) {
                const auto bits=component_bits[labels[i]];
                if ((bits&(Up|Down))==(Up|Down)) ++count;
            }
            min_count=std::min(min_count,count);
        }
        area=static_cast<double>(min_count)*cell_area;
    }
    return {t_s,gap_m,up_vent,up_down,up_exists && down_exists,area};
}

inline Events infer(std::span<const Snapshot> series, std::size_t sustain=2) {
    if (series.empty() || sustain==0) throw std::invalid_argument("empty series or zero sustain");
    for (std::size_t i=0;i<series.size();++i) {
        const auto& s=series[i];
        if (!std::isfinite(s.t_s) || !std::isfinite(s.gap_m) ||
            (s.min_component_section_m2 && (!std::isfinite(*s.min_component_section_m2) ||
             *s.min_component_section_m2<0.)) || (i && !(s.t_s>series[i-1].t_s)))
            throw std::invalid_argument("invalid observation or non-increasing time");
    }
    Events out;
    std::size_t impact_index=series.size();
    for (std::size_t i=1;i<series.size();++i) {
        const auto& a=series[i-1]; const auto& b=series[i];
        if (a.gap_m>0. && b.gap_m<=0.) {
            // Normalize before subtraction to avoid overflow for opposite extreme gaps.
            const double scale=std::max(a.gap_m,-b.gap_m);
            const double p=a.gap_m/scale;
            out.contact=ContactCandidate{{a.t_s,b.t_s},std::lerp(a.t_s,b.t_s,p/(p-b.gap_m/scale))};
            impact_index=i;
            break;
        }
    }
    if (!out.contact) return out;
    const auto connection_loss = [&](bool Snapshot::*connected)->std::optional<ConnectivityCandidate> {
        std::optional<std::size_t> last_connected;
        for(std::size_t i=impact_index;i<series.size();++i) {
            const auto& s=series[i];
            if (s.cavity_resolved && s.*connected) { last_connected=i; continue; }
            if (!last_connected || sustain>series.size()-i) continue;
            bool durable=true;
            for(std::size_t j=0;j<sustain;++j)
                if (!series[i+j].cavity_resolved || series[i+j].*connected) { durable=false; break; }
            if (durable) return ConnectivityCandidate{{series[*last_connected].t_s,s.t_s},
                                                      series[i+sustain-1].t_s};
        }
        return {};
    };
    out.upper_to_vent_loss=connection_loss(&Snapshot::upper_to_vent);
    out.upper_to_lower_loss=connection_loss(&Snapshot::upper_to_lower);
    return out;
}

} // namespace impact_events
