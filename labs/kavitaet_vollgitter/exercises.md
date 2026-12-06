# Exercises for Lab `kavitaet_vollgitter` (II.7, II.8, III.5)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` and `impl.cpp` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/src/galerkin.py`
  - `experiments/src/auswerten.py`
  - `experiments/src/pruefen.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `a(t) in R^r: POD-Galerkin reduced vorticity coordinates (r in {6, 10, 14, 18, 24})`
  - `omega(x, y), psi(x, y): full 257x257 D2Q9/NS cavity fields`
- **Governing Equations**:
  - `Galerkin ROM: da/dt = b/Re + (L_D/Re + L_C) a + a^T H a`
  - `Full-grid D2Q9 collision-streaming in OpenMP C++20 (impl.cpp)`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "full_grid_n": 257,
  "fit_reynolds": [
    850,
    1150
  ],
  "val_reynolds": 950,
  "target_reynolds": 1000,
  "rom_ranks": [
    6,
    10,
    14,
    18,
    24
  ]
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "galerkin_projection_abs_max": 1e-07,
  "galerkin_jacobian_rel_max": 1e-06,
  "d2q9_density_min": 0.5
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/kavitaet_vollgitter/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/kavitaet_vollgitter/` (together with `labs/_shared/`), vary
   `rom_ranks (r=6..24) in experiments/src/galerkin.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_kavitaet_vollgitter` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `kavitaet_vollgitter` targeting section `II.7, II.8, III.5`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Target Re=1000 data leakage into POD basis construction or non-symmetric tensor contraction in Jacobian check.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Pruefen Sie in results/daten/galerkin_modell.json die Trennung von Trainings-Re (850, 1150), Validierungs-Re (950) und Ziel-Re (1000) sowie die C++20-D2Q9-Dichtepositivitaet.
