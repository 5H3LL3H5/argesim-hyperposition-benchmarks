# Optional accepted-step phase-flux record

Supply `FluxObservation*` to the periodic PLIC test transport only when
needed. The default omits the extra allocation. Output index [cell][axis]
is the oriented positive-axis face, with periodic wrap. Carrier,
reconstructed water before the limiter, and actual water used in the
update are signed fractions of one cell volume per step. Gas flux is
carrier minus accepted water. The gas-complement branch for old alpha >
0.5 adds alpha's represented correction div(carrier) to the direct
water update; include that term in any independent moment audit.
A rejected update leaves the caller's prior output intact.
This is observability, not a change to the reconstruction, limiter,
normal threshold, or completeness criterion. The instrumented version
does not satisfy the M27 frequency/phase/damping gate by itself.
The optional record needs O(number of cells) extra memory; do not enable
it indiscriminately for production grids. Strict C++20 with warnings and
UBSan is exercised by test_flux_observation.cpp.
