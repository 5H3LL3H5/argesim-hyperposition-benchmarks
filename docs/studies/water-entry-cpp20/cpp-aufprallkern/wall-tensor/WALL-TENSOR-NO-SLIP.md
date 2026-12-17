# Stationary no-slip on the Cartesian MAC box

The existing constructor keeps free slip. Select
`Tensor(grid, TangentialWall::no_slip)` for a closed rectangular box
with stationary, no-slip walls. The normal face velocity remains
identically zero. Each tangential face velocity adjacent to a wall enters
one half-volume shear row per adjacent wall. For one such row the gradient
is u_t/(h/2); the weight in the quadratic form on u_t is 2 μ_edge h, where
μ_edge is the harmonic mean of the two adjacent interior-cell viscosities.
The same row updates traction via the negative transpose and contributes
to the explicit time-step bound. Wall corners account for two distinct
tangential shear terms, not two copies of one term.

For the isolated operator check on the unit box use only an x component,
sin(π x) sin(π y) sin(π z), and uniform unit viscosity. Its x-force
per dual volume is -4π² u_x in the continuum. The corresponding discrete
eigenvalue is 16 sin²(πh/2)/h². Other force components are not presumed
zero. This is a manufactured viscous-operator test, not a solenoidal
Navier–Stokes trajectory. The discrete relation is tested at all x faces,
including tangent-wall corners, and the continuous error decreases from
0.4855 to 0.1255 to 0.03162 on 8³/16³/32³. Rest remains exact; the
wall raises dissipation, and the explicit step closes the energy ledger.
Run strict C++20 and UBSan from this directory; existing free-slip tests
must also pass. No contact-line regularization, moving wall geometry,
applicability to curved solids, or coupled capillary validation here.
