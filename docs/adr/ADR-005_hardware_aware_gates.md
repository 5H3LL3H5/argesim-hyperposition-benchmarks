# ADR-005: Hardware-Aware Six-Gate Quality Harness and Environment Policy

- **Status**: Accepted
- **Date**: 2026-12-03
- **Milestone**: M2 (Architecture Decision) -> Implemented in M1, Enforced in M1..M7
- **Related Findings**: `M0-SRC-009`, `M0-SRC-013`, `M0-SRC-014`, `M0-P1-015`, `M0-P3-011`

## Context

The local development host is an Intel Core i5-3340M (2 physical cores, 4 logical SMT CPUs, 7.6 GiB RAM), while optional software stacks are split across environments:
- System `python3` (3.14.7): `numpy`, `scipy`, `matplotlib`, `pandas`, `pytest` (no `torch`, `neuralop`, `casadi`, `xelatex`, or `pymupdf`).
- SciML venv (`ops-venv312`): `torch 2.8.0+cpu`, `neuralop 2.0.0`.
- TeX + PyMuPDF stack: containerized in `docker/book-toolchain.Dockerfile` (`argesim-book-toolchain:trixie`).

Conflating SMT threads with physical cores, running heavy sweeps concurrently, or silently skipping/faking missing optional toolchains compromises scientific validity.

## Decision

1. **Six Distinct Quality Gates (`scripts/run_quality_gates.py`)**:
   - `fast` (< 60 s, blocking): `compileall`, `ruff check --no-fix .`, `check_ascii.py`, `merge_revision_state.py --check`, `build_studienbuch.py --check`, core unit tests, and `argesim run-suite --profile smoke`.
   - `numerical` (blocking): analytical ODE/PDE convergence orders, MMS, DAE/RATTLE/Hamiltonian invariants, SciPy differential checks, `brentq`/Zeno edge cases, C++20 kernel parity, plus optional `casadi` IDAS parity.
   - `laboratory` (blocking): unpacked `labs/*` 11-part contract, `evaluate.py`, `SHA256SUMS`, `Feldpakete.json` verification, C++20 `-Wall -Wextra -Werror` build.
   - `scientific` (blocking): C01-C22/CP1/CP2 observable checks, SciML/MPC tests via `ARGESIM_SCIML_PYTHON`, physical-core vs SMT scaling parity, `verify_traceability.py`.
   - `publication` (blocking): canonical XeLaTeX builds of Band I, II, III, Gesamtausgabe via `argesim-book-toolchain:trixie`, zero XeLaTeX warnings, NFC German text-layer verification, `pdftoppm` visual page audit.
   - `extended_research` (non-blocking): full-grid QSS3/4, large-N PDES sweeps, extended Neural Operator grids, recording hardware/timeout limits explicitly.
2. **Deterministic Exit Codes**:
   - `0` = `PASS`, `1` = `FAIL`, `2` = `ENV_BLOCKER` (missing required local interpreter/tool such as `torch`, `casadi` under `--strict-idas`, or Docker TeX image), `3` = `SKIPPED_EXTENDED` (valid only for `extended_research`). Missing tools never fabricate results.
3. **Physical-Core vs SMT Discipline**:
   - Serial baselines pin `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1`.
   - Scaling benchmarks explicitly separate physical cores (`workers=1, 2`) from SMT logical CPUs (`workers=4`), and CI unit suites requiring optional packages use `unittest.skipUnless` / `importlib.util.find_spec` so `reference-suite.yml` stays green.
4. **ASCII Gate Enforcement**:
   - `scripts/check_ascii.py` enforces 100% 7-bit ASCII on all new/canonical paths and any modified source files against `scripts/ascii_legacy_allowlist.txt`.

## Consequences

- Regular CI and laptop iteration stay fast (< 60 s `fast` gate) while numerical, lab, SciML, and publication correctness are gated independently.
- Hardware limitations (2 physical cores, 7.6 GiB RAM, absent `casadi` wheel on Python 3.14) are surfaced honestly via `ENV_BLOCKER` / `SKIPPED_EXTENDED` and documented in `blockers_and_open_research.md`.
