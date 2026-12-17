#include "retry_step.hpp"
#include "timestep_gate.hpp"
#include "geometry.hpp"
#include <iostream>

using namespace aufprall::departure;
struct State {double time{};std::vector<double> volume;std::vector<double> output;};
int main()try{
    State state{0.,{1.,0.},{}};
    const aufprall::local_mac::Field f{{1,1,1},{.75,.5,0},{.75,.5,0}};
    unsigned attempts=0;
    const auto attempt=[&](State& stage,double dt){
        ++attempts;
        stage.time+=dt;
        stage.output.push_back(dt); // deliberately stage a record before checking
        stage.volume[0]-=.75*dt;stage.volume[1]+=.75*dt;
        try{(void)step_budget(f,dt);}
        catch(const std::domain_error& e){throw RetryStep(e.what());}
    };
    const auto r=commit_with_halving(state,1.,.125,4,attempt);
    if(attempts!=2||r.dt_s!=.5||r.rejected!=1||state.time!=.5||
       state.output!=std::vector<double>{.5}||state.volume!=std::vector<double>{.625,.375})
        throw std::runtime_error("rejected state or output escaped");
    const auto second=commit_with_halving(state,.5,.125,4,attempt);
    if(second.rejected||state.time!=1.||state.output!=std::vector<double>{.5,.5}||
       state.volume!=std::vector<double>{.25,.75})
        throw std::runtime_error("remaining time did not advance correctly");
    const State before=state;
    bool stopped=false;
    try{(void)commit_with_halving(state,1.,1.,4,attempt);}catch(const RetryStep&){stopped=true;}
    if(!stopped||state.time!=before.time||state.output!=before.output||state.volume!=before.volume)
        throw std::runtime_error("retry exhaustion changed committed state");
    unsigned hard=0;
    stopped=false;
    try{
        (void)commit_with_halving(state,1.,.1,4,[&](State& s,double){
            s.output.push_back(4.);++hard;throw std::invalid_argument("malformed field");
        });
    }catch(const std::invalid_argument&){stopped=true;}
    if(!stopped||hard!=1||state.output!=before.output)
        throw std::runtime_error("non-retryable error was retried or leaked an output");
    std::cout<<"M17 PASS: geometric timestep rejection, half-step redo, remaining time, exhausted retry and hard-error isolation\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
