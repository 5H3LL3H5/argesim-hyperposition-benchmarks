# Exercises for Lab `cp2_genauigkeit` (III.5, III.8)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `results/auswerten.py`
  - `experiments/run_experiment.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `a_n(t): modal coefficients (n=1..192) of vibrating string`
  - `u(x,y), v(x,y): 257x257 lid-driven cavity velocity profiles`
- **Governing Equations**:
  - `Modal series: u(t, x) = sum_{n=1}^{M} a_n(t) * sqrt(2/L) * sin(n*pi*x/L), M=192`
  - `Excluded-mode truncation tail bound: ||P_{>M} g||_2 <= a_{M+1} for H^1-normalized pluck`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "modal_cutoff_M": 192,
  "string_length_L": 0.5,
  "wave_speed_c": 0.06,
  "cavity_profile_n": 257,
  "eval_step_dt": 0.025
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "modal_truncation_rtol": 1e-12,
  "profile_u_over_U_max": 0.01,
  "profile_v_over_U_max": 0.01
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/cp2_genauigkeit/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/cp2_genauigkeit/` (together with `labs/_shared/`), vary
   `modal_cutoff_M (first excluded mode n=193) or eval_step_dt` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_cp2_genauigkeit` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `cp2_genauigkeit` targeting section `III.5, III.8`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Mode aliasing when initial triangle pluck exceeds modal cutoff M=192 or temporal step violates CFL/modal bound.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Testen Sie eine Anregung im ersten ausgeschlossenen Eigenmode sin(193*pi*x/L)/193 und verifizieren Sie, dass der L2-Restfehler exakt 1/193 betraegt (siehe results/auswerten.py).
