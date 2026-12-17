# Quantified unresolved curvature contribution, not a phase update

Use the verified 120° field before step 7 from M33-COLUMN-TRACE.md.
For a *hypothetical bounded discrete curvature* made from finite-volume
divergence of unit face normals, each normal component is in [-1,1],
so on cubes |κ| ≤ 6/h. On any active unsupported face this implies a
conditional bound B_e = Δt β_e σ (6/h) |Δα_e|/h on the missing velocity
impulse. The discrete pressure projection with shared gradients is
orthogonal in the mobility-weighted norm, so its exact-arithmetic
projected error is no greater than sqrt(sum(h³ B_e²/β_e)).
This is not a bound for unbounded continuum curvature, topology,
existing height-function bias, or finite-precision iteration error.

Without diagnostic geometry variation, the bounds are 7.153e−3 m/s
(max preprojection face impulse) and 9.420e−4 sqrt(kg)·m/s (weighted
norm). At the local diagnostic budget 1e−19, the respective bounds
are 2.478e−34 m/s and 1.071e−36 sqrt(kg)·m/s for the remaining 61
unsupported faces. No face curvature is filled in or removed;
no pressure or phase state is advanced. Reproduce with
`c++ -std=c++20 -O3 probe-interval-bound.cpp -o /tmp/wall-force-bound`
and `/tmp/wall-force-bound 48`. M33 remains open.
