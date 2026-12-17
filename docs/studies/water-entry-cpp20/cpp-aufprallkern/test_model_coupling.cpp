#include "model_coupling.hpp"
#include <fstream>
#include <iostream>
#include <sstream>
using namespace aufprall;
static int checks=0;
static void check(bool b,const char* m){++checks;if(!b)throw std::runtime_error(m);}
int main(){
    std::ifstream saved("demo-frozen-model.txt");if(!saved)throw std::runtime_error("missing trained checkpoint");
    const auto m=FrozenDiagonal::load(saved);
    const auto j=conservative_residual(m,{.175,.12,-.11},{.05,-.03,.22},2.,3.,1.,.1);
    check(j.decision==Decision::accepted,"frozen model accepted on unseen sample");
    for(std::size_t k=0;k<3;++k)check(j.left[k]+j.right[k]==0.,"equal opposite impulse");
    check(std::abs(j.left[0]-(-.035*.125))<1e-14,"held-out inference expected");
    check(conservative_residual(m,{2,0,0},{0,0,0},2,3,1,.1).decision==Decision::fallback_input,"out of range");
    check(conservative_residual(m,{.2,0,0},{0,0,0},2,3,1,.001).decision==Decision::fallback_budget,"budget");
    const auto amplifying=conservative_residual(FrozenDiagonal({.1,.1,.1}),{.2,0,0},{0,0,0},2,3,1,1);
    check(amplifying.decision==Decision::fallback_energy&&amplifying.left[0]==0&&amplifying.right[0]==0,"energy-based fallback");
    struct Fails:TransferPredictor{std::optional<Vec> predict(Vec)const override {throw std::runtime_error("failed runtime");}} fail;
    check(conservative_residual(fail,{.2,0,0},{0,0,0},2,3,1,1).decision==Decision::fallback_model,"predictor exception fallback");
    std::istringstream bad("AUPRALL_DIAGONAL_V1 cm/s kg*m/s 1 1 1");
    bool rejected=false;try{(void)FrozenDiagonal::load(bad);}catch(const std::invalid_argument&){rejected=true;}
    check(rejected,"units mismatch");
    std::cout<<"PASS: "<<checks<<" frozen-inference/coupling assertions\n";
    return 0;
}
