# Exercises for Lab `cp_dynamik` (III.6, III.8)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/populationen.py`
  - `experiments/kavitaet.py`
  - `experiments/test_dynamik.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `y(t) in R^10: nonlinear coupled population/enzyme reaction states (CP1 Task B, t in [0, 10])`
  - `U_cav(t, x, y): 33x33 D2Q9 cavity velocity fields across 8 lid-drive intervals`
- **Governing Equations**:
  - `CP1 stiff/nonstiff ODE system: dy/dt = f_CP1(y; v1_start, z2_start), t in [0, 10]`
  - `Causal multi-interval operator rollout respecting temporal non-anticipativeness`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "t_end_cp1": 10.0,
  "cp1_states": 10,
  "cavity_grid_n": 33,
  "cavity_intervals": 8,
  "cavity_reynolds": 100
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "dop853_vs_radau_atol": 3e-08,
  "cp1_terminal_atol": 2e-07,
  "causality_prefix_atol": 1e-14,
  "mass_drift_max": 1e-11
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/cp_dynamik/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/cp_dynamik/` (together with `labs/_shared/`), vary
   `v1_start / z2_start in populationen.py or lid drive history in kavitaet.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_cp_dynamik` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `cp_dynamik` targeting section `III.6, III.8`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Non-causal operator leaking future interval k+1 inputs into earlier output intervals k, or positivity loss y_i <= 0.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Fuehren Sie experiments/test_dynamik.py aus: vergleichen Sie DOP853 gegen Radau (atol=3e-8) und pruefen Sie Kausalitaet durch Invertieren zukuenftiger Deckelgeschwindigkeiten ab Intervall 4.
