# ADR-002: Clean Separation of Models, Solvers, Kernels, and Legacy Compatibility

- **Status**: Accepted
- **Date**: 2026-12-03
- **Milestone**: M2 (Repository Architecture & Solver Verification)
- **Related Findings**: `M0-SRC-003`, `M0-P1-009`, `M0-P3-002`, `M0-P3-003`, `M0-P3-005`

## Context

`argesim_benchmarks` combines benchmark problem definitions (`models/`), numerical integrators (`solvers/`), hybrid event runtimes (`hybrid.py`), PDE helpers (`pde.py`), and `nsa_devs` discrete-event/PDES schedulers. Several constraints apply:
- Core `argesim_benchmarks` and `nsa_devs` MUST retain **zero third-party runtime dependencies** (stdlib-only core; optional `numpy`/`scipy`/`torch`/`casadi` guarded per feature) so `.github/workflows/reference-suite.yml` remains green on minimal Python environments.
- Public imports (`argesim_benchmarks`, `argesim_benchmarks.solvers`, `argesim_benchmarks.pde`, `argesim_benchmarks.models`, `argesim_benchmarks.cli`, `nsa_devs`) and CLI entrypoints (`argesim`, `argesim-cifasis-oracle`) must stay backward-compatible.
- Optional M4 subpackages (`argesim_benchmarks.solvers.sciml` and `argesim_benchmarks.solvers.control`) require PyTorch/SciPy stacks and must not be imported eagerly by core.

## Decision

1. **Strict Package Boundaries**:
   - `argesim_benchmarks/models/`: pure mathematical/physical ARGESIM benchmark definitions (`C01`-`C22`, `CP1`, `CP2`) and `catalog.py`, with explicit boundary-condition options (e.g., CP2 LBM `"equilibrium"` CEA-Wismar default vs mass-conserving `"bounce-back"`).
   - `argesim_benchmarks/pde.py`: preserved at its existing path (`argesim_benchmarks/__init__.py` compatibility).
   - `argesim_benchmarks/solvers/`: pure-Python stdlib reference solvers (`explicit.py`, `embedded23.py`, `roots.py`, `qss.py`, `advanced_qss.py`, `backward_qss.py`, `mixed_qss.py`, `_polynomial.py`, `_jacobian.py`) plus native symplectic RATTLE (`dae.py:rattle_circle_step`, `solve_rattle_pendulum`) alongside optional CasADi/IDAS `solve_dae`.
   - `argesim_benchmarks/solvers/__init__.py`: provides PEP 562 `__getattr__`/`__dir__` lazy optional hooks for `sciml` and `control` subpackages, raising `AttributeError` cleanly when not yet installed.
   - `argesim_benchmarks/kernels/`: standalone C++20 reference kernels (`cavity_d2q9`, `gruppen_qss34`, `rhs_vertrag`, `calendar_bench`) compiled with `-std=c++20 -O2 -Wall -Wextra -Werror`.
   - `nsa_devs/`: `hypertime.py`, `scheduler.py`, `convergence.py`, plus `calendars.py` (binary, indexed, d-ary heaps, Calendar/Ladder/bucket/hierarchical queues) and `pdes.py` (conservative null-message and optimistic Time Warp engines).
2. **Root-Finding & QSS Invariants**:
   - `roots.py` exposes `EventBracket` and `brent_bracketed` alongside `brentq` with an exact `Fraction`-checked asymmetric-ULP midpoint guard (`R89-K-01`/`R90-K-01`).
   - `advanced_qss.py:_apply_modified_pairs` caches row scales and skips quiescent zero-delta states to eliminate the `O(N^3)` startup stall on large PDE grids (`M0-P3-002`).
3. **Transition Manifest Sync**:
   - Any M2-M4 edit to `solvers/{_polynomial.py,advanced_qss.py,qss.py}` or `tests/test_qss_calendar_regressions.py` must run `scripts/sync_legacy_lab_manifest.py` to keep `scripts/build_studienbuch.py --check` green until M6 cutover.

## Consequences

- Minimal Python 3.10-3.14 environments remain runnable with zero extra dependencies.
- M4 can drop in `solvers/sciml/` and `solvers/control/` without modifying core solver imports.
- Solver verification in Gate 2 covers native RATTLE, asymmetric ULP root bracketing, QSS/LIQSS/mLIQSS, and C++20 kernel parity independently of optional `casadi`/`torch`.
