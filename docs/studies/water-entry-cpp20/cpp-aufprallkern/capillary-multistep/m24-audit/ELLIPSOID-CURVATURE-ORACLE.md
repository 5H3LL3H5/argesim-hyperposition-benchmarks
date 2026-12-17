# M27: Analytic ellipsoid curvature vs. height functions on the same field

Take identical volume fractions from the same analytic, volume-preserving
ellipsoid and start the MAC predictor at rest. In separate trials supply
the native height-function curvature and the exact sum of principal
curvatures. In every trial recalculate the variable-density pressure
projection. The comparator evaluates the exact ellipsoid geometry at the
nearest surface point to each force-bearing face. The supplementary radial
extension tests whether the normal extension alone determines the result.
Neither extension claims to be an exact discretization of the continuum
surface force on those faces: the same phase gradient and projection remain
in both paths.

For ellipsoid matrix B=diag(a_x^-2,a_y^-2,a_z^-2), x on xᵀBx=1,
κ=(tr B − ((Bx)ᵀB(Bx))/|Bx|²)/|Bx|. Verify the polar and equatorial
curvatures analytically. A spherical constant-curvature field must be
balanced by pressure. The modal acceleration uses a frozen centered
phase weight and the cell-centered normalized quadrupole observable;
it is an operator probe, not the actual PLIC update or a frequency
estimate. No capillary time evolution, momentum advection, feedback
or damping is inferred here.

    g++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -O2 ellipsoid_curvature_oracle.cpp -o curvature_oracle
    ./curvature_oracle > ellipsoid-curvature-results.csv

The matrix comprises 24³, 32³ and 48³, five signed deformations including
the sphere, and separate q=48 volume-quadrature checks at 24³ and 32³.
The same strict build with `-fsanitize=undefined -fno-sanitize-recover=all`
can run `./curvature_oracle smoke` (24³, ε=+0.02, q=24).
Compare on the same compiler/architecture. Wrapped Cartesian face indices
in the result are zero-based, with axis 0=x, 1=y, 2=z. The peak values are
after pressure projection. A face with no phase jump can still have a
velocity discrepancy through the nonlocal pressure correction.

At the M27 initial prolate deformation ε=+0.02 and q=24, the weighted
curvature RMS decreases with refinement, but the largest acceleration
difference does not decrease monotonically. The signed modal imbalance
is only a few percent at this fixed shape and even changes sign between
24³ and 32³. This is measured in static snapshots, so it does not
explain the coupled 0.88 s early crossing by itself. A future complete
M27 model also needs to account for the original pilot's deliberately
limited momentum evolution, which is not the full nonlinear two-phase
Navier–Stokes momentum balance.

| Grid | RMS curvature error (m⁻¹) | Signed modal error (%) | Peak projected acceleration discrepancy (m/s²) |
| --- | ---: | ---: | ---: |
| 24³ | 0.18791 | +2.05 | 0.0007690 |
| 32³ | 0.10201 | −2.54 | 0.0029440 |
| 48³ | 0.07771 | −1.65 | 0.0019452 |

The modal error is (height-function mode / exact nearest-point mode − 1).
Across the non-spherical snapshots the two exact-curvature extensions
differ by at most 0.0132% on this projected mode (not a general bound).
The 24³ smoke CSV is byte-identical with and without UBSan on GCC 14.2.
The existing M27 driver still builds and shares the same initializer
and quadrupole expression; the archived negative run was not repeated.
