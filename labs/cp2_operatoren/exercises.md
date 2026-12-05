# Exercises for Lab `cp2_operatoren` (III.5, III.8)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` and `impl.cpp` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/cp2_saite_benchmark.py`
  - `experiments/cp2_lbm_cavity_surrogate.py`
  - `experiments/test_operatoren.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `u(t, x): dispersive/classical string displacement with bending stiffness gamma`
  - `U_cav(t, x, y): divergence-projected D2Q9 cavity velocity field`
- **Governing Equations**:
  - `Dispersive wave PDE: u_tt = c^2 * u_xx - gamma * u_xxxx`
  - `Discrete divergence projection: div(P(u)) = 0 on interior cells`
  - `C++20 Verlet/Newmark reference in impl.cpp`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "string_length_L": 0.5,
  "wave_speed_c": 0.06,
  "dispersion_gamma": 1.2e-08,
  "string_grid_n": 501,
  "cavity_grid_n": 17
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "energy_drift_rel_max": 0.0001,
  "flux_divergence_max": 1e-12,
  "cpp_linear_residual_max": 1e-12
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/cp2_operatoren/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/cp2_operatoren/` (together with `labs/_shared/`), vary
   `dispersion_gamma or string_grid_n in impl.cpp (verlet vs newmark)` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_cp2_operatoren` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `cp2_operatoren` targeting section `III.5, III.8`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Stiff fourth-order dispersion (-gamma*u_xxxx) destabilizing explicit Verlet when dt > C * dx^2 / sqrt(gamma).

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Vergleichen Sie die lineare Saite (gamma=0) gegen die exakte d'Alembert-Spiegelung und pruefen Sie impl.cpp mit Verlet vs. Newmark sowie die Divergenzfreiheit der Flussprojektion.
