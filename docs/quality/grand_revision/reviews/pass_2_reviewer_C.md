# M7 Pass 2 Independent Verification Review -- Reviewer C (Numerical Software Engineer)

- **Reviewer Role**: Reviewer C (Numerical Software Engineer)
- **Pass**: Pass 2 (independent post-repair verification)
- **Branch / Checkout**: `rev/m7-reviews-and-release` (working tree edits on top of commit `0abdc309b45c080a44cc3f17f577c035aadeddff`)
- **Pass-2 Verdict**: **CONDITIONAL PASS** (all 8 Pass-1 findings `M7-C-001`..`M7-C-008` are verified fixed across code, tests, figures, ZIP packages, and rebuilt Band II / Gesamtausgabe PDFs; 1 residual P1 test-path link defect `M7-C-009` in `ch22:379` must be fixed before final release sign-off, and the Pass-1 working-tree repairs must be committed so `pruefe_studienbuch_befunde.py --strict` can run against a clean commit).

---

## 1. Independent Verification Execution Evidence

All verification commands were executed read-only on product code with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1`:

1. **Requested Core Numerical Verification Suite**:
   - Command: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 -m unittest tests.test_print_lab_brent tests.test_verif_m2_solvers tests.test_verif_solvers tests.test_verif_calendars_pdes -v`
   - Result: **Ran 35 tests in 2.068s -- OK** (0 skipped, 0 failures). Includes `test_r90_k_01_asymmetric_sub_ulp_brackets` (both disk and `Laborquellen.zip`) and `test_conservative_pdes_horizon_accepts_until_microsteps_and_unbounded` (`far_macro = 10**12 + 50`, `until=None`).
2. **Additional Differential, PDE, Hybrid, Root, DAE & Scaling Suites**:
   - `python3 -m unittest tests.test_mms_pde tests.test_differential_solvers tests.test_root_solver tests.test_hybrid_runtime tests.test_dae -v`: **Ran 25 tests in 3.916s -- OK (skipped=2)** (`tests/test_dae.py` optional CasADi backend on Python 3.14).
   - `python3 -m unittest tests.test_parallel_runtime tests.test_performance -v`: **Ran 11 tests in 4.269s -- OK**.
   - `python3 -m unittest tests.test_studienbuch_befunde -v`: **Ran 13 tests in 0.250s -- OK**.
   - `python3 -m unittest labs.core_bachelor.tests.test_lab -v`: **Ran 4 tests in 0.042s -- OK** (includes new `test_brent_r90_k_01_sub_ulp_brackets` and SHA256 manifest verification).
3. **Lab & Brent `R90-K-01` Verification**:
   - `scripts.pruefe_studienbuch_befunde.check_brent(Path('.'))`: **`()` (0 failures)**.
   - `python3 labs/core_bachelor/experiments/pruefen.py`: **34 Python-Pruefprogramme bestanden** (exit 0; `ereignis.py` is now executed as part of the full lab sweep).
   - Byte parity verified: `Laborquellen.zip:beispiele/ereignis.py == labs/core_bachelor/experiments/beispiele/ereignis.py` (`True`), and `ARGESIM_Bachelor_Rechenlabor.zip` contains matching `beispiele/ereignis.py` and `labs/core_bachelor/experiments/beispiele/ereignis.py` (`True`).
   - Note: `python3 scripts/pruefe_studienbuch_befunde.py --strict` aborts at checkout cleanliness check (`Befundpruefung abgebrochen: Bucheingaben, Pruefquellen oder Ausgaben im Checkout sind geaendert`) because Pass-1 repairs are currently uncommitted in the working tree.
4. **Rebuilt PDF & Figure Parity Verification**:
   - Direct execution of `book/figures/band2/generate_band2_figures.py:_baumgarte_pendulum` and `solve_rattle_pendulum` matches `fig_II_04`, `tab:II_4_experiment`, `ch14` prose, `docs/ARGESIM_Band_II_Solvertechnik.pdf`, and `docs/ARGESIM_SOLVER_STUDY.pdf`.
   - Verified `pdftotext` counts on both rebuilt `ARGESIM_Band_II_Solvertechnik.pdf` and `ARGESIM_SOLVER_STUDY.pdf` confirm removal of all old buggy values (`19,61`: 0, `3,62`: 0, `7,874510844`: 0, `check_const_and_zero_alloc`: 0, `test_verif_dae_rattle`: 0, `test_verif_roots_hybrid`: 0, `test_nsa_devs`: 0) and presence of all corrected values (`9,08`, `2,43`, `5,79`, `1,472`, `3,201`, `3,67`, `check_const_invariance_and_zero_alloc`, `7,874510841`).

---

## 2. Per-Finding Verification Table (`M7-C-001` .. `M7-C-009`)

| Finding ID | Severity | Status (Pass 2) | Verification Evidence |
|---|---|---|---|
| `M7-C-001` | P0 | **verified** | `labs/core_bachelor/experiments/beispiele/ereignis.py:52-65` orders `(lo, hi)` and validates exact `Fraction(mid) - Fraction(lo) <= Fraction(xtol)` and `Fraction(hi) - Fraction(mid) <= Fraction(xtol)` before returning `mid`, falling back to `EventBracket(lo, hi, flo, fhi)`. `Laborquellen.zip` and `ARGESIM_Bachelor_Rechenlabor.zip` match byte-for-byte. `pruefen.py:7` includes `ereignis.py` (34/34 pass). `tests/test_print_lab_brent.py:74-101` and `labs/core_bachelor/tests/test_lab.py:33-52` assert `R90-K-01` brackets; `check_brent()` returns `()`. |
| `M7-C-002` | P0 | **verified** | `book/figures/band2/generate_band2_figures.py:482` fixed to `lam = (v2 - g * y + 2.0 * alpha * c_vel + beta * beta * c_pos) / r2` and line 514 aligned to `alpha=5.0, beta=5.0`. Direct run gives Index-1 (`9.082e-3`, `1.834e-3`, `1.194e-1`), Baumgarte `(5,5)` (`2.433e-5`, `1.604e-4`, `1.626e-3`), inconsistent start (`8.833e-3`, `1.200e-1`, `1.586e-1`), RATTLE (`3.331e-16`, `4.441e-16`, `5.789e-2`). `fig_II_04`, `ch14:145-147`, `tab:II_4_experiment`, `ARGESIM_Band_II_Solvertechnik.pdf`, and `ARGESIM_SOLVER_STUDY.pdf` match verbatim. |
| `M7-C-003` | P1 | **verified** | `ch14:220` (`test_verif_solvers.py`, `test_verif_m2_solvers.py`, `test_dae.py`), `ch15:173` (`test_verif_m2_solvers.py`, `test_root_solver.py`, `test_hybrid_runtime.py`), `ch16:193` (`test_verif_calendars_pdes.py`, `test_hypertime.py`, `test_des_scheduler.py`, `test_relay_chain.py`), and `ch21:472,509` (`test_cp2_accuracy.py`, `test_argesim_cp2.py`, `test_verif_calendars_pdes.py`) all point to existing test files. (See `M7-C-009` below for `ch22:379`.) |
| `M7-C-004` | P1 | **verified** | All `Anhang B` proof/contract references in `ch11`, `ch12`, `ch14`, and `ch15` updated to `Anhang C`; script scan across all `book/canonical/band2/*.tex` shows zero stale `Anhang B` citations, and all 7 `\volref[Anhang~C]{III}{...}` labels (`sec:appC_vertraege`, `sec:appC_intervall_gronwall`, `subsec:appC_horner`, `subsec:appC_dae_ast`, `subsec:appC_wurzel`, `satz:appC_root`) exist in `appC_beweise_vertraege.tex`. |
| `M7-C-005` | P1 | **verified** | `ch17:344-351` reports `QSS3: 1.472e-4`, `QSS4: 3.201e-5` matching `argesim_benchmarks.solvers` execution (`1.472e-04`, `3.201e-05`), and line 351 explicitly distinguishes `labs/core_bachelor/experiments/beispiele/qss_devs.py:scalar_order` (`2.992e-4`, `2.941e-4`), confirmed in rebuilt PDFs. |
| `M7-C-006` | P2 | **verified** | `ch11:149,318` now prints `3,67e-10` matching `rk4_vertrag.py` (`3.67e-10`), and `ch11:262-280` matches `rhs_vertrag.cpp` (`check_const_invariance_and_zero_alloc` and both `operator delete` overloads), confirmed in rebuilt PDFs. |
| `M7-C-007` | P2 | **verified** | `ch15:249` lists `7,874510841` matching the verbatim listing (`T_rest_switch`), and `generate_band2_figures.py:599` + `fig_II_05_event_localization_brent.svg` replace `g(a)*g(b) < 0` with `"Transversaler Nulldurchgang (Vorzeichenwechsel $g$)"`. |
| `M7-C-008` | P3 | **verified** | `nsa_devs/pdes.py:438-446, 563-586` removes the finite `HyperTime.at(10**12)` horizon sentinel and uses `None` (`+inf`) for quiescent/source LPs across `in_clocks`/`out_clocks`, verified by `test_conservative_pdes_horizon_accepts_until_microsteps_and_unbounded` (`far_macro = 10**12 + 50`). |
| **`M7-C-009`** | **P1** | **open (NEW)** | `book/canonical/band2/ch22_speicher_parallel_performance.tex:379` (and rebuilt `ARGESIM_Band_II_Solvertechnik.pdf` / `ARGESIM_SOLVER_STUDY.pdf`) cites nonexistent **`tests/test_parallel_scaling.py`**. Actual parallel/scaling tests are `tests/test_parallel_runtime.py` and `tests/test_performance.py` (both verified passing 11/11). Logged in `docs/quality/grand_revision/findings/m7_pass2_C.csv`. |

*(Minor non-blocking observation in `ch22`: Algorithm box `alg:II_12_scaling_metrics` (`ch22:168-194`) was updated to parameter names `serial_seconds`, `parallel_seconds`, `scaling_type`, though it remains a simplified didactic function returning a `dict` without `topology`, whereas `ch22:282-290` calls the real `argesim_benchmarks.parallel.compute_scaling_metrics(..., topology=topo)` returning `ScalingMetrics`.)*

---

## 3. Before-vs-After Quality Scores (1-10)

### Algorithmic Correctness: **7 / 10 (Before) -> 9.5 / 10 (After)**
- **Before (7/10)**: Core library solvers (`roots.py`, `dae.py`, `explicit.py`, `embedded23.py`, `advanced_qss.py`, `mixed_qss.py`, C++20 kernels) were strong, but two P0 algorithmic/math defects undermined release integrity: (1) the distributed Bachelor lab & `Laborquellen.zip` `brent()` failed `R90-K-01` by `2**-55` on asymmetric sub-ULP brackets (`ereignis.py`), and (2) `generate_band2_figures.py:_baumgarte_pendulum` had inverted signs (`-v2 + g*y`) in the Baumgarte multiplier formula, fabricating a `2.04e48` Index-1 blow-up and `2.30 m` drift in `fig_II_04` and `ch14`. Additionally, `ch17` mixed `qss_devs.py:scalar_order` metrics under an `advanced_qss.py` listing, and `ConservativePdesEngine` carried a finite `10**12` infinity sentinel for `until=None`.
- **After (9.5/10)**: Both P0 defects are eliminated cleanly and mathematically verified (`check_brent() == ()`, `zip == disk`, `_baumgarte_pendulum` reproduces true Index-1 `9.08e-3` and Baumgarte `2.43e-5` matching `ch14` eq. `eq:II_4_baumgarte` and `RATTLE` `3.33e-16`), `ConservativePdesEngine` uses exact `None` `+inf` semantics verified past `10**12`, and `ch11`/`ch15`/`ch17` numerical outputs match execution verbatim. All 35 core verification tests, 25 ODE/PDE/root/hybrid tests (2 legitimate CasADi skips), and 4 C++20 kernels pass without any tolerance weakening. (-0.5 solely because CasADi/IDAS remains unrun on Python 3.14 in this environment.)

### Software Engineering Quality: **7 / 10 (Before) -> 9 / 10 (After)**
- **Before (7/10)**: Test coverage had an explicit gap (`pruefen.py` excluded `ereignis.py` and `test_print_lab_brent.py` omitted `R90-K-01` brackets), Band II chapters cited nonexistent test files (`ch14`, `ch15`, `ch16`) and stale v9.22 `Anhang B` sections, and `ch11` abridged `rhs_vertrag.cpp` with a mismatched identifier name.
- **After (9/10)**: `pruefen.py` now executes all 34 scripts including `ereignis.py`, `test_print_lab_brent.py` and `labs/core_bachelor/tests/test_lab.py` lock down `R90-K-01` across disk and ZIP packages, `test_verif_calendars_pdes.py` tests superdense `until` and `far_macro > 10**12` unbounded PDES horizons, and `ch11..ch21` symbol/test/appendix cross-references are aligned and verified. (-1 due to the single residual nonexistent test path `tests/test_parallel_scaling.py` in `ch22:379` [`M7-C-009`] and pending git commit of the Pass-1 repair set.)
