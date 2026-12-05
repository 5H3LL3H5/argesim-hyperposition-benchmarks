# Exercises for Lab `qss_pruefung` (II.7, II.8, III.2, III.3)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/kontaktvergleich.py`
  - `experiments/programme/bilanz.py`
  - `experiments/programme/regression.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `x_i(t), q_i(t): continuous and quantized polynomial state trajectories`
  - `contact_events: zero-crossings and tangency brackets of event indicators`
- **Governing Equations**:
  - `QSSk update rule: |x_i(t) - q_i(t)| <= Delta_i until next quantization event`
  - `Contact tangency root preservation without false sign-change misses`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "total_configurations": 1513,
  "qss_orders": [
    1,
    2,
    3,
    4
  ],
  "quanta_sweep": [
    0.01,
    0.001,
    0.0001
  ]
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "replay_checksum_match": true,
  "contact_time_atol": 1e-09
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/qss_pruefung/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/qss_pruefung/` (together with `labs/_shared/`), vary
   `quanta_sweep or QSS order in experiments/kontaktvergleich.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_qss_pruefung` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `qss_pruefung` targeting section `II.7, II.8, III.2, III.3`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Event calendar tie-breaking discrepancy or missed quadratic tangency contact in QSS2/3.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Pruefen Sie in results/messung/bilanz.json und results/messung/kontakt_v919/bilanz.json die konfigurierten Laeufe sowie die Kontakt-Wurzelisolierung in experiments/kontaktvergleich.py.
