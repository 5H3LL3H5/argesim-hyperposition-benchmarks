#!/bin/sh
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-c++}
build=${1:-build}
mkdir -p "$build"
compile() {
    "$CXX" -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -Dmain="$2" -c "$1" -o "$build/$2.o"
}
compile test_phase_transport.cpp lab_phase
compile test_plic.cpp lab_plic
compile test_plic_normals.cpp lab_plic_normals
compile test_capillary_mac.cpp lab_capillary
compile test_curvature.cpp lab_curvature
compile test_physical_balance.cpp lab_balance
compile layered_fv.cpp lab_layered_fv
compile pressure_mac.cpp lab_pressure
compile phase_pressure_chain.cpp lab_phase_pressure
compile navier_stokes_periodic.cpp lab_ns
compile test_rigid_sphere.cpp lab_sphere
compile events/test_event_observer.cpp lab_events
compile test_model_coupling.cpp lab_inference
compile train_demo.cpp lab_training
compile remap-3d/test_translated_remap.cpp lab_remap3d
compile geometry-contract/test_mac_volume.cpp lab_mac_volume
compile film-metrics/test_calibrated_compare.cpp lab_film_metrics
compile film-metrics/test_acceptance_gate.cpp lab_film_admission
compile shear-transport/test_row_shear.cpp lab_row_shear
compile deformation-check/test_deformation.cpp lab_deformation
compile wall-field-check/check_wall_field.cpp lab_wall_field
compile donor-partition/test_donor_partition.cpp lab_donor_partition
compile moving-solid-check/test_moving_solid.cpp lab_solid_sweep
compile case-profile/check_case_profile.cpp lab_case_profile
compile restart-check/test_checkpoint.cpp lab_restart_check
compile transport-3d/test_axis_transport.cpp lab_transport3d
compile transport-3d/test_projection_handoff.cpp lab_projection_handoff
compile wall-check/check_wetting.cpp lab_wetting
compile contact-check/test_first_contact.cpp lab_contact
compile traction-check/test_sphere_traction.cpp lab_traction
"$CXX" -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror lab.cpp \
    "$build/lab_phase.o" "$build/lab_plic.o" "$build/lab_plic_normals.o" "$build/lab_capillary.o" "$build/lab_curvature.o" "$build/lab_balance.o" "$build/lab_layered_fv.o" "$build/lab_pressure.o" "$build/lab_phase_pressure.o" "$build/lab_ns.o" "$build/lab_sphere.o" \
    "$build/lab_events.o" "$build/lab_inference.o" "$build/lab_training.o" "$build/lab_transport3d.o" "$build/lab_projection_handoff.o" "$build/lab_wetting.o" "$build/lab_contact.o" "$build/lab_traction.o" "$build/lab_row_shear.o" "$build/lab_deformation.o" "$build/lab_wall_field.o" "$build/lab_donor_partition.o" "$build/lab_solid_sweep.o" "$build/lab_case_profile.o" "$build/lab_restart_check.o" "$build/lab_film_metrics.o" "$build/lab_film_admission.o" "$build/lab_remap3d.o" "$build/lab_mac_volume.o" -o "$build/aufprall-lab"
cp demo-frozen-model.txt "$build"
