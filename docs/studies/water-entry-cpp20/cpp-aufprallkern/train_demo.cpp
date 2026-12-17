// Synthetic least-squares training for format validation only: not an impact neural operator.
#include <array>
#include <fstream>
#include <iomanip>
#include <iostream>
int main(){
    std::array<double,3> alpha{.035,.04,.05},xx{},xy{};
    for(int k=-8;k<=8;++k)
        for(int d=0;d<3;++d){
            const double feature=(k+.1*d)*.075;
            const double target=-alpha[d]*feature;
            xx[d]+=feature*feature;xy[d]+=feature*target;
        }
    std::ofstream out("demo-frozen-model.txt");
    if(!out)return 1;
    out<<"AUPRALL_DIAGONAL_V1 m/s kg*m/s\n"<<std::setprecision(17);
    for(int d=0;d<3;++d)out<<xy[d]/xx[d]<<(d==2?'\n':' ');
    return 0;
}
