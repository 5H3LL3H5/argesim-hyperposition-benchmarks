# ADR-004: Scientific Neutrality for SciML, Neural Operators, ROM, and MPC Studies

- **Status**: Accepted
- **Date**: 2026-12-03
- **Milestone**: M2 (Architecture Decision) -> Implemented in M4
- **Related Findings**: `M0-SRC-014`, `M0-P2-013`, `M0-P2-014`, `M0-P3-012`

## Context

Baseline Chapter 9 and Chapter 16 contained valuable modal/physics-structured operator comparisons alongside incomplete qualitative Neural Operator surveys (`SFNO`, `FNOGNO`, `GINO`, `LocalNO`, `UQNO` lacked executable runs), single-seed or imbalanced parameter budgets (`UNO` vs `CoDA-NO`), and non-converged optimizer runs without full hyperparameter or compute-cost accounting. Additionally, `neuralop 2.0.0` in the local SciML environment provides `FNO`, `TFNO`, `UNO`, `FNOGNO`, and `GINO`, while `SFNO` and `LocalNO` fail due to missing `torch_harmonics` / `torch_scatter`, and `UQNO`/`CoDA-NO` are not bundled directly.

## Decision

1. **Complete Operator Family Coverage (`argesim_benchmarks/solvers/sciml/`)**:
   Provide `neuralop` wrappers where supported (`FNO`, `TFNO`, `UNO`, `FNOGNO`, `GINO`) and clean pure-PyTorch reference architectures for `SFNO`, `LocalNO`, `UQNO`, `CoDA-NO`, and modal/physics-structured operators (`ModalOperator`, `PhysicsStructuredOperator`).
2. **Strict Scientific Neutrality & Leakage-Free Splits**:
   - Every study (`argesim_benchmarks/experiments/sciml_*.py`, `mpc_*.py`) enforces deterministic train/validation/test splits keyed by problem parameter/seed with zero test leakage into POD bases, normalization statistics, or model selection.
   - Reports include classical numerical baselines (DOP853, Radau, D2Q9, POD-Galerkin), matched parameter/FLOP/wall-time budgets (training + inference), multi-seed spread, out-of-distribution (OOD) degradation, uncertainty calibration (UQ), and **explicit negative results** where learned surrogates underperform classical solvers.
3. **Control & Estimation Contract (`argesim_benchmarks/solvers/control/`)**:
   POD/Galerkin ROM, Luenberger observer, Kalman filter, and Offset-free MPC (including C13 crane load-sway damping) must verify closed-loop stability, disturbance rejection, and hard actuator/state constraint satisfaction (`tests/test_mpc_*.py`).
4. **Machine-Readable Traceability**:
   Every scientific table, dataset, and figure emits a `TraceabilityManifest` JSON record under `docs/quality/grand_revision/traceability/manifests/` matching `traceability/schema.json` (git commit, experiment ID, config, solver ID/version, seed, data SHA-256).

## Consequences

- SciML studies in Band III (`III.7`-`III.11`) are backed by reproducible, unbiased evidence in Gate 4 (`scientific`).
- Missing external data (e.g., unrecovered C18 100 Hz raw recordings) are documented transparently rather than interpolated as ground truth.
