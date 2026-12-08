# ARGESIM #135 - offline mathematical evidence

Date: 2026-12-07. Scope: algebra only. No CFD, training, repository changes or dispatch.

## Contract

For an aligned interface n=e_x, use incoming D2Q9 directions (1,0),(1,1),(1,-1). All other populations remain unchanged during the correction. Here f0 denotes the normal incoming population, not the resting population.

A = [[1,1,1],[1,1,1],[0,1,-1]], rank=2; N=(-2,1,1), ker(A)=span(N). Correct f*=f_classical by f=f*+aN. Mass and momentum are unchanged, and delta Pi=diag(0,2a) in lattice units. Thus delta Pi n=0. This does not conserve kinetic energy, guarantee stability, or repair an erroneous classical flux.

For f* >= eps >= 0, the feasible amplitude is [eps-min(f+,f-),(f0-eps)/2]. For incoming S=f0+f++f-, D=f+-f-, Q=f++f-, realizability is |D|<=Q<=S (eps=0). The corrected Q=Q+2a. For fixed outgoing O=sum f_out and D_out=sum c_y f_out, in physical speed c, mass flux is c(S-O), x momentum flux c^2(S+O), y momentum flux c^2(D-D_out), assuming populations in physical density units and the ordinary isothermal kinetic formulation. The total face flux must be reconciled classically before correction, including reference-pressure conventions, forcing, and space/time mappings. Store a single signed, area- and time-integrated flux and use opposite updates on both domains; reconcile streaming and the register without double-counting.

For D3Q19 and n=e_x, incoming directions (1,0,0),(1,1,0),(1,-1,0),(1,0,1),(1,0,-1). Rank=3; two null directions Ny=(-2,1,1,0,0), Nz=(-2,0,0,1,1). Delta Pi=diag(0,2a,2b). Bounds: a>=eps-min(fy+,fy-), b>=eps-min(fz+,fz-), a+b<=(f0-eps)/2. Project jointly onto the resulting triangle. No independent control of Pi_yz; no 3D validation implied.

Reject invalid classical baseline; nonfinite or otherwise invalid model proposal falls back to a=0 only if baseline valid. No independent population clipping. Positivity is not stability. Require equilibrium preservation, causality, consistent scaling/viscosity, a coupled stability analysis (uniform power bound or appropriate energy estimate), predeclared tolerances and classical-only qualification before learning. The reference FP64 tolerances in the tests are illustrative, not production acceptance limits.

## Reproduction

    python3 test_fv_lbm_contract.py

No third-party packages. Exact rational arithmetic for the invariants and D3 projection; deterministic seeded samples; FP64 reference for D2. Test results are in test_results.txt. The Mermaid source interface.mmd illustrates the contract.

## Gates

- #135: classical-only straight interface, then 2D cylinder countercheck, only then learned correction.
- #114: dedicated cloud-task issues for dispatch; no dispatch or claim modification here.
- #119: complete classical 2D acceptance still open; 2D-3/L1 force/probe evidence is not complete field acceptance.
- #120: blocked by #119; genuine 3D reference and film only after acceptance, no extruded 2D field.

Sources (read-only issue snapshots):
https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/135
https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/114
https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/119
https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/120
