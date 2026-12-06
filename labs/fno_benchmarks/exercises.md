# Exercises for Lab `fno_benchmarks` (III.4, III.7, III.8)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/c18.py`
  - `experiments/c19r.py`
  - `experiments/vergleich.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `thickening(t), force(t): C18 rheological shear-thickening time series at 100 Hz (2000 samples)`
  - `c(t, x, y): C19R groundwater solute concentration field on finite-volume grid`
- **Governing Equations**:
  - `C18 ARX baseline: y_k = a1*y_{k-1} + a2*y_{k-2} + b1*u_{k-1} + b2*u_{k-2}`
  - `Causal Fourier window operator over WINDOW=64 samples with MODES=12 spectral modes and ridge=5e-4`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "window_size": 64,
  "spectral_modes": 12,
  "hidden_channels": 8,
  "ridge_lambda": 0.0005,
  "sampling_hz": 100.0
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "c18_val_rmse_max": 0.15,
  "c18_corr_min": 0.9,
  "c19r_score_budget_max": 1.0
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/fno_benchmarks/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/fno_benchmarks/` (together with `labs/_shared/`), vary
   `spectral_modes or ridge_lambda in experiments/c18.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_fno_benchmarks` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `fno_benchmarks` targeting section `III.4, III.7, III.8`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Window acausality (peeking into future samples) or over-fitting with insufficient ridge regularization on validation traces.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Vergleichen Sie die veroeffentlichten ARX-Koeffizienten [1.586, -0.5985, 0.5289, -0.5206] in experiments/c18.py gegen das kausale Fourier-Fenster auf training vs. validation.
