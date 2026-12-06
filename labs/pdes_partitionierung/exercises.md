# Exercises for Lab `pdes_partitionierung` (II.10, II.12, III.6)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` and `impl.cpp` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/nachweis.py`
  - `experiments/qss_gegenprobe.py`
  - `experiments/skalierung_pruefen.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `omega(t, x, y): 2D vorticity field on 257x257 grid partitioned into AoS/SoA blocks`
  - `q(t), x(t): QSS3/4 Taylor polynomials per state variable`
- **Governing Equations**:
  - `QSS3/4 quantized state integration on partitioned 2D vorticity transport`
  - `Discrete Poisson streamfunction residual: ||-Laplacian(psi) - omega||_inf <= 1e-10`
  - `Karp-Flatt serial fraction: f_e = (p*T(p) - T(1)) / ((p - 1)*T(1))`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "self_check_n": 13,
  "self_check_t_end": 0.05,
  "full_grid_n": 257,
  "qss_orders": [
    3,
    4
  ],
  "quantum": 0.0001
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "aos_soa_max_diff": 1e-12,
  "poisson_residual_max": 1e-10,
  "contact_time_atol": 2e-12
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/pdes_partitionierung/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/pdes_partitionierung/` (together with `labs/_shared/`), vary
   `self_check_n or qss_orders (3 vs 4) in impl.cpp` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_pdes_partitionierung` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `pdes_partitionierung` targeting section `II.10, II.12, III.6`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Negative parallel speedup (T(p) > T(1)/p with f_e rising under SMT oversubscription) or AoS/SoA state desynchronization.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Fuehren Sie impl.cpp (--self-check --n 13 --t-end 0.05) sowie experiments/nachweis.py und experiments/skalierung_pruefen.py aus und pruefen Sie AoS/SoA-Gleichheit sowie Poisson-Residuum.
