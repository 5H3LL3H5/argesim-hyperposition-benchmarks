# Exercises for Lab `physik_residual` (III.8, III.9)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` and `impl.cpp` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/entscheidung/test_verfahren.py`
  - `experiments/kompartimente.py`
  - `experiments/brunnen.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `x in Q^n: exact rational field state (fractions.Fraction)`
  - `z in R^n: dual-operator adjoint witness certifying goal interval [L, U]`
- **Governing Equations**:
  - `Elliptic discrete residual: r = b - K*x, with exact rational interval enclosure`
  - `Goal-oriented dual bound: <g, x_true - x> = <z, r> + dual_residual_error`
  - `Exact integer-scaled 1D stencil check in impl.cpp`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "stencil_coeff_num": 1,
  "stencil_coeff_den": 4,
  "c15_compartments": 3,
  "c19r_wells": 20
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "exact_rational_residual": 0,
  "dual_bound_slack_atol": 1e-12
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/physik_residual/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/physik_residual/` (together with `labs/_shared/`), vary
   `stencil_coeff_num / stencil_coeff_den or perturbation in dualer_operator.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_physik_residual` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `physik_residual` targeting section `III.8, III.9`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Floating-point cancellation masking residual violations or uncertified surrogate action failing fail-closed interval check.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Pruefen Sie in experiments/entscheidung/test_verfahren.py das fail-closed-Intervallzertifikat mit exakter rationaler Arithmetik (fractions.Fraction) sowie den ganzzahlig skalierten C++20-Test in impl.cpp.
