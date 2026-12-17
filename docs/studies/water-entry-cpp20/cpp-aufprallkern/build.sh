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
compile transport-3d/test_axis_transport.cpp lab_transport3d
compile transport-3d/test_projection_handoff.cpp lab_projection_handoff
compile wall-check/check_wetting.cpp lab_wetting
compile contact-check/test_first_contact.cpp lab_contact
compile traction-check/test_sphere_traction.cpp lab_traction
"$CXX" -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror lab.cpp \
    "$build/lab_phase.o" "$build/lab_plic.o" "$build/lab_plic_normals.o" "$build/lab_capillary.o" "$build/lab_curvature.o" "$build/lab_balance.o" "$build/lab_layered_fv.o" "$build/lab_pressure.o" "$build/lab_phase_pressure.o" "$build/lab_ns.o" "$build/lab_sphere.o" \
    "$build/lab_events.o" "$build/lab_inference.o" "$build/lab_training.o" "$build/lab_transport3d.o" "$build/lab_projection_handoff.o" "$build/lab_wetting.o" "$build/lab_contact.o" "$build/lab_traction.o" -o "$build/aufprall-lab"
cp demo-frozen-model.txt "$build"
