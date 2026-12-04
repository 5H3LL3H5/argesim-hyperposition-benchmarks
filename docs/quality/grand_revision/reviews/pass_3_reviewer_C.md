# M7 Pass 3 Final Signoff Review -- Reviewer C (Numerical Software Engineer)

- **Reviewer Role**: Reviewer C (Numerical Software Engineer)
- **Pass**: Pass 3 (final pre-release verification and signoff)
- **Git Commit Audited**: `06a3f49e9d1fa309b4848409906c5200b8d34ee9` (`rev/m7-reviews-and-release`, PR #105)
- **Pass-3 Verdict**: **PASS** (all Reviewer-C findings `M7-C-001`..`M7-C-009` are closed with `status=verified` and `0` open; all Pass-2 numerical/Codex P2 repairs across `dae.py`, `crane_c13.py`, `mpc.py`, `operators.py`, `ch22`, and `ch23` are verified; all 5 blocking quality gates report `PASS`).

---

## 1. Scope & Targeted Verification Evidence (`06a3f49`)

All verification checks were run read-only without Docker:

1. **Requested Core DAE & Verification Suite**:
   - Command: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 -m unittest tests.test_dae tests.test_verif_m2_solvers tests.test_verif_solvers -v`
   - Result: **Ran 22 tests in 1.042s -- OK (skipped=2)**. Both new `RattlePendulumRegressionTests` (`test_stationary_bottom_equilibrium_derivatives_include_constraint_force`, `test_nominal_endpoint_snaps_without_roundoff_velocity_corruption`) passed; the 2 skipped tests are the optional CasADi `ResidualDAETests` on Python 3.14 (`casadi` not installed).
2. **SciML Operator & Control MPC Regression Suites (`ops-venv312`)**:
   - Command: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 /home/lstenzel/argesim-findings-review-v922/ops-venv312/bin/python -m unittest tests.test_sciml_operators tests.test_mpc_control -v`
   - Result: **Ran 21 tests in 57.692s -- OK** (0 skipped, 0 failures).
3. **Parallel, Performance, Lab Contract & Brent `R90-K-01` Suites**:
   - Command: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 -m unittest tests.test_parallel_runtime tests.test_performance tests.test_print_lab_brent tests.test_labs_contract -v`
   - Result: **Ran 23 tests in 55.355s -- OK** (0 skipped, 0 failures; covers all 20 11-part labs, strict C++20 compilation, `ScalingAndTopologyTests`, and `R90-K-01` ZIP/disk Brent checks).
4. **Traceability & Revision State Consistency**:
   - `python3 scripts/verify_traceability.py --check-files`: **PASS** (`38 record(s) across 6 file(s)`).
   - `python3 scripts/merge_revision_state.py --check`: **PASS** (`findings=22 coverage=5 traceability=6 figures=3`).
   - Note: `python3 scripts/pruefe_studienbuch_befunde.py --strict` aborts solely on uncommitted sibling `pass_3_reviewer_*.md` review files inside `docs/quality/grand_revision/reviews/` (tracked under `GRAND_REVISION` inputs).

---

## 2. Verification of `M7-C-009` and Closure of `M7-C-001`..`M7-C-009`

1. **`M7-C-009` (`ch22:379` & Rebuilt PDFs)**:
   - `book/canonical/band2/ch22_speicher_parallel_performance.tex:379` now cites existing test suites: `tests/test_labs_contract.py` (`[ScalingAndTopologyTests]`), `tests/test_parallel_runtime.py`, `tests/test_performance.py`, and `tests/test_verif_calendars_pdes.py`.
   - `pdftotext` checks confirm:
     - `docs/ARGESIM_Band_II_Solvertechnik.pdf`: `test_parallel_scaling` = 0, `test_parallel_runtime` = 1, `test_performance` = 1.
     - `docs/ARGESIM_SOLVER_STUDY.pdf`: `test_parallel_scaling` = 0, `test_parallel_runtime` = 1, `test_performance` = 1.
2. **Findings Database Closure (`0` Open)**:
   - Verified in `docs/quality/grand_revision/findings_db.csv`, `docs/quality/grand_revision/findings_db.json`, and `docs/quality/grand_revision/findings/m7_pass2_C.csv`: all 9 Reviewer-C findings (`M7-C-001`..`M7-C-009`, including both P0s and all 4 P1s) have `status=verified` (`0` open).

---

## 3. Pass-2 Codex P2 Fixes & Quality Gates Audit

1. **`PR#100-3,4` (`argesim_benchmarks/solvers/dae.py`, `tests/test_dae.py`)**:
   - **`acc_from` constraint force**: Now computes `lam = (pos[0]*raw_x + pos[1]*raw_y + sum(w*w)) / (pos . pos)` and returns `(raw_x - lam*pos[0], raw_y - lam*pos[1])`, so bottom equilibrium `(0, -1), (0, 0)` yields zero net acceleration in `sol.derivatives`.
   - **Endpoint snapping in `solve_rattle_pendulum`**: Computes `nominal_next = step_idx * nominal_h` and snaps `next_t = t_end` whenever `nominal_next >= t_end or (t_end - nominal_next) <= 1.0e-12 * nominal_h`, eliminating `~1e-16` roundoff remainder steps and velocity corruption in `(q_next - q)/h`.
   - Both properties are locked in by `RattlePendulumRegressionTests` in `tests/test_dae.py`.
2. **`PR#103-1..5` (`crane_c13.py`, `mpc.py`, `operators.py`)**:
   - **`argesim_benchmarks/solvers/control/crane_c13.py:122-144`**: `C13AntiSwayLQR` synthesizes current-estimator gain `self._l_curr = np.linalg.solve(self.a_d, self.observer.gain)` so measurement innovation `y_k - C x_{k|k-1}` is assimilated at measurement time `k` before advancing `self.observer.x_hat = a_d @ x_hat + b_d[:, 0] * u_clipped` with the saturated/rate-limited control `u_clipped`.
   - **`argesim_benchmarks/solvers/control/mpc.py:664-914`**: Adds `OffsetFreeMPC.observe_only` so surrogate MPC steps keep the Kalman disturbance observer and `_u_prev` synchronized, and aligns `NeuralOperatorMPC` fallback measurement/reference projections (`c_mat @ x` when `p_out != n`) and `_u_prev`.
   - **`argesim_benchmarks/solvers/sciml/operators.py:406-415, 542-660, 1028-1091`**: Fixes `SphericalHarmonicConv2d` output channel tensor allocation (`self.out_channels` instead of `zeros_like(coeffs)`), enforces independent finite-sample `ConformalUQCalibrator` sample counts (`(N_cal + 1)*(1 - alpha) <= N_cal`) with `sample_max` and `pixel_wise` modes, and gates `OODHybridNeuralOperator.forward_with_diagnostics` fallback evaluations strictly on masked indices `need_fb = (~finite_hybrid) | (alpha < 0.999)`.
   - All verified by `tests.test_sciml_operators` and `tests.test_mpc_control` (21/21 OK).
3. **`PR#104-3` (`book/canonical/band3/ch23_methodik_vergleichsstudien.tex:286-309`)**:
   - `score_run` validates matching positive vector lengths (`len(q_cand) == len(q_ref) == len(atol) == len(rtol) > 0`), converts values to `float`, and checks `math.isfinite` on all inputs `(cf, rf, af, rtf)` as well as the computed `ratio`, returning `("solver_error", math.inf)` instead of propagating `NaN`/`Inf` into `max(ratios)`. Verified directly on `NaN`, `Inf`, overflow, empty/mismatched vectors, and `events_ok=False`.
4. **Quality Gate Reports (`docs/quality/grand_revision/gates/`)**:
   - **`numerical_report.json` (Gate 2)**: `PASS` (`exit_code=0`, `duration_s=22.249`, 142 tests in 7.704s with `OK (skipped=2)` CasADi, all 4 C++20 kernels pass).
   - **`scientific_report.json` (Gate 4)**: `PASS` (`exit_code=0`, `duration_s=21.778`, 33 SciML/MPC/CP2 tests OK, traceability 38/38 PASS, revision state PASS).
   - Supporting blocking gates (`fast_report.json`, `laboratory_report.json`, `publication_report.json`): all `PASS` (`exit_code=0`).

---

## 4. Final Before-vs-After Quality Scores (1-10)

### Algorithmic Correctness: **7 / 10 (Before) -> 9.5 / 10 (After)**
- **Before (7/10)**: Lab Brent `R90-K-01` failed by `2**-55` on asymmetric sub-ULP brackets (`ereignis.py`, `Laborquellen.zip`); `_baumgarte_pendulum` had inverted centrifugal/gravity signs corrupting `fig_II_04` and `ch14`; `ConservativePdesEngine` carried a finite `10**12` unbounded sentinel; `solve_rattle_pendulum` omitted constraint force in `derivatives` and could trigger roundoff end micro-steps; `C13AntiSwayLQR`, `NeuralOperatorMPC`, `SphericalHarmonicConv2d`, `ConformalUQCalibrator`, `OODHybridNeuralOperator`, and `ch23:score_run` had synchronization/dimension/calibration/`NaN`-handling gaps.
- **After (9.5/10)**: Every identified numerical/algorithmic defect is cleanly fixed and locked down with targeted unit tests and independent verification (`0` open findings across `M7-C-001`..`M7-C-009` and `PR#100`/`PR#103`/`PR#104`). (-0.5 solely because optional CasADi `ResidualDAETests` cannot execute on Python 3.14 in this host environment.)

### Software Engineering Quality: **7 / 10 (Before) -> 9.5 / 10 (After)**
- **Before (7/10)**: Excluded `ereignis.py` in `pruefen.py`, missing `R90-K-01` regression coverage, nonexistent test module names in Band II (`ch14`, `ch15`, `ch16`, `ch22`), stale `Anhang B` cross-references, and unverified symbol/numerical mismatches in `ch11`/`ch15`/`ch17`.
- **After (9.5/10)**: Full lab sweep (`pruefen.py` 34/34), regression coverage across solver/lab/control/SciML suites, verified traceability and merged findings state, all Band II test paths and `Anhang C` references validated, and all 5 blocking quality gates passing cleanly.
