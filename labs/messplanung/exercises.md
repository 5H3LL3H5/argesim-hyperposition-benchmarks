# Exercises for Lab `messplanung` (II.6, III.1, III.4)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/planer.py`
  - `experiments/vergleich.py`
  - `experiments/c19r_plan.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `probes: finite measurement probes with quantization quantum q`
  - `scenarios: admissible vs undecidable trajectory sets under interval measurement bounds`
- **Governing Equations**:
  - `Measurement indistinguishability: |y_a(t_i) - y_b(t_i)| <= q/2 across all sampled probes`
  - `Chronological adaptive sensor scheduling maximizing distinguishability within probe budget`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "catalog_cases": 28,
  "measurement_policies": [
    "gleichmaessig",
    "fest",
    "adaptiv"
  ],
  "extra_channel_enabled": true
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "adaptive_vs_uniform_ratio_max": 1.0,
  "interval_soundness_atol": 1e-12
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/messplanung/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/messplanung/` (together with `labs/_shared/`), vary
   `probe quantum or extra_channel_enabled in experiments/planer.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_messplanung` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `messplanung` targeting section `II.6, III.1, III.4`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Uniform sampling missing narrow event windows (leaving trajectories undecidable) where adaptive placement resolves them.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Analysieren Sie experiments/planer.py (Probe, Quantity, Case) und verifizieren Sie in results/messung/messplanung.csv, dass adaptiv mit Zusatzkanal die Zahl unentscheidbarer Verlaeufe minimiert.
