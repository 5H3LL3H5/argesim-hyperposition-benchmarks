# Admitted explicit step for the isolated symmetric stress

The mass matrix uses dual volumes with face-averaged density. Writing
the stress matrix as A = SᵀWS, the weighted-mass update is explicit Euler.
A row-based upper bound on the spectral radius of M⁻¹A is assembled
from the actual incidence, row coefficients and face masses. The code
allows Δt times this bound ≤1, a sufficient, intentionally conservative
condition for nonincreasing kinetic energy, not the physical maximum.
The diagnostic identity is ΔE = −Δt D + ½‖Δu‖²_M (up to rounding).

A two-material staggered test at 90% and 45% of the proven limit gives
nonincreasing energy and closure below 1.5e−19; halving Δt quarters
the one-step temporal remainder at identical input. 101% is rejected.
C++20 optimized and UBSan outputs agree. Compile
`c++ -std=c++20 -O2 test_step.cpp -o /tmp/wall-stress-step`.
No advection, projection, wetting or qualification of wall no-slip is
asserted by this isolated diffusion step.
