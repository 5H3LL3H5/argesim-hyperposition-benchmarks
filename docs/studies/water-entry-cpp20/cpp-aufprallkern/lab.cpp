#include <array>
#include <exception>
#include <iostream>
#include <string_view>

int lab_layered_fv(); int lab_balance(); int lab_curvature(); int lab_capillary(); int lab_plic_normals(); int lab_plic(); int lab_phase(); int lab_pressure(); int lab_ns(); int lab_sphere();
int lab_phase_pressure(); int lab_events(); int lab_inference(); int lab_training();
int lab_transport3d(); int lab_projection_handoff(); int lab_wetting(); int lab_contact(); int lab_traction();
int lab_row_shear(); int lab_deformation(); int lab_wall_field(); int lab_donor_partition(); int lab_solid_sweep(); int lab_case_profile(); int lab_restart_check();
int lab_film_metrics(); int lab_film_admission();
int lab_mac_volume(); int lab_remap3d();
using std::string_view;
struct Module {string_view name,scope; int(*run)();};
static constexpr std::array modules{
    Module{"phase","conservative phase/momentum-flux ledger; analytic periodic slab",lab_phase},
    Module{"plic","geometric plane reconstruction and signed single-axis sweep",lab_plic},
    Module{"plic-normals","estimate 3D PLIC orientation from the cell-volume fractions",lab_plic_normals},
    Module{"capillary","balanced MAC manufactured static droplets",lab_capillary},
    Module{"curvature","height-derived curvature and single-step static drop",lab_curvature},
    Module{"balance","mechanical energy, phase mass and momentum audit controls",lab_balance},
    Module{"layered-fv","fixed-interface Python FV reference port",lab_layered_fv},
    Module{"pressure","periodic MAC pressure projection; density ratio 1 and 829",lab_pressure},
    Module{"phase-pressure","phase ledger, density and pressure projection coupled on a prescribed slab",lab_phase_pressure},
    Module{"ns","one-phase periodic Navier–Stokes Taylor–Green",lab_ns},
    Module{"sphere","rigid pose, action/reaction and hydrostatic events",lab_sphere},
    Module{"events","read-only 3D connectivity diagnostics on synthetic fields",lab_events},
    Module{"inference","frozen native demonstration model and guarded residual coupling",lab_inference},
    Module{"transport3d","periodic oblique VOF step with three directional sweeps",lab_transport3d},
    Module{"projection-handoff","uniform projected velocity admitted; nonuniform rejected",lab_projection_handoff},
    Module{"wetting","contact angle geometry and Young cap-energy controls",lab_wetting},
    Module{"first-contact","analytic ballistic touch and variant event classification",lab_contact},
    Module{"traction","synthetic spherical traction and paired impulse/torque audit",lab_traction},
    Module{"row-shear","multistep variable transverse velocity; rowwise geometric reference",lab_row_shear},
    Module{"deformation","multi-face conservative first-order deformation baseline",lab_deformation},
    Module{"wall-field","discretized sessile cap and manufactured pressure target",lab_wall_field},
    Module{"donor-partition","geometric overlap diagnostic, not unsplit solver",lab_donor_partition},
    Module{"solid-sweep","manufactured body motion and swept-volume GCL audit",lab_solid_sweep},
    Module{"case-profile","experiment parameters and explicit qualification gates",lab_case_profile},
    Module{"restart-check","checkpoint/replay of the shear control",lab_restart_check},
    Module{"film-metrics","synthetic camera projection and physical clock contract",lab_film_metrics},
    Module{"film-admission","fail-closed real film comparison admission",lab_film_admission},
    Module{"remap3d","unsplit translated box remap through faces, edges and corners",lab_remap3d},
    Module{"mac-volume","time-averaged MAC normal data to single-owner carrier volumes",lab_mac_volume},
    Module{"training-demo","explicitly regenerate miniature synthetic demonstration weights",lab_training}
};
int main(int argc,char** argv){
    try {
        if(argc==2&&string_view(argv[1])=="--list"){
            for(const auto&m:modules)std::cout<<m.name<<"\t"<<m.scope<<'\n';
            return 0;
        }
        if(argc<3||string_view(argv[1])!="--run"){
            std::cerr<<"usage: aufprall-lab --list | --run <module> [more modules]\n";return 2;
        }
        // Validate first so a misspelled module cannot trigger any earlier side effects.
        for(int i=2;i<argc;++i){
            bool found=false;for(const auto&m:modules)found|=m.name==argv[i];
            if(!found){std::cerr<<"unknown module: "<<argv[i]<<'\n';return 2;}
        }
        for(int i=2;i<argc;++i)for(const auto&m:modules)if(m.name==argv[i]){
            std::cout<<"["<<m.name<<"] "<<m.scope<<'\n';
            if(const int rc=m.run();rc)return rc;
        }
    } catch (const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
    return 0;
}
