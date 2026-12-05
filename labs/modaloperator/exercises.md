# Exercises for Lab `modaloperator` (III.8, III.9)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` and `impl.cpp` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/physics.py`
  - `experiments/paired_intervals.py`
  - `experiments/evaluate.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `u(t, x, y), v(t, x, y): two coupled reaction-diffusion fields on [0, 1]^2`
  - `blocks in R^{6x2x2}: exact 2x2 modal coupling operators across 6 spectral bands`
- **Governing Equations**:
  - `du/dt = D_u * Laplacian(u) + r * (v - u), dv/dt = D_v * Laplacian(v) + r * (u - v)`
  - `Discrete odd sine transform diagonalization: eigenvalues lambda_k = -(kx^2 + ky^2)*pi^2`
  - `C++20 D2Q5 coupled verification kernel in impl.cpp`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "grid_n": 13,
  "modes_k": 6,
  "exchange_rate": 1.25,
  "dt_cpp": 0.005,
  "cpp_steps": 20
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "modal_block_symmetry_atol": 1e-12,
  "paired_interval_atol": 1e-07,
  "dirichlet_boundary_max": 1e-14
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/modaloperator/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/modaloperator/` (together with `labs/_shared/`), vary
   `modes_k or grid_n in experiments/physics.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_modaloperator` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `modaloperator` targeting section `III.8, III.9`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Missing scipy optional fallback or non-orthogonal DST basis scaling breaking Parseval energy conservation.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Pruefen Sie die Blockdiagonalstruktur (6x2x2) des Modaloperators sowie die Energieerhaltung unter reiner NumPy-Sinustransformation (auch ohne SciPy) und den C++20-Kernel in impl.cpp.
