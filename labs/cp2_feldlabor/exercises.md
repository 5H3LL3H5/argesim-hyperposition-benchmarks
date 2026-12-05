# Exercises for Lab `cp2_feldlabor` (III.5, III.8)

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
  - `u_rope(t, x): transverse displacement of vibrating string on x in [0, 0.5] (N=65, 501)`
  - `u_cav(t, x, y), v_cav(t, x, y): 17x17 D2Q9 lid-driven cavity velocity fields`
- **Governing Equations**:
  - `1D wave equation: u_tt = c^2 * u_xx with d'Alembert odd reflection and Dirichlet endpoints u(t,0)=u(t,L)=0`
  - `2D incompressible D2Q9 Navier-Stokes cavity flow at Re=100, lid speed U=0.05`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "string_length_L": 0.5,
  "wave_speed_c": 0.06,
  "string_nodes_fine": 501,
  "cavity_grid_n": 17,
  "cavity_reynolds": 100,
  "lid_speed_U": 0.05
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "rope_l2_rel_max": 0.02,
  "cavity_vec_max_over_U": 0.05,
  "mass_conservation_rtol": 1e-10
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/cp2_feldlabor/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/cp2_feldlabor/` (together with `labs/_shared/`), vary
   `string_nodes_fine or evaluation horizon in results/auswerten.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_cp2_feldlabor` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `cp2_feldlabor` targeting section `III.5, III.8`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Boundary reflection sign error destroying odd symmetry or aliasing error on coarse 65-node grid.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Fuehren Sie results/auswerten.py aus und vergleichen Sie die d'Alembert-Loesung auf 65 vs. 501 Knoten sowie die normierten Geschwindigkeitsfehler max(|u-u_ref|)/U auf dem 17x17-Gitter.
