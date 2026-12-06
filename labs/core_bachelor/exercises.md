# Exercises for Lab `core_bachelor` (I.1-I.10, II.1-II.5)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` and `impl.cpp` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/rk4_vertrag.py`
  - `experiments/beispiele/benchmarkbilanz.py`
  - `experiments/beispiele/ereignis.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `y(t): ODE/DAE/PDE state vector across Chapters 1-18 examples`
  - `t_event: hybrid event root bracket [left, right] with nextafter/ULP resolution check`
- **Governing Equations**:
  - `Core test ODE: dy/dt = -2*y, y(0) = 1 -> y(t) = exp(-2*t)`
  - `RK4 global error budget: e_N <= C * h^4`
  - `Brent root isolation with sub-ULP EventBracket guard`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "rk4_steps": 100,
  "t_end": 1.0,
  "brent_tol": 1e-12,
  "d2q9_omega": 1.2
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "rk4_endpoint_atol": 1e-09,
  "rk4_budget_max": 2.667e-09,
  "brent_ulp_slack": 1
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/core_bachelor/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/core_bachelor/` (together with `labs/_shared/`), vary
   `rk4_steps (step size h = 1/N) or quantum in QSS examples` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_core_bachelor` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `core_bachelor` targeting section `I.1-I.10, II.1-II.5`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Step size violating stability region (h*|lambda| > 2.78 for RK4) or Brent root search collapsing below floating-point ULP spacing.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Vergleichen Sie den RK4-Endfehler |y_num(1) - exp(-2)| bei Verdopplung der Schrittzahl (Faktor ~16 = 2^4) und pruefen Sie die EventBracket-Diagnose in experiments/beispiele/ereignis.py.
