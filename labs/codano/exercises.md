# Exercises for Lab `codano` (III.8)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/austausch.py`
  - `experiments/test_austausch.py`
  - `experiments/saite_tfno.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `u(t, x, y), v(t, x, y): two coupled concentration fields on [0, 1]^2 with Dirichlet zero boundaries`
  - `modal_amplitudes a_k(t), b_k(t): odd sine-Fourier modes k = 1..6`
- **Governing Equations**:
  - `du/dt = D_u * Laplacian(u) + r * (v - u)`
  - `dv/dt = D_v * Laplacian(v) + r * (u - v)`
  - `Exact mode evolution: d/dt [a_k; b_k] = [[-r - D_u*mu_k, r], [r, -r - D_v*mu_k]] [a_k; b_k], mu_k = (kx^2 + ky^2)*pi^2`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "diffusion_u": 0.08,
  "diffusion_v": 0.02,
  "exchange_rate_r": 1.2,
  "horizon_t": 0.4,
  "grid_n": 13,
  "modes_k": 6
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "expm_modal_atol": 1e-07,
  "dirichlet_boundary_max": 1e-14,
  "symmetry_atol": 1e-12
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/codano/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/codano/` (together with `labs/_shared/`), vary
   `exchange_rate_r or diffusion_u/diffusion_v in modal matrix exponentiation` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_codano` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `codano` targeting section `III.8`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Non-odd boundary extension introducing Gibbs ringing at x=0,1 or cross-field coupling loss when exchange_rate_r -> 0.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Berechnen Sie die exakte Loesung der 2x2-Modenmatrix mit scipy.linalg.expm(horizon_t * A_k) und pruefen Sie Dirichlet-Randwerte sowie Symmetrie von Feld 1 <-> Feld 2 bei vertauschten Anfangsmoden.
