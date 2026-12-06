# Exercises for Lab `bildpruefung` (I.1-III.12, Appendix B)

## Lab Layout & Runtime Contract
- **Implementation**: `impl.py` (delegating to `labs/_shared/lab_runtime.py`)
- **Model & Config**: `model.py` (`MODEL_SPEC`, `describe_model()`) and `config/lab_config.json`
- **Parameters & Tolerances**: Loaded from `config/lab_config.json` (`parameters`, `tolerances`, `deterministic_seed=42`, single-thread `thread_env`)
- **Domain Scripts**:
  - `experiments/versuche.py`
  - `experiments/test_bilder.py`
  - `experiments/bestand.py`
- **Integrity Manifests**: `results/SHA256SUMS` (result/reference artifacts) and `SHA256SUMS` (source/config/test files)

## State Variables & Governing Equations (`model.py`)
- **State Variables**:
  - `c05_states: (y1, y2) with hysteresis thresholds 5.8 and 2.5`
  - `c09_levels: (h1_m, h2_m, u_regler_V, u_wirksam_V) across k=0..15 discrete steps`
  - `c12_kinematics: (x1..x4 [m], v1..v4 [m/s]) at t_s in {0,1,2,3,4}`
  - `c19r_weights: source/well cell weights (1.0 center vs 0.25 area-averaged)`
  - `profile_scores: (ms, score, pareto, tau) over 57 solver/quantum configurations`
- **Governing Equations**:
  - `Score budget classification: score = max_j |x_j - x_ref_j| / budget_j <= 1.0`
  - `C12 elastic 4-ball collision transfer: v_after = v_before exchanged across equal masses`
  - `Dolan-More performance profile: rho_s(tau) = |{p : t_{p,s} / min_q t_{p,q} <= tau}| / N_p`
- **Configured Parameters (`config/lab_config.json`)**:
```json
{
  "c05_upper_threshold": 5.8,
  "c05_lower_threshold": 2.5,
  "c09_control_steps": 16,
  "c19r_grid_h": 0.5,
  "solver_configs_per_case": 57,
  "benchmark_cases_count": 8
}
```
- **Verification Tolerances (`config/lab_config.json`)**:
```json
{
  "c05_phase_continuity_atol": 1e-10,
  "c05_threshold_atol": 1e-07,
  "c19r_weight_sum_atol": 1e-12,
  "score_budget_max": 1.0
}
```

## Tier 1: Bachelor Foundation
1. Inspect `model.py` (`describe_model()`) and `config/lab_config.json` to verify the state variables,
   governing equations, `required_dependencies`, `optional_dependencies`, and numerical tolerances.
2. Run the isolated standalone verification suite inside `labs/bildpruefung/`:
   ```bash
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py
   env -u PYTHONPATH -u PYTHONHOME python3 -I -B experiments/run_experiment.py --json
   ```
   Confirm `status == "pass"`, all `SHA256SUMS` and `results/SHA256SUMS` checks succeed,
   and all unit tests in `tests/test_lab.py` execute without skipping the core domain assertions.

## Tier 2: Transfer & Sensitivity Analysis
1. In a temporary copy of `labs/bildpruefung/` (together with `labs/_shared/`), vary
   `c19r_grid_h or contract tolerance in experiments/versuche.py` (or override `--seed` in `experiments/run_experiment.py --seed 7`)
   and measure how the numerical error compares against `tolerances` in `config/lab_config.json`.
2. Run `python3 -I -B evaluate.py --write --output-dir /tmp/eval_bildpruefung` to regenerate
   `evaluation_summary.json` and `artifact_manifest.json` without mutating checked-in artifacts,
   and cross-check the metrics against `reference/reference_summary.json`.

## Tier 3: Research Extension
1. Design a boundary or scaling stress test for `bildpruefung` targeting section `I.1-III.12, Appendix B`
   that probes the regime beyond the nominal `tolerances` in `config/lab_config.json`.
2. **Expected Failure Mode**: Event ordering mismatch or NaN/Inf state returning classify='event_mismatch'/'invalid_output' rather than silent pass.

## Expected Behavior & Solution Guidance (Loesungshinweise)
- **Expected Outcome**: `evaluate.py` exits with code `0` (`status: "pass"`), executes at least 3
  non-skipped unit tests in `tests/test_lab.py`, and confirms exact `deterministic_seed` and
  `OMP_NUM_THREADS=1` enforcement.
- **Loesungshinweis**: Pruefen Sie in experiments/versuche.py classify() fuer Schwellenwert-Toleranzen und vergleichen Sie die 57-Konfigurationen-Paretofront in results/messung/456_arbeit_fehler.csv mit results/messung/57_leistungsprofile.csv.
