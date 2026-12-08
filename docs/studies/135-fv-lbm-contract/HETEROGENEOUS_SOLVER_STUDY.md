# Structure-Preserving Neural Operator Augmentation of Heterogeneous Numerical Solvers

Date: 2026-12-07. Concept proposal extending ARGESIM #135; not an approved execution task or a scientific novelty claim. Existing algebraic evidence is in README.md; related work is in LITERATURE.md.

## 1. Research question

Can a learned correction solve only the expensive, poorly conditioned, unresolved or missing part of a classical numerical operator, rather than approximate the complete physical solution? Compare alternative numerical representations and determine which information is sufficient for each correction.

General design: classical baseline + constrained learned correction + independently verified acceptance/fallback. Distinguish:
- Spatial discretization (FV/FEM/FD/LBM).
- Algebraic solver (GMRES/FGMRES, Newton/Picard outer iterations).
- Operator architecture (FNO, TFNO, UNO, WNO, GINO, Geo-FNO, DeepONet, LocalNO; POD+MLP as simple comparator).
- Learned target (transfer, initial guess, inverse action, coarse correction, kinetic closure or adaptation policy).

## 2. Five independent study tracks

| ID | Mechanism | Hypothesis | Required comparator |
|---|---|---|---|
| S1 | Conservative interface and discretization transfer | Missing kinetic/subgrid information can be reconstructed without altering agreed conserved quantities | Conservative classical transfer, zero correction, linear closure |
| S2 | Neural warm starts | A causal predictor reduces time to a fixed true residual and solution accuracy | Previous step, polynomial extrapolation, POD/recycling |
| S3 | Neural preconditioning | Learned coarse/inverse corrections reduce total solve cost | ILU, AMG, block Schur, Schwarz, recycling, tuned FGMRES |
| S4 | Representation learning | Appropriate state, moment or residual coordinates improve sample efficiency, generalization and correction quality | Matched-capacity, matched-budget models in native coordinates |
| S5 | Adaptive hybrid solver | A causal switching policy chooses qualified methods by region or timestep with net benefit | Static and classical adaptive decomposition, including transfer overhead |

Prioritize S4 as the cross-cutting research question; establish classical baselines and mathematical contracts before learned execution. Keep S1's #135 classical-first sequence intact; S2/S3 must not be conflated with S1.

## 3. S1: conservative transfer

Let C_h and C_H represent conserved quantities with the appropriate cell volumes, mass matrices, face orientation and physical scaling. Let P map from source space h to target space H. Let N span the admissible nullspace in target coordinates.

    u_H = P u_h + N z_theta(u_h)
    C_H P = C_h
    C_H N = 0

Then C_H u_H = C_h u_h in exact arithmetic. Existence of P and N requires compatible constraints and a realizable target state; arbitrary discrete spaces or geometries need not satisfy this. For affine boundary conditions, correct only homogeneous admissible directions. For incompressible flow, additionally examine a commuting relation D_H P_u = P_p D_h, or project onto a consistent discrete solenoidal space. Conservation of selected integrals is not a guarantee of local conservation, positivity, entropy stability, approximation order, or stable transfer. Use conservative remapping, mortar or Galerkin transfer as appropriate. For face exchange, preserve the common time/area-integrated flux and avoid double counting.

D2Q9 and D3Q19 are concrete cases of this construction; do not extend their fixed nullspace basis to arbitrary interface orientation or velocity sets without recomputing the constraint operator.

## 4. S2: warm starts for linear and nonlinear solvers

For A_h x = b_h, form a classical candidate x_c and a learned candidate x_NO from information available at the current causal time. Compare true residuals b_h - A_h x after admissibility projection, including the pressure gauge and essential boundary conditions. Fall back to the classical candidate on invalid inputs or failed checks.

Alternative: learn only a direction d, and choose x_0 = x_c + alpha d. With r_c = b_h - A_h x_c and q = A_h d:

    alpha* = (q^T r_c) / (q^T q), q != 0
    ||r_c - alpha* q||_2^2 = ||r_c||_2^2 - (q^T r_c)^2 / (q^T q)

This guarantees non-increase of the initial Euclidean residual in exact arithmetic, not fewer Krylov iterations or smaller solution error for ill-conditioned systems. For q=0 or unsafe arithmetic, use alpha=0. If admissibility bounds restrict alpha, minimize over the permitted interval containing zero; re-evaluate the residual in FP64. For weighted residuals replace the inner products by the chosen SPD metric. Compare against identical classical line search with a nonlearned direction.

For Newton/Picard, distinguish prediction of the nonlinear state from a warm start for the linearized solve. Nonlinear residual decrease and convergence basin need separate globalization (line search/trust region). Preserve the classical final convergence checks; do not treat a small learned prediction error as solver convergence.

## 5. S3: flexible preconditioning and coarse correction

    z_k = M_k^{-1}(v_k)
    candidate: z_k = B_h v_k + NO_theta(v_k, A_h, geometry)

FGMRES allows variable right preconditioning; store the actual z_k used in the flexible Arnoldi process and check true residuals, not just recursive estimates. Handle nonfinite or degenerate correction directions, loss of orthogonality, restart, stagnation and breakdown with a validated classical route. Flexibility does not establish convergence for arbitrary nonlinear preconditioners.

Candidate mechanisms: classical smoother plus learned low-frequency/coarse correction; AMG coarse-grid augmentation; Schwarz interface correction; block pressure Schur-complement approximation; recycled Krylov/POD subspace. Compare additive and multiplicative variants independently. Where a frequency decomposition is meaningful, measure error reduction by mode rather than assume that NOs always reduce low frequencies and smoothers high frequencies. For nonnormal or unstructured systems use operator-aware spectral/subspace diagnostics, not only FFT.

## 6. S4: which representation exposes the useful information?

| Representation | Candidate use | Caveat |
|---|---|---|
| Native state (u,p) | State/initial value prediction | Pressure gauge, geometry and scaling |
| Fourier (FNO/TFNO) | Global modes, regular grids | Boundaries, aliasing, nonperiodicity |
| Wavelet (WNO) | Local multiscale features | Boundary construction, scale resolution |
| POD/SVD | Low-rank dynamics, interpretable baseline | Truncation error; fit only training cases |
| Hankel / delay embedding | Temporal phase and memory | Causal windows, sufficient observability |
| Graph (GINO/LocalNO) | Unstructured geometry and interface features | Transfer, graph construction, locality |
| Vorticity / streamfunction | Coherent structures, 2D solenoidal representation | Boundary conditions, harmonic components and topology |
| LBM kinetic moments | Stress and nonequilibrium closure | Collision model and scaling |
| Residual / defect | Algebraic solver correction | Depends on A, b, norm and discretization |
| Operator eigenmodes / singular vectors / recycled subspace | Slow or amplified solver modes | Conditioning, nonnormality, cost |

An invertible change of coordinates cannot create physical information. It may improve numerical conditioning, inductive bias and sample efficiency. Additional history, stresses, forcing, geometry or residuals may provide information not contained in the chosen input snapshot. Lossy maps must have quantified reconstruction error and observability limits.

Controlled ablation: same train/validation/test physical cases, same target, matched model capacity or compute budget, and identical downstream checks. Separate representation choice from architecture choice; compare information-equivalent transforms before adding extra inputs. Hold out entire trajectories, geometries, mesh families, Reynolds regimes and interface positions; fit transforms/normalizers on training data only. Prefix test: identical histories must yield identical outputs regardless of the unseen future.

Report error by mode, transfer error, prediction error, downstream true residual, iteration count, time, memory, samples required, fallback and out-of-distribution degradation. Include untrained/zero, linear, POD+MLP and classical baselines.

## 7. S5 and common benchmark matrix

Use the verified Dortmunder cylinder family as a later common physical benchmark, not as the first algebraic test. Start with manufactured solutions, diffusion/Poisson and linearized transport/Stokes examples when authorized. Separate near-wall body-fitted FV/FEM, Cartesian LBM wake and far-field domains only after classical qualification; geometry sketch is conceptual, not a computed flow.

| Variant | Spatial discretization | Acceleration |
|---|---|---|
| V0 | FEM | Classical FGMRES |
| V1 | FV | Classical FGMRES |
| V2 | LBM | Explicit streaming/collision |
| V3 | FV-LBM | Classical conservative coupling |
| V4 | FEM/FV | Learned warm start |
| V5 | FEM/FV | Learned preconditioner |
| V6 | FV-LBM | Nullspace kinetic correction |
| V7 | Adaptive hybrid | Combination of independently qualified methods |

FGMRES applies only to implicit algebraic subsystems; it is not an LBM spatial discretization. Do not compare unlike numerical tolerances or physical variants. Match output accuracy and stability criteria as well as time budget. Measure setup, transfers, inference, training, assembly, solver, I/O, CPU/GPU, walltime and peak RSS/device memory; amortize training over the number of solves and disclose break-even point. Report both same-error speedup and same-budget error. Include static and classical adaptive alternatives, with switching cost and hysteresis for S5.

## 8. Proposed isolated qualification before experiments

- S1: exact rational conservation, rotation/geometry-specific constraints, positivity/realizability, commuting relation, constant-state preservation, degenerate cases and invalid-input rejection.
- S2: analytic line-search identity, zero-direction handling, FP64 residual non-increase within a declared tolerance, boundary/gauge constraints, causal prefix checks.
- S3: small deterministic matrices with known solutions, variable preconditioner bookkeeping, true residual vs estimated residual, singular/breakdown/fallback cases; no claim of general convergence from these tests.
- S4: invertible transform round trips, truncation errors, train-only fit and split leakage checks, matched-information ablation and causal time windows.
- S5: deterministic synthetic switching decisions, conservative transfers, minimum dwell/hysteresis, fallback, resource-accounting and equal-budget checks.

These are proposed tests, not executed results. Only the earlier #135 algebraic evidence has a recorded test run. Freeze tolerances and falsification criteria before later numerical experiments. Acceptance states PASS / FAIL / NOT VERIFIED for every claim; no scientific novelty or performance claim without evidence.

## 9. Related work to verify in a systematic review

In addition to LITERATURE.md, relevant research directions include HINTS (hybrid neural/classical iterative solver), neural operator warm starts (NOWS), Geometry-Informed Neural Operator (GINO), Geo-FNO, conservative Galerkin remapping, learned Schwarz/MLORAS and Krylov recycling. The chat mentioned an August 2026 NOWS publication and a speedup figure; treat bibliographic details and performance claims as unverified until the primary source and experimental conditions are independently checked. No first-publication claim.

## 10. Governance and current status

- #114: new distributable execution tasks require dedicated cloud-task issue and explicit scope; this document is a proposal only. No dispatch, owner/claim/label changes.
- #119: classical 2D reference matrix remains an upstream gate; the isolated 2D-3/L1 force comparison is not full reference acceptance.
- #120: no new 3D runs or validated film until #119 is accepted; genuine 3D must have independent evidence.
- #135: classical-only coupling before learning, no repairs of wrong normal flux by nullspace correction.
- No CFD, training, builds or merge authorized by this concept document. Existing solver worktrees and checkpoints are untouched.

Scientific decision: study the representation and correction mechanism rather than assume that more expressive neural architectures improve numerical performance. Keep the classical solver responsible for acceptance and distinguish mathematical invariants, empirical efficiency and stability.
