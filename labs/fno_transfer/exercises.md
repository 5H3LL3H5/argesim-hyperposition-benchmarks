# Exercises for Lab `fno_transfer` (III.8, III.9)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/labor.py`
  - `experiments/fourier_layer.py`
  - `experiments/linear.py`
  - `experiments/ereignisse.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `u(t): hybrid/linear benchmark state trajectories across C05, C07, C09, C13, C15, CP1`
  - `catalog: 28 ARGESIM benchmark task records across 24 benchmark families`
- **Governing Equations**:
  - `Linear state-space transfer: x_{k+1} = expm(A*dt) x_k + B_d u_k`
  - `Causal sliding-window Fourier convolution preserving step-response causality`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "catalog_families": 24,
  "catalog_tasks": 28,
  "transfer_cases": 6,
  "window_samples": 64
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "causal_future_leakage_max": 1e-14,
  "transfer_score_budget_max": 1.0
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/fno_transfer/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/fno_transfer/` (together with `labs/_shared/`), vary
   `window_samples or transfer case in experiments/labor.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_fno_transfer` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `fno_transfer` targeting section `III.8, III.9`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Hybrid switching discontinuities (C05/C15) inducing spectral Gibbs overshoot in smooth Fourier kernels.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Pruefen Sie check_window() in experiments/fourier_layer.py auf strenge Kausalitaet und vergleichen Sie die 6 Transferfaelle (c05, c07, c09, c13, c15, cp1) anhand von experiments/katalog.json.
