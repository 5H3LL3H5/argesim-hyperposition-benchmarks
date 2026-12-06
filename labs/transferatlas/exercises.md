# Exercises for Lab `transferatlas` (III.3, III.8, III.12)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/test_atlas.py`
  - `experiments/katalog.py`
  - `experiments/quelle.py`
  - `experiments/philosophen.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `catalog_matrix: cross-benchmark transfer outcomes across C01-C22, C17R, C19R, CP1, CP2`
  - `philosopher_locks: C04/C10 discrete-event deadlock/atomic resource states`
- **Governing Equations**:
  - `LP-dual certificate: feasible dual price vector certifying source-rate goal bounds`
  - `Dining philosophers liveness invariant under atomic vs unprotected fork acquisition`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "catalog_rows": 31,
  "kernel_rows": 196,
  "c19r_source_rates": 20,
  "training_budgets": [
    200,
    800
  ]
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "dual_certificate_gap_max": 1e-12,
  "philosopher_deadlock_atomic": 0
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/transferatlas/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/transferatlas/` (together with `labs/_shared/`), vary
   `training_budgets (200 vs 800) or C19R source index in experiments/quelle.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_transferatlas` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `transferatlas` targeting section `III.3, III.8, III.12`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Unprotected philosopher fork ordering causing deadlock, or raw learned proposal violating LP-dual feasibility.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Fuehren Sie experiments/test_atlas.py aus (katalog, quelle, philosophen) und verifizieren Sie, dass atomic locking Deadlocks verhindert und LP-duale Schranken einhaelt.
