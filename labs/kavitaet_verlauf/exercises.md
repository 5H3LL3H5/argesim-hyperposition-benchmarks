# Exercises for Lab `kavitaet_verlauf` (III.5, III.9)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` and `impl.cpp` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/reproduce.py`
  - `experiments/src/design.py`
  - `experiments/src/check_reference.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `f_i(x, y): 9-velocity D2Q9 discrete distribution functions (AoS and SoA layouts)`
  - `rho(x, y), u(x, y), v(x, y): macroscopic fluid density and velocity`
- **Governing Equations**:
  - `D2Q9 BGK collision-streaming: f_i(x+c_i, t+1) = f_i(x, t) - (1/tau)*(f_i(x, t) - f_i^eq(rho, u))`
  - `Exact layout equivalence invariant: ||f_AoS - f_SoA||_inf <= 1e-12`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "grid_n_verify": 21,
  "grid_n_full": 257,
  "reynolds": 1000.0,
  "steps_verify": 50,
  "design_positions": 316,
  "design_models": 14
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "aos_soa_max_diff": 1e-12,
  "mass_rel_err_max": 0.01,
  "trajectory_budget_max": 1.0
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/kavitaet_verlauf/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/kavitaet_verlauf/` (together with `labs/_shared/`), vary
   `grid_n_verify or reynolds in impl.cpp (--verify --n ... --steps ...)` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_kavitaet_verlauf` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `kavitaet_verlauf` targeting section `III.5, III.9`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: AoS vs SoA indexing bug breaking bit/FP-level trajectory equivalence or mass conservation drift across bounce-back walls.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Kompilieren und testen Sie impl.cpp im Verifikationsmodus (--verify --n 21 --steps 50) und pruefen Sie mass_rel_err sowie die 316 Positionen / 14 Modelle in results/design.json.
