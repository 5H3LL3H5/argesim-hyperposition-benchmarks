#pragma once
#include "../shear-transport/row_shear.hpp"
#include <bit>
#include <cstdint>
#include <istream>
#include <limits>
#include <ostream>

namespace aufprall::checkpoint {
using periodic_transport::Grid;
using periodic_transport::State;
using U=std::uint64_t;
struct Record {U step,profile;double dt;std::vector<State> s;};
inline constexpr U mark=0x5752455330303031ULL; // Versioned header; serialized little-endian.
inline constexpr U seed=0xcbf29ce484222325ULL, prime=0x100000001b3ULL;
static_assert(sizeof(double)==8&&std::numeric_limits<double>::is_iec559);
inline void write_u(std::ostream& out,U x,U& hash){
    for(unsigned i=0;i<8;++i){
        const auto v=(x>>(8*i))&0xff;
        out.put(static_cast<char>(v));hash=(hash^v)*prime;
    }
    if(!out)throw std::runtime_error("checkpoint write failed");
}
inline U read_u(std::istream& in,U& hash){
    U r=0;
    for(unsigned i=0;i<8;++i){
        const auto ch=in.get();
        if(ch==std::istream::traits_type::eof())throw std::runtime_error("checkpoint truncated");
        const auto v=static_cast<U>(static_cast<unsigned char>(ch));
        r|=v<<(8*i);hash=(hash^v)*prime;
    }
    return r;
}
inline void emit(std::ostream& out,const Grid& g,const Record& r){
    if(r.s.size()!=g.count()||!std::isfinite(r.dt)||r.dt<=0)
        throw std::invalid_argument("invalid checkpoint shape or timestep");
    auto h=seed;
    for(auto x:{mark,static_cast<U>(g.n),r.step,r.profile,std::bit_cast<U>(r.dt)})write_u(out,x,h);
    for(const auto& v:r.s){
        if(!(v.a>=0&&v.a<=1)||!std::ranges::all_of(v.p,[](double w){return std::isfinite(w);}))
            throw std::invalid_argument("invalid checkpoint field");
        write_u(out,std::bit_cast<U>(v.a),h);
        for(double p:v.p)write_u(out,std::bit_cast<U>(p),h);
    }
    auto trailer=seed;write_u(out,h,trailer);
}
inline Record load(std::istream& in,const Grid& g,U profile,double dt){
    auto h=seed;
    if(read_u(in,h)!=mark||read_u(in,h)!=static_cast<U>(g.n))
        throw std::runtime_error("incompatible checkpoint version or mesh");
    Record r{};
    r.step=read_u(in,h);r.profile=read_u(in,h);r.dt=std::bit_cast<double>(read_u(in,h));
    if(r.profile!=profile||r.dt!=dt||!std::isfinite(r.dt)||r.dt<=0)
        throw std::runtime_error("checkpoint case identity or timestep mismatch");
    r.s.resize(g.count());
    for(auto& v:r.s){
        v.a=std::bit_cast<double>(read_u(in,h));
        for(auto& p:v.p)p=std::bit_cast<double>(read_u(in,h));
        if(!(v.a>=0&&v.a<=1)||!std::ranges::all_of(v.p,[](double w){return std::isfinite(w);}))
            throw std::runtime_error("invalid checkpoint field");
    }
    auto trailer=seed;
    if(read_u(in,trailer)!=h||in.peek()!=std::istream::traits_type::eof())
        throw std::runtime_error("checkpoint integrity/trailing data");
    return r;
}
}
