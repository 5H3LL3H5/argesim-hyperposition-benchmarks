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
  - `u[k], y[k]: dimensionless C18-SYNTHETIC-v1 input and output at 100 Hz (2000 samples each for training and validation)`
  - `c(t, x, y): C19R groundwater solute concentration field on finite-volume grid`
- **Governing Equations**:
  - `C18 ARX baseline: y_k = a1*y_{k-1} + a2*y_{k-2} + b0*u_k + b1*u_{k-1}, k >= 2`
  - `Causal Fourier window operator over WINDOW=64 samples with DC and MODES=12 positive frequencies and ridge=5e-4`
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
   `MODES` or `RIDGE` in `experiments/c18.py`. Use the same synthetic training sequence and
   evaluate on the separate validation sequence. Keep the candidate seeds in `SEEDS`
   fixed. The lab wrapper's `--seed` does not set these seeds. An edited copy no longer
   matches the original source checksums. Run the integrity check on the unedited copy.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_fno_benchmarks` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and check their provenance against `reference/reference_summary.json`.
   `results/messung/C18_SCOPE.json` explains why historical C18 scores cannot be used
   as reference scores for the synthetic signals.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `fno_benchmarks` targeting section `III.4, III.7, III.8`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Window acausality (peeking into future samples) or over-fitting with insufficient ridge regularization on validation traces.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- Fit `fit_arx` on training data only. Compare one-step predictions using observed
  output history with `rollout_arx` initialized from the first two outputs. Report
  each validation error from `k=2` onward. Compare the causal Fourier window with
  these baselines using the same inputs and scoring interval.
- `PUBLISHED_ARX` is a historical comparator. Its coefficients are not target values
  for the synthetic generator. The legacy column names `thickening` and `force`
  denote dimensionless input and output here. No measurement data are bundled.
