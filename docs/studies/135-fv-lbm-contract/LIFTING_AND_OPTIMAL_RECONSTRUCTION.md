# S6/S7: High-dimensional lifting and deterministic optimal kinetic reconstruction

Date: 2026-12-07. Extension to HETEROGENEOUS_SOLVER_STUDY.md (S1-S5) and the existing #135 algebraic contract. Concept and analytical derivations only; no new executed tests or CFD evidence. Prior archived evidence is unchanged.

## 1. Research scope: distinguish three dimensions

- Physical spatial dimension d: e.g. 2D versus genuine 3D flow.
- Kinetic velocity-set size Q and admissible interface nullspace dimension: physical degrees of freedom of a particular discrete model.
- Feature/observable dimension m: potentially much larger than the original state dimension n, without adding physical spatial coordinates or kinetic degrees of freedom.

An invertible feature map adds no information. It may improve conditioning, separation of scales, inductive bias and approximation efficiency. Extra causal history, independently available stresses or residuals may improve observability relative to a reduced snapshot. Increasing m does not increase the rank of the physical output correction N. For the D2Q9 contract the output remains one scalar, regardless of input dimension.

## 2. S6: high-dimensional operator lifting

Map x in R^n into z = Phi(x) in R^m, m > n; approximate the evolution or correction in lifted coordinates and decode to the admissible original state. No general finite-dimensional exact linearization is assumed.

| Variant | Representation | Classical control |
|---|---|---|
| S6.0 | Native state | Native state and simple linear regression |
| S6.1 | Local physical features: velocity, pressure, stresses, gradients, vorticity | Analytic reconstruction |
| S6.2 | Polynomial/Carleman lift | Truncated polynomial regression and closure residual |
| S6.3 | Koopman/EDMD observable lift | DMD/EDMD with fixed dictionary |
| S6.4 | Causal Hankel/delay + Koopman | Delay regression, classical observers |
| S6.5 | Tensor-structured NO (TT/Tucker/CP; TFNO as architecture comparator) | Low-rank SVD/POD and matched-capacity models |
| S6.6 | Residual/Krylov/operator-aware lift | Recycling, augmentation, classical preconditioner |
| S6.7 | Lifted features + conservative nullspace decoder | S7 deterministic reconstruction |

Example local fluid features: Phi=(u,v,p,u^2,uv,v^2,grad(u),grad(p),curl(u),laplace(p),kinetic moments). Specify physical units, scale factors, pressure gauge, derivative stencil and the time/space availability of each input. For residual lifting consider r, A r, A^2 r, B r, Fourier/wavelet transforms, where B approximates A^{-1}. These expressions are meaningful only in compatible domain/range spaces with nondimensionalization; for mixed velocity-pressure systems use appropriate block mappings, norms and gauges. Account for extra matvecs and transform costs.

A complete polynomial dictionary of degree <= p including the constant contains binomial(n+p,p) terms. A quadratic lift of an entire discretized flow is generally impractical. Compare local, sparse, low-rank and tensor-compressed dictionaries; measure actual rank, memory, truncation and decoding errors rather than assume compression succeeds.

Koopman acts linearly on observables in a suitable function space, but finite EDMD need not close; Carleman linearization of polynomial dynamics generally requires an infinite hierarchy. For finite models measure closure residual and multi-step prediction error. Delay embedding requires observability assumptions and causal history; no future information, trajectory leakage or universal reconstruction claim. Tensor decomposition changes representation, not physical dimension.

Potential downstream applications: simulation, interface closure, FGMRES warm starts/preconditioning (S2/S3), state estimation and MPC. For state estimation use actual sensor availability, noise and observability tests; for MPC separately verify feasibility, constraints, closed-loop stability and model mismatch. Do not equate lifted predictor accuracy with closed-loop guarantees.

## 3. Kinetic dimensional extension: D3Q27

For the mathematical tensor-product stencil e in {-1,0,1}^d and aligned face n=e_1, there are q_in=3^(d-1) incoming velocities (e_1=1). The independent moment rows are 1 and e_2,...,e_d. They have rank d (evaluate at the tangential origin and each positive tangential unit vector). The normal momentum row duplicates mass. Hence:

    dim ker M = 3^(d-1) - d.

| Stencil | Incoming populations | Rank | Nullity |
|---|---:|---:|---:|
| D2Q9 | 3 | 2 | 1 |
| D3Q19 | 5 | 3 | 2 |
| D3Q27 | 9 | 3 | 6 |
| D4Q81 | 27 | 4 | 23 |
| D5Q243 | 81 | 5 | 76 |

D4/D5 are formal mathematical examples, not proposed physical CFD models. The formula is for the full tensor-product stencil, not D3Q19 or general oblique faces.

For D3Q27 index incoming populations by tangential coordinates y,z in {-1,0,1}. Use tensor products of the independent one-dimensional vectors
    b0=(0,1,0), b1=(-1,0,1)/2, b2=(1,-2,1)/2
in order (-1,0,1). Their zeroth/first/second moments are respectively (1,0,0), (0,1,0), (0,0,1). The six products $b_2 \otimes b_0$, $b_0 \otimes b_2$, $b_1 \otimes b_1$, $b_2 \otimes b_1$, $b_1 \otimes b_2$, $b_2 \otimes b_2$ form a nullspace basis (all except $b_0 \otimes b_0$, $b_1 \otimes b_0$, $b_0 \otimes b_1$). They independently control the tangential moments yy, zz, yz, y^2 z, y z^2, y^2 z^2 under this normalization. In particular $b_1 \otimes b_1$ changes Pi_yz by its amplitude without changing mass, momentum, or normal momentum flux. This is absent from the incoming D3Q19 set.

For fixed outgoing populations, write S=sum f_in, Ty=sum y f_in, Tz=sum z f_in. The nonnegative realizability region is S>=0, |Ty|<=S, |Tz|<=S (convex hull of the four tangential corners; unlike the D3Q19 diamond). With every incoming population >= eps>=0, subtract eps from all nine; the tangential sums are unchanged and S becomes S-9eps. Then S>=9eps+max(|Ty|,|Tz|). These are conditions for the first moments only; imposing extra target second moments may make the reconstruction infeasible.

All six amplitudes share positivity constraints f*+N a>=eps, so independent clipping is forbidden. Use a joint convex projection/optimization with explicit metric and deterministic fallback. Check actual flux compatibility before the correction. D3Q27 requires independent collision, isotropy, boundary, viscosity and stability qualification; extra kinetic freedoms are not evidence of improved accuracy. Genuine 3D remains gated by #119/#120.

## 4. S7: deterministic optimal kinetic reconstruction (P0)

Before training, establish the best defensible classical closure. The word optimal refers only to the explicitly defined local objective, not global flow error or runtime.

For D2Q9, let Pi_yy* denote the total second moment of the baseline (including unchanged populations). Use a target derived from the FV momentum flux tensor in consistent kinetic units: rho*u_y^2 + p - tau_yy with matched equation of state, pressure reference, force/time convention and physical/lattice scaling. If the target instead refers only to the incoming group, subtract the fixed remaining contributions first. A mismatch in these definitions invalidates the comparison.

In lattice units delta Pi_yy=2a (physical density units with speed c: delta Pi_yy=2 c^2 a). For a valid classical baseline and no other constraint:

    a_opt = clip((Pi_yy_target - Pi_yy*)/2, L, U)
    L = eps - min(f+,f-)
    U = (f0-eps)/2

Divide by 2c^2 if the target and baseline are physical second moments. This exactly minimizes the squared target-moment mismatch over [L,U]. It is exact target matching only when the target is reachable; log the irreducible mismatch when clipped. It cannot change the agreed normal flux.

A weighted scalar quadratic with regularization is equally explicit. Let Delta=Pi_yy_target-Pi_yy*, w>0, mu>=0. Minimize w(2a-Delta)^2 + mu*a^2. The unconstrained optimizer is 2w*Delta/(4w+mu); project onto [L,U]. Select w, mu in a consistent nondimensionalization, not post hoc.

For general stencil and nullspace N, target map B, positive semidefinite W and coefficients lambda,mu>=0, define:

    minimize ||B(f*+N a)-b_target||_W^2
             + lambda H(f*+N a) + mu||a||_2^2
    subject to f*+N a >= eps and optional validated trust-region/entropy constraints.

B may select nonconserved stresses or other physically justified moments; if B includes conserved quantities, they are immutable and cannot compensate an incompatible baseline. H(f)=sum_i f_i log(f_i/w_i), with positive lattice weights and 0 log 0=0. Use a dimensionless objective with documented weights. This is convex for a linear B and nonnegative coefficients. For a finite nonempty feasible set and continuous objective a minimizer exists; mu>0 is sufficient for strict convexity/uniqueness. Strict convexity can also follow from positive entropy coefficient and full-column-rank N. Choose deterministic tie-breaking if necessary.

D2Q9 entropy-only derivative in the positive interior:
    h'(a)=-2 log((f0-2a)/w0)
          + log((f++a)/w+) + log((f-+a)/w-)
    h''(a)=4/(f0-2a)+1/(f++a)+1/(f-+a)>0.
Thus the interior stationary condition is
    ((f++a)(f-+a))/(w+ w-) = (f0-2a)^2/w0^2.
Use a bounded monotone root solve and handle endpoints, zeros, and degenerate intervals explicitly. This minimizes kinetic H on the permitted line; it is not a proof of entropic collision stability. With a target term, an entropy budget H(f_new)<=H(f*)+eta_H may be used separately from a penalty; the penalty alone does not ensure non-increase relative to the baseline.

Require a=0 at exact accepted equilibrium (e.g. explicit equilibrium bypass or a validated trust region ||N a||_W <= eta ||f*-f_eq||_W). A target or regularizer that perturbs the exact equilibrium is not admissible. Zero must remain feasible for the fallback; if the baseline is invalid reject/reconstruct the classical step. Verify actual FP64 moment and flux residuals; do not clip individual populations. Stability remains a separate coupled-system proof obligation.

## 5. Study and falsification matrix

| ID | Closure / correction | Stage |
|---|---|---|
| S7.0 | Validated classical reconstruction, a=0 | Required control |
| S7.1 | Analytic FV target-stress projection | P0 |
| S7.2 | Entropy-minimum reconstruction | P0 |
| S7.3 | Weighted regularized target moments, optional entropy/trust-region constraint | P0 |
| S7.4 | Higher-dimensional admissible kinetic space, D3Q27 algebra | P1; no 3D runs |
| S7.5 | Causal lifted analytic/estimated target moments | P1/P2 depending on data |
| S7.6 | Learned amplitudes or learned target/optimizer initialization | Only after applicable classical gates |

S6 compares representation choices with the same physical output space; S7.4 changes the physical velocity set and must be a separate controlled factor. Compare identical targets, data, constraints and acceptance checks. Separate target error, projection loss, optimizer cost, inference, fallback, transfer error, solver residual and final physical error. Match time and accuracy; include training amortization when eventually applicable. If simple analytic closure is equal or better, retain it and reject the added learned complexity. Do not use a target measured from future/reference fields as a deployment input.

## 6. Proposed isolated tests and evidence

- LIFT-01: polynomial dimension count and actual memory accounting; local versus global dictionary; finite closure residual.
- LIFT-02: transform roundtrip and truncation tests; causal prefix invariance; train-only fitting and complete trajectory splits.
- LIFT-03: same information and matched budget ablations; added inputs tested separately.
- KIN-27-01: exact rational rank and six independent basis products; invariance of all normal flux components; exact response of six tangential moments.
- KIN-27-02: necessity/sufficiency of realizability cone, with corner mixtures and positive floor; joint feasibility, degenerate polytopes and incompatible target cases.
- OPT-01: analytic D2Q9 solution, physical-unit scaling, target clipping at both endpoints, zero-width interval, objective minimality against all feasible points.
- OPT-02: weighted quadratic solution and entropy derivative/convexity; boundary and zero handling; verify KKT conditions and objective against independent oracle.
- OPT-03: nonfinite input, invalid baseline, pressure-gauge/force mismatch, equilibrium fixed point, conservation/positivity and deterministic fallback.
- OPT-04: positive conservative counterexamples to coupled stability remain valid; later qualification requires linearized/energy and numerical convergence tests.

These tests are a specification, not a new executed suite. No test status is promoted to PASS by this document.

## 7. Governance

#114: proposal only, no task dispatch, no claims or labels changed. #135: classical-only coupling and admissibility first, then compare S7 classical closures before any learned variant. #119: full classical 2D acceptance remains required; #120: genuine 3D reference acceptance and film remain gated by #119. D3Q27 algebra is not permission to run CFD or replace the 3D gate. No CFD, training, build, merge or modifications to existing solver worktrees are authorized here.

Prior literature is in LITERATURE.md and HETEROGENEOUS_SOLVER_STUDY.md. Koopman, Carleman, EDMD, delay embedding, tensor decomposition, entropy-based reconstruction and constrained optimization are established mathematical directions; a systematic literature review is still required before asserting novelty of the combined design.

Source: preceding #135 chat extension and user-provided mathematical contract (including the independent 18-test report, not rerun or imported here). Keep that report distinct from the existing branch's earlier 20-test evidence.
