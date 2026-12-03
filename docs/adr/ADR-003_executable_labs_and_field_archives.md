# ADR-003: Executable Standardized Laboratories and Shared Field Archive Resolution

- **Status**: Accepted
- **Date**: 2026-12-03
- **Milestone**: M2 (Architecture Decision) -> Implemented in M3, Cutover in M6
- **Related Findings**: `M0-SRC-005`, `M0-SRC-012`, `M0-P1-003`, `M0-P2-002`, `M0-P3-017`

## Context

At baseline `f9b70c0`, 15 `rechenlabor` units, 27 `beispiele/*.py` scripts, `pruefen.py`, and `rhs_vertrag.cpp` resided exclusively inside the 933-entry archive `docs/lehrbuch/gesamtausgabe/pakete/Laborquellen.zip`, while large simulation field datasets (~251 MB) were stored across 10 multi-part ZIP archives indexed in `pakete/Feldpakete.json`. Consequently, lab code bypassed `ruff` linting, `check_ascii.py`, direct `unittest` discovery, and automated execution.

## Decision

1. **Standardized 11-Part On-Disk Lab Layout (`labs/<lab_id>/`)**:
   Every unpacked laboratory must provide:
   - `README.md`, `model.py` (or domain specification), `impl.py` or `impl.cpp`,
   - `config/`, `reference/`, `experiments/`, `results/`, `tests/`, `figures/`,
   - `evaluate.py` (deterministic seeded execution entrypoint), and `exercises.md`.
2. **Shared Verified Field Loader (`labs/_shared/field_loader.py`)**:
   Resolves field datasets against `docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json`, verifies SHA-256 digests (`Feldpakete.json` / `SHA256SUMS`), and caches/streams unpacked artifacts without duplicating the 251 MB binary ZIPs inside `labs/`.
3. **Distribution ZIPs as Build Outputs**:
   After M3 unpacking and M6 cutover, `Laborquellen.zip`, `ARGESIM_Bachelor_Rechenlabor.zip`, and `ARGESIM_Operatoren_Vergleichsstudie.zip` become reproducible build artifacts generated from `labs/` and `argesim_benchmarks/`, rather than primary source storage.
4. **Gate 3 (`laboratory`) Enforcement**:
   `scripts/run_quality_gates.py --gate laboratory` enforces the 11-part contract, executes every lab's `evaluate.py` and `tests/`, runs `field_loader.py --verify`, and compiles C++20 kernels with `-std=c++20 -O2 -Wall -Wextra -Werror`.

## Consequences

- Every lab script is directly inspectable, ASCII-checked, linted by `ruff`, and tested in CI.
- Textbook examples in Band I-III link directly to runnable repository paths (`labs/<lab_id>/`) and verified `TraceabilityManifest` records.
