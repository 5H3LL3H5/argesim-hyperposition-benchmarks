# M7 Pass 1 Review -- Reviewer C (Numerical Software Engineer)

- **Reviewer Role**: Reviewer C (Numerical Software Engineer)
- **Pass**: Pass 1 (independent cold-start numerical & software audit)
- **Git Commit Audited**: `0abdc309b45c080a44cc3f17f577c035aadeddff` (`rev/m7-reviews-and-release`)
- **Scope**:
  - `python3 scripts/run_quality_gates.py --gate numerical` (executed into isolated `/tmp/revC_gate`)
  - `argesim_benchmarks/solvers/**`, `argesim_benchmarks/{ivp,hybrid,runtime}.py`, `argesim_benchmarks/models/cp2_parallel_and_distributed.py`, `argesim_benchmarks/kernels/**`
  - `nsa_devs/{hypertime,scheduler,convergence,calendars,pdes}.py`
  - `labs/core_bachelor/**`, `docs/lehrbuch/gesamtausgabe/pakete/Laborquellen.zip`, `scripts/pruefe_studienbuch_befunde.py`
  - `tests/test_{verif_solvers,verif_m2_solvers,verif_calendars_pdes,mms_pde,differential_solvers,root_solver,dae,qss_calendar_regressions,qss_high_order_contacts,print_lab_brent,studienbuch_befunde}.py`
  - Band II canonical chapters `ch11..ch18` (`ch19` calendar listing also cross-checked) and `book/figures/band2/generate_band2_figures.py`

---

## 1. Executive Summary

The core numerical library in `argesim_benchmarks/solvers/`, `nsa_devs/`, and `argesim_benchmarks/kernels/` is in strong engineering shape:
- **Gate `numerical` PASS (exit 0, 25.62s)**: All 134 numerical tests run in `unittest` (132 executed and passed; 2 CasADi/IDAS tests in `tests/test_dae.py` legitimately skipped because `casadi` is absent on Python 3.14) and all 4 C++20 kernels (`cavity_d2q9`, `gruppen_qss34`, `rhs_vertrag`, `calendar_bench`) compile cleanly under `-std=c++20 -O2 -Wall -Wextra -Werror -pedantic` and pass their built-in self-checks.
- **Confirmed M2 Solver Fixes**: `brentq`/`brent_bracketed` (`roots.py`) resolves `R89-K-01` and `R90-K-01` with ordered `(lo, hi)` + exact `Fraction` half-width verification and `EventBracket`; `rattle_circle_step` and `solve_rattle_pendulum` (`dae.py`) conserve holonomic and velocity constraints to ~`4.4e-16` and pass time-reversibility checks; `mliqss1..3` (`_apply_modified_pairs`) eliminates the `O(N^3)` startup stall; `_polynomial.py` handles subnormal scaling and exact `Fraction` Sturm chains; `esdirk32` satisfies Kvaerno ESDIRK 3/2a order conditions to `~1e-16`.

However, Pass 1 uncovered **two P0 numerical/correctness defects**, **three P1 documentation/rigor/cross-reference defects**, **two P2 consistency defects**, and **one P3 edge-case defect** (logged in `docs/quality/grand_revision/findings/m7_pass1_C.csv` as `M7-C-001`..`M7-C-008`).

---

## 2. Quality Gate & Audit Execution Evidence

1. **Numerical Quality Gate**:
   - Command: `python3 scripts/run_quality_gates.py --gate numerical --output-dir /tmp/revC_gate`
   - Result: `PASS` (`exit_code=0`, `duration_s=25.624`)
   - `numerical_verification_unittest`: 134 tests in 8.606s (`OK (skipped=2)` -- `tests/test_dae.py` guarded by `casadi`).
   - `cpp20_kernels_build_and_test`: `[pass]` for `cavity_d2q9`, `gruppen_qss34`, `rhs_vertrag`, `calendar_bench`.
   - Matches baseline `docs/quality/grand_revision/gates/numerical_report.json`.

2. **Studienbuch Audit (`R90-K-01` Investigation)**:
   - Command: `python3 scripts/pruefe_studienbuch_befunde.py --strict` (and `p.check_brent(Path('.'))`)
   - Result: Exit 1 (`36 pass, 3 fail, 0 error, 120 manual`), with `R90-K-01` failing **4 times** (2 directions each in `Laborquellen.zip:beispiele/ereignis.py` and `labs/core_bachelor/experiments/beispiele/ereignis.py`):
     `Probe +1 ueberschreitet xtol um 1/36028797018963968.` (`2**-55`), `Probe -1 ueberschreitet xtol um 1/36028797018963968.` (`2**-55`).

3. **Band II Listing & Reference Verification**:
   - All 9 Python code listings across `ch11..ch19` executed cleanly against repository `argesim_benchmarks` / `nsa_devs`, but surfaced numerical/table/figure mismatches (`M7-C-002`, `M7-C-005`, `M7-C-006`, `M7-C-007`), nonexistent test module citations (`M7-C-003`), and stale `Anhang B` references (`M7-C-004`).

---

## 3. Detailed Findings

### P0 Findings

1. **`M7-C-001` (P0) -- `R90-K-01` Regression in `labs/core_bachelor/experiments/beispiele/ereignis.py` & `Laborquellen.zip`**
   - **Location**: `labs/core_bachelor/experiments/beispiele/ereignis.py:51-55`, `docs/lehrbuch/gesamtausgabe/pakete/Laborquellen.zip`, `labs/core_bachelor/experiments/pruefen.py:7`, `tests/test_print_lab_brent.py`.
   - **Root Cause**: Under `M2-SOL-001`, `argesim_benchmarks/solvers/roots.py:98-105` was repaired to order `(lo, hi)` and validate `Fraction(mid) - Fraction(lo) <= exact_tol` and `Fraction(hi) - Fraction(mid) <= exact_tol`. However, `ereignis.py` inside `labs/core_bachelor/experiments/beispiele/` (and `Laborquellen.zip`) was never updated and still checks `if max(abs(mid - a), abs(b - mid)) <= xtol: return mid` in `binary64`.
   - **Exact Failure Mechanism**: For `direction = +1` (`left = -2**-54`, `right = 2.0`, `xtol = 1.0`, `exact = -2**-55`), `a = 2.0`, `b = -2**-54`: `(b - a) / 2` rounds `-2.0 - 2**-54` to `-2.0`, giving `mid = 1.0`. Then `abs(b - mid)` rounds `-(1.0 + 2**-54)` to `1.0` in `binary64`, so `max(1.0, 1.0) <= 1.0` evaluates `True` and returns `mid = 1.0`, which violates `xtol = 1.0` by `|1.0 - (-2**-55)| - 1.0 = 2**-55`. Symmetric failure for `direction = -1`.
   - **Test Gap**: `labs/core_bachelor/experiments/pruefen.py:7` skips `ereignis.py` (`if p.name != "ereignis.py"`), `labs/core_bachelor/tests/test_lab.py` omits it, and `tests/test_print_lab_brent.py` only tests near `1.0` with `3*ulp(1.0)` rather than the `R90-K-01` bracket.

2. **`M7-C-002` (P0) -- Baumgarte Multiplier Sign Error in `generate_band2_figures.py` Corrupting `fig_II_04` and `ch14` Table `tab:II_4_experiment`**
   - **Location**: `book/figures/band2/generate_band2_figures.py:482,514`, `book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex:145-147,265-281`.
   - **Root Cause**: `_baumgarte_pendulum` defines `rhs = [vx, vy, -lam*x, -g - lam*y]` (line 483), for which `g_ddot = v^2 - g*y - lam*r^2`. Solving `g_ddot + 2*alpha*g_dot + beta^2*g = 0` yields `lam = (+v2 - g*y + 2*alpha*c_vel + beta^2*c_pos) / r2` (as correctly derived in `ch14` eq. `eq:II_4_baumgarte` line 116). However, line 482 computes `lam = (-v2 + g*y + 2*alpha*c_vel + beta^2*c_pos) / r2` with inverted signs on `v2` and `g*y`.
   - **Quantitative Impact**:
     - With the sign bug (`generate_band2_figures.py:482` current): Index-1 (`alpha=0, beta=0`) explodes to `pos_drift = 2.04e48`, `vel_drift = 2.38e49`, `E_err = 6.93e49`; Baumgarte `(5, 5)` shows `pos_drift = 2.30 m`, `vel_drift = 3.75`, `E_err = 19.61 J/kg`. Those buggy numbers are printed verbatim in `fig_II_04`, `tab:II_4_experiment`, and `ch14` prose line 147.
     - With the mathematically correct sign (`+v2 - g*y`): Index-1 (`0, 0`) gives `pos_drift = 9.08e-3`, `vel_drift = 1.83e-3`, `E_err = 0.119 J/kg`; Baumgarte `(5, 5)` gives `pos_drift = 2.43e-5`, `vel_drift = 1.60e-4`, `E_err = 1.63e-3 J/kg`.
     - Additionally, line 514 runs `alpha=6.0, beta=6.0` for the inconsistent initial velocity case while `tab:II_4_experiment` reports it under `alpha=beta=5`.

### P1 Findings

3. **`M7-C-003` (P1) -- Broken Test File References in Band II `ch14`, `ch15`, `ch16`**
   - `ch14_dae_solver_zwangsbedingungen.tex:220` cites `tests/test_verif_dae_rattle.py` (nonexistent).
   - `ch15_ereignislokalisierung_hybrid.tex:173` cites `tests/test_verif_roots_hybrid.py` (nonexistent).
   - `ch16_des_devs_kopplung.tex:193` cites `tests/test_nsa_devs.py` (nonexistent).
   - Actual test modules are `test_verif_solvers.py`, `test_verif_m2_solvers.py`, `test_dae.py`, `test_root_solver.py`, `test_hybrid_runtime.py`, `test_hypertime.py`, `test_des_scheduler.py`, `test_relay_chain.py`.

4. **`M7-C-004` (P1) -- Stale `Anhang~B.*` Cross-References in Band II `ch11`, `ch12`, `ch14`, `ch15`**
   - `ch11:77,189,314` (`B.4.2`, `B.4`), `ch12:127,340` (`B.3`, `B.3.1`), `ch14:56` (`B.2.2`), and `ch15:37,40` (`B.2.1`) still cite `Anhang B`, whereas in v10.0 those proofs/bounds/contracts reside in `Anhang C` (`appC_beweise_vertraege.tex`) and `Anhang B` is the ARGESIM catalog (`appB_argesim_katalog_migration.tex`).

5. **`M7-C-005` (P1) -- Scalar `QSS3`/`QSS4` Endpoint Error Mismatch in `ch17` (`laborbox`)**
   - `ch17_qss_hoeherer_ordnung.tex:308-328` executes `argesim_benchmarks.solvers` (`qss1..qss4`) on `y' = -y, y(0)=1, T=1, quantum=0.002`, which yields `qss3` err `1.472e-4` and `qss4` err `3.201e-5`.
   - The `laborbox` table immediately below (lines 335-350) lists `QSS3: 2.992e-4` and `QSS4: 2.941e-4` while attributing them to `labs/qss_pruefung/` and `m3_perf_scaling_study.json`. Those numbers originate from `labs/core_bachelor/experiments/beispiele/qss_devs.py:scalar_order` (which resets `q'` to `-x(t)` at each event instead of `advanced_qss.py`'s tangential `q` update `q[:] = x[:order]`).

### P2 & P3 Findings

6. **`M7-C-006` (P2) -- `ch11` RK4 Value Typo (`3.62e-10` vs `3.67e-10`) & `rhs_vertrag.cpp` Symbol Rename**
   - `ch11_softwarearchitektur.tex:149,314` states `|y_100 - e^-2| approx 3.62e-10`, whereas `solve_ivp` and `labs/core_bachelor/experiments/rk4_vertrag.py` produce `3.670e-10` (`3.6696e-10`).
   - `ch11` lines 253-293 (`Auszug aus argesim_benchmarks/kernels/rhs_vertrag.cpp`) renames `check_const_invariance_and_zero_alloc` to `check_const_and_zero_alloc` and omits `operator delete` overloads.

7. **`M7-C-007` (P2) -- `ch15` `T_rest_switch` 3 ns Discrepancy & `fig_II_05` Legend Contradiction**
   - `ch15_ereignislokalisierung_hybrid.tex:249` lists `7,874510844 s` for the 56th contact, whereas executing the exact listing on lines 219-222 yields `7.874510841 s`.
   - `generate_band2_figures.py:599` writes `g(a)*g(b) < 0` in the `fig_II_05` panel A legend despite `ch15` lines 28 and 263 explicitly warning that product sign tests underflow.

8. **`M7-C-008` (P3) -- `ConservativePdesEngine` Finite `10**12` Horizon Sentinel**
   - `nsa_devs/pdes.py:563-565` uses `HyperTime.at(10**12)` as an upper bound for source LPs when `until is None`, which would deadlock if an unbounded simulation ever reached `macro >= 10**12`.

---

## 4. Solver & Test Integrity Checklist

| Component | Verdict | Evidence |
|---|---|---|
| Explicit & Embedded ODE (`explicit.py`, `embedded23.py`) | PASS | Order 1/3/4/5 verified; Kvaerno ESDIRK 3/2a order conditions hold to `~1e-16`; FSAL counts `1 + (s-1)*(acc+rej)` verified. |
| Roots (`roots.py` vs `ereignis.py`) | PARTIAL (P0) | `roots.py` passes `R89-K-01`, `R90-K-01`, 3-ULP, `EventBracket`. `ereignis.py` in `labs/core_bachelor` and `Laborquellen.zip` fails `R90-K-01` by `2**-55` (`M7-C-001`). |
| DAE & RATTLE (`dae.py`, `generate_band2_figures.py`) | PARTIAL (P0) | `dae.py` RATTLE passes `4.44e-16` residual & reversibility; CasADi IDAS skipped cleanly when absent. `generate_band2_figures.py:482` has Baumgarte sign bug (`M7-C-002`). |
| QSS / LIQSS / mLIQSS / eLIQSS / CheQSS / LIQSS-BDF | PASS | `O(N)` `_apply_modified_pairs` verified on `N=200, 1024`; Sturm chains & subnormal scaling verified; `benchmark_qss_variants.py` matches `ch18` table. |
| Calendars & PDES (`calendars.py`, `pdes.py`) | PASS (P3) | All 7 calendars match `DesScheduler` on 650-op randomized stress tests; CMB & Time Warp (aggressive + lazy) match sequential PDES traces (`M7-C-008` sentinel note). |
| C++20 Kernels (`cavity_d2q9`, `gruppen_qss34`, `rhs_vertrag`, `calendar_bench`) | PASS | Compile cleanly with `-std=c++20 -O2 -Wall -Wextra -Werror -pedantic`; AoS/SoA parity `< 1e-12`, `allocs=0`, Poisson residual `< 1e-10`. |
| Test Integrity (`tests/test_*.py`) | PARTIAL (P0) | Numerical suite tolerances are rigorous (no artificial weakening); only gap is `pruefen.py`/`test_print_lab_brent.py` missing the `R90-K-01` check on `ereignis.py`. |
