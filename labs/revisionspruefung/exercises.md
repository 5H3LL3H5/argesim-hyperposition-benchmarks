# Exercises for Lab `revisionspruefung` (II.4, II.5, III.1-III.4)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/transport_check.py`
  - `experiments/taktkalender.py`
  - `experiments/c05_quanten.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `c(t, x, y): C19R groundwater transport concentration field`
  - `t_events: C05 static-quantum transition sequence [t_1, t_2, t_3]`
- **Governing Equations**:
  - `C19R advection-dispersion PDE with TVD/minmod slope limiter and RK4 time integration`
  - `C05 switching hysteresis thresholds y_1 in {2.5, 5.8} across static LIQSS-BDF sweeps`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "c19r_horizon_s": 864000,
  "c05_thresholds": [
    5.8,
    2.5,
    5.8
  ],
  "method_count": 57,
  "grid_sizes": [
    33,
    65,
    421
  ]
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "c19r_mass_balance_rtol": 1e-10,
  "taktkalender_fraction_exact": true,
  "c05_event_time_atol": 1e-06
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/revisionspruefung/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/revisionspruefung/` (together with `labs/_shared/`), vary
   `c19r_horizon_s or grid size h in experiments/transport_check.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_revisionspruefung` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `revisionspruefung` targeting section `II.4, II.5, III.1-III.4`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Spurious oscillations from unlimited central advection or non-ordered event resets in taktkalender.py.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Testen Sie den TVD-Minmod-Transportoperator in experiments/transport_check.py (Positivitaet & Massenerhaltung ohne Quelle) und pruefen Sie rationale Taktkalender in experiments/taktkalender.py.
