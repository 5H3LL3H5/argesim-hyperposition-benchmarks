# Prescribed affine velocity control for the periodic PLIC test

This manufactured trajectory does not solve pressure or capillary dynamics
and does not clear M27. Give the ellipsoid log strain a=a0 cos(2πt/T).
At the drop, the integrated carrier uses Δa times a diagonal velocity
gradient (-1/2,-1/2,1). Its exact axes are R exp(-a/2) in x and y and
R exp(a) in z. The continuous normalized observable
⟨2z²−x²−y²⟩/⟨x²+y²+z²⟩ is 2(exp(3a)−1)/(exp(3a)+2), whose first zero
is t/T=0.25, about the fixed center. We evaluate the same cell-center
moment on both the advected and independently sampled analytic ellipsoid
to remove their common sampling error from the comparison.

Shared periodic edge values of -r×(Mr)/3 are tapered only outside the core
and curled by discrete Stokes. Integrating a single edge midpoint is
exact for the corresponding edge component of this affine potential
where the taper equals one (closed-box edges are not used). Continuity
is checked on the actual update. Taper and affine region are fixed
before running any comparison.

    g++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -O2 affine_oracle.cpp -o affine_oracle
    mkdir control
    for n in 16 24; do
      for nt in 64 128; do ./affine_oracle "$n" "$nt" > "control/$n-$nt.csv"; done
    done
    python3 -B check_affine.py control

All four cases cover the first zero. On 24³, the discrepancy between
the advected moment and the sampled smooth oracle is about -0.0087 rad
for both time rates, rather than the ≈ -0.238 rad error of the coupled
reference trial against its continuum prediction. This does not imply
the real transport is within 0.0087 rad: the imposed velocity is smooth,
spatially prescribed and lacks the capillary-driven gradients of the
coupled case. Refine the independent tests before diagnosing a culprit.
