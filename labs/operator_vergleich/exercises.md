# Exercises for Lab `operator_vergleich` (III.8, III.9)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/lineare_antworten.py`
  - `experiments/fenster.py`
  - `experiments/vergleich.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `u_hist(t): causal padded history window of length S`
  - `coefficients: least-squares / SVD-projected operator weights in orthogonal basis`
- **Governing Equations**:
  - `Causal window convolution: y_t = sum_{j=0}^{S-1} W_j * phi(u_{t-j})`
  - `SVD rank-truncated normal equation: (U_r^T G U_r) c = U_r^T b`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "operator_families": 7,
  "matrix_rows": 140,
  "svd_rcond": 1e-11,
  "ridge_rcond": 1e-10
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "svd_projection_residual_max": 1e-09,
  "causality_leakage_max": 1e-14
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/operator_vergleich/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/operator_vergleich/` (together with `labs/_shared/`), vary
   `svd_rcond or transform family in experiments/fenster.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_operator_vergleich` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `operator_vergleich` targeting section `III.8, III.9`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Ill-conditioned dictionary basis causing rank blow-up without SVD singular value threshold (1e-11 * sigma_0).

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Testen Sie fit_complete_readout() in experiments/lineare_antworten.py an einer synthetischen orthogonalen Basis und vergleichen Sie die 7 Operatorfamilien in results/messung/operator_matrix.csv.
