# Exercises for Lab `kavitaet_kleingitter` (II.7, II.8, III.5)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/kavitaet.py`
  - `experiments/rechnen.py`
  - `experiments/kontrollen.py`
  - `experiments/pruefen.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `omega(t, x, y): 2D vorticity field on 17x17 grid (225 interior DOFs)`
  - `psi(t, x, y): streamfunction solving -Laplacian(psi) = omega via 2D DST`
- **Governing Equations**:
  - `Vorticity-streamfunction Navier-Stokes: d(omega)/dt = (1/Re)*Laplacian(omega) - u*omega_x - v*omega_y`
  - `Poisson streamfunction equation: -Laplacian(psi) = omega with no-slip wall boundary vorticity`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "grid_n": 17,
  "reynolds": 1000.0,
  "t_end": 0.1,
  "quanta": [
    0.005,
    0.001,
    0.0002
  ]
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "poisson_max_abs": 1e-12,
  "jacobian_dir_rel": 1e-06,
  "d2q9_mass_drift_max": 1e-11
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/kavitaet_kleingitter/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/kavitaet_kleingitter/` (together with `labs/_shared/`), vary
   `quanta (0.005 -> 0.001 -> 0.0002) in QSS/LIQSS/eLIQSS/CheQSS runs` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_kavitaet_kleingitter` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `kavitaet_kleingitter` targeting section `II.7, II.8, III.5`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Non-implicit QSS1 chattering along diffusion stiffness or inaccurate Jacobian directional derivative in LIQSS.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Verifizieren Sie in experiments/kavitaet.py den DST-Poisson-Loeser (-Laplacian(psi)=omega) sowie die Richtungsableitung J*v gegen finite Differenzen und results/daten/kontrollen.json.
