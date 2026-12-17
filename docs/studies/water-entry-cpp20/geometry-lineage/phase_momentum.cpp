#include <array>
#include <cassert>
#include <cstddef>
#include <iostream>
#include <stdexcept>
#include <vector>

// Exact integer units for a bounded verification fixture, not a MAC solver.
using I = long long;
using V = std::array<I, 3>;
struct State { I water, gas; V velocity; };
struct Transfer { std::size_t donor, receiver; I water, gas; };
struct Balance {
    I water, gas;
    V momentum;
    bool operator==(const Balance&) const = default;
};
constexpr I rw = 1000, rg = 1;
constexpr I mass(I w, I g) { return rw*w + rg*g; }

std::vector<Balance> move(const std::vector<State>& input,
                          const std::vector<Transfer>& directed) {
    std::vector<Balance> result;
    if (input.size() > 1024) throw std::invalid_argument("fixture extent");
    std::vector<std::array<I,2>> debits(input.size(), {0,0});
    for (const State& s : input) {
        if (s.water < 0 || s.water > 64 || s.gas < 0 || s.gas > 64)
            throw std::invalid_argument("phase range");
        V p{};
        for (std::size_t d=0; d<3; ++d) {
            if (s.velocity[d] < -32 || s.velocity[d] > 32)
                throw std::invalid_argument("velocity range");
            p[d] = mass(s.water,s.gas) * s.velocity[d];
        }
        result.push_back({s.water,s.gas,p});
    }
    for (const auto& t : directed) {
        if (t.donor >= input.size() || t.receiver >= input.size() ||
            t.donor == t.receiver || t.water < 0 || t.gas < 0 ||
            t.water > input[t.donor].water - debits[t.donor][0] ||
            t.gas > input[t.donor].gas - debits[t.donor][1])
            throw std::invalid_argument("invalid or overdrawn phase receipt");
        debits[t.donor][0] += t.water;
        debits[t.donor][1] += t.gas;
    }
    for (const auto& t : directed) {
        auto& l=result[t.donor]; auto& r=result[t.receiver];
        l.water -= t.water; r.water += t.water;
        l.gas -= t.gas; r.gas += t.gas;
        for (std::size_t d=0; d<3; ++d) {
            const I q=mass(t.water,t.gas)*input[t.donor].velocity[d];
            l.momentum[d]-=q; r.momentum[d]+=q;
        }
    }
    for (std::size_t a=0; a<input.size(); ++a)
        if (result[a].water+result[a].gas != input[a].water+input[a].gas)
            throw std::invalid_argument("fixed cell carrier imbalance");
    return result;
}

int main() {
    const std::vector<Transfer> exchange{{0,1,1,0},{1,0,0,1}};
    const V u{3,-2,7};
    const auto same=move({{8,0,u},{0,8,u}},exchange);
    assert((same[0]==Balance{7,1,{21003,-14002,49007}}));
    assert((same[1]==Balance{1,7,{3021,-2014,7049}}));
    const auto different=move({{8,0,{3,2,-1}},{0,8,{-2,-1,4}}},exchange);
    assert((different[0]==Balance{7,1,{20998,13999,-6996}}));
    assert((different[1]==Balance{1,7,{2986,1993,-972}}));
    assert((different[0].momentum[0]+different[1].momentum[0]==23984));
    const std::vector<Transfer> reversed{exchange.rbegin(),exchange.rend()};
    assert(different==move({{8,0,{3,2,-1}},{0,8,{-2,-1,4}}},reversed));
    const auto cycle=move({{8,0,u},{0,8,u},{4,4,u}},{{0,1,2,0},{1,2,0,2},{2,0,1,1}});
    for (const auto& c:cycle)
        for (std::size_t d=0; d<3; ++d)
            assert(c.momentum[d]==mass(c.water,c.gas)*u[d]);
    auto reject=[](const std::vector<Transfer>& t) {
        try { (void)move({{8,0,{1,0,0}},{0,8,{1,0,0}}},t); }
        catch (const std::invalid_argument&) { return; }
        throw std::runtime_error("invalid input accepted");
    };
    reject({{0,1,5,0},{0,1,4,0},{1,0,0,8}}); // duplicate donor debit
    reject({{0,1,1,0},{1,0,1,0}}); // cannot reuse phase incoming this step
    reject({{0,1,1,0}}); // no compensating carrier volume
    reject({{0,1,-1,0},{1,0,0,1}});
    std::cout << "8 cases: exact conservative directed two-phase momentum\n";
}
