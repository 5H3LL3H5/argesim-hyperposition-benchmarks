# Reviewer A (Mathematischer Gutachter) -- Pass 2 Independent Verification Report (M7)

- **Reviewer Role**: Reviewer A -- Mathematical Reviewer (`dim_01_math`, `dim_05_completeness`, `dim_13_crossrefs`, `dim_04_sci_rigor`)
- **Pass**: Pass 2 (Independent Post-Fix Verification Review on `rev/m7-reviews-and-release`)
- **Repository Root**: `/home/lstenzel/argesim-hyperposition-benchmarks`
- **Pass-2 Verdict**: `CHANGES REQUESTED` (All P1 and P2 findings `M7-A-001`..`M7-A-005`, `M7-A-006`, and all sibling mathematical repairs `C01`/`C05`/`C21`/`Baumgarte` are **VERIFIED FIXED**; 1 unfixed P3 sub-item of `M7-A-007` remains in `ch33_mpc_kranregelung_c13.tex:283` and rebuilt Band III/Gesamtausgabe PDFs, logged as `M7-A-008` in `m7_pass2_A.csv`.)

---

## 1. Per-Finding Verification Table (`M7-A-001` .. `M7-A-007`)

| Finding ID | Sev | Location | Pass-2 Status | Independent Verification Evidence (Sources & Rebuilt PDFs) |
|---|---|---|---|---|
| `M7-A-001` | P1 | `band2/ch18_liqss_stiff_qss.tex:310-312` | **VERIFIED FIXED** | `ex:II_8_4` now consistently defines `x' = a_{11} q + u_0` (`a_{11} < 0`), `d_0 = a_{11} x_0 + u_0 > 0`, and `p'' + a_{11} p' = a_{11} x' - 2 q_2`, matching `appE_band2_loesungen.tex:149` (`sol:II_8_4`) exactly without `+\dots`. |
| `M7-A-002` | P1 | `appendices/appE_band1_loesungen.tex:87` | **VERIFIED FIXED** | `sol:I_6_4` now computes `p(4/9) = 32/9 - 208/81 + 384/729 = 1104/729 = 368/243 ~ 1.514403`, matching `sol:II_2_3` and Python rational arithmetic. Confirmed present in `ARGESIM_SOLVER_STUDY.pdf` text layer (`1104`, `368`). |
| `M7-A-003` | P1 | `band1/ch03:266` <-> `appendices/appC:292-333` | **VERIFIED FIXED** | `appC_beweise_vertraege.tex` adds Section `sec:appC_sobolev_spur` (`Sobolev-Raeume H^1(0,L), H_0^1(0,L) und eindimensionaler Spursatz`) with `satz:appC_spursatz`, proving `|u(0)| <= L^{-1/2}||u||_{L^2} + sqrt(L)||u'||_{L^2}` via Cauchy-Schwarz and `C^1` density (`H_0^1 = ker(gamma_0)`). `ch03:266` cleanly cross-references `\volref[Anhang~C]{III}{sec:appC_sobolev_spur}`, confirmed resolved to Band III, Sec. C.2.4 (p. 384) in `ARGESIM_SOLVER_STUDY.pdf`. |
| `M7-A-004` | P2 | `band2/ch21:244-251`, `band3/ch27:41-46` | **VERIFIED FIXED** | Both `ch21` (`subsec:II_11_hilfs_ode`, `eq:II_11_aux_ode`) and `ch27` (`eq:III_5_lbm_aux_ode`) restore the legacy Kap. 8 continuous auxiliary ODE `\dot{f} = (G(f)-f)/\Delta t` across `594,441` D2Q9 populations (`2.6e-15 U` 4-tick Euler parity vs `13.12%` continuous deviation after 1 tick). Confirmed in `ARGESIM_SOLVER_STUDY.pdf` text layer. |
| `M7-A-005` | P2 | `band2/ch21_pde_lbm_solver.tex:375-381` | **VERIFIED FIXED** | `bsp:II_11_scaling` removes the malformed ratio and ellipsis, explicitly computing `dt = (H/L)*(U_L/U_phys) = (10^{-2}/100)*(0.05/0.01) = 5e-4 s` and `T/dt = L/U_L = 100/0.05 = 2000`. |
| `M7-A-006` | P3 | `band3/ch30_neural_operators.tex:195` | **VERIFIED FIXED** | `bsp:III_8_dft_modal` Part 2 now prints `cosh(omega*T) ~ 1.134944` and `sinh(omega*T)/omega ~ 0.417836`, matching `omega = 1.284589` at `T = 0.4` and exactly reproducing `E_{11}=0.5351233`, `E_{22}=0.4299266`, `E_{12}=0.2220552`. Confirmed in `ARGESIM_SOLVER_STUDY.pdf`. |
| `M7-A-007` | P3 | `ch31:147`; `ch33:283`; `appE_band1:49,193` | **PARTIAL (1 SUB-ITEM OPEN -> `M7-A-008`)** | `ch31:147` caption is fixed to `165%--286%`. `appE_band1_loesungen.tex:49` (`0.8^{0.4/3} = 0.97068577 -> 0.970686`, `prod = 1.4191953 -> 1.419195`) and line `193` (`0.01/(6*0.99^{1.5}) = 0.00169198`) are exact. **Unfixed defect:** `book/canonical/band3/ch33_mpc_kranregelung_c13.tex:283` (`fehlerquelle` #3) still prints `2,146 rad` (`2,146 rad Pendeln` in `ARGESIM_SOLVER_STUDY.pdf` line 29042 of `pdftotext`) instead of `2,163 rad` (`2.1629` in `ch33:143, 262`). Reopened as `M7-A-008` in `m7_pass2_A.csv`. |

---

## 2. Independent Verification of Sibling Mathematical Repairs

All requested mathematical repairs from sibling reviewers were independently recomputed via Python/SciPy (`double precision`) and verified against current TeX sources:

1. **C01 Linear Conservation Invariant (`3r + 2m + f`)**:
   - `ch24_argesim_klassische_systeme.tex:31-35` (`eq:III_2_c01`), `appB_argesim_katalog_migration.tex:132-139`, and `appE_band3_p1_loesungen.tex:178-185` (`sol:III_2_5`) are 100% mutually consistent: `d/dt(3r + 2m + f) = 3(-gamma_r r + k_r m f) + 2(gamma_r r - gamma_m m + k_f f^2 - k_r m f) + (gamma_r r + 2 gamma_m m - k_r m f - 2 k_f f^2 - L_loss f + P) = P - L_loss f`, and `M(0) = 3*84.99 + 2*1.674 + 9.975 = 268.293`. Exact.
2. **C05 Stiff Hysteresis Switch**:
   - `ch24:50-62, 163-174`, `appB:158-160`, and `sol:III_2_1` (`appE_band3_p1:100-107`) verified exact: `y1' = a(y2 + c2 - y1)`, `y2' = b(c4 - y2)`, `h_max^Euler = 2/(2.7e6) = 0.74074 us` (`4,725,000` steps over `3.5 s`), `h_max^DOP54 = 3.306568/(2.7e6) = 1.224655 us` (`2,857,949` steps), and SciPy `Radau` integration confirms `t_1 = 1.10830617 s`. Exact.
3. **C21 Shockley-Diode Fold (`0 < b < b_turn`)**:
   - Canonical parameter set (`R_2 = 20 Ohm, I_S = 1e-8 A, U_T = 0.026 V`) in `ch24:117-123, 200-213`, `appB:248`, and `sol:III_2_5`: `z_* = 0.026*ln(130000) = 0.306158 V`, `b_turn = z_* - U_T + R_2 I_S = 0.280158 V`; for `0 < b < b_turn` at `b = 0.20 V`, Brent root solving confirms both branches `0.200446 V` and `0.352082 V` and `|b| < 0.05960 V => z < 0.1 V`.
   - Exercise `ex:III_2_4` / `sol:III_2_4` (`R_2 I_S = 1e-6 A, U_T = 0.025 V` in `ch24:353` & `appE_band3_p1:164-172`): `exp(z_*/U_T) = 25000`, `z_* = 0.025*ln(25000) = 0.253166 V`, `b_turn = 0.253166 - 1e-6*(25000 - 1) = 0.228167 V`. Exact.
4. **Baumgarte Stabilization & RATTLE (`ch14` `tab:II_4_experiment` & `fig_II_04`)**:
   - Re-running `fig_04_dae_init_baumgarte` components (`_baumgarte_pendulum` and `solve_rattle_pendulum` for `h = 0.04 s, T = 10.0 s`) matches `ch14_dae_solver_zwangsbedingungen.tex:275-278` to every printed significant digit:
     - Index-1 RK4: `max|g| = 9.08e-03`, `max|gdot| = 1.83e-03`, `max|dE| = 1.19e-01`
     - Baumgarte (`alpha=beta=5`): `max|g| = 2.43e-05`, `max|gdot| = 1.60e-04`, `max|dE| = 1.63e-03`
     - Baumgarte + inconsistent start `v0=(0.12, 0)`: `max|g| = 8.83e-03`, `max|gdot| = 1.20e-01`, `max|dE| = 1.59e-01`
     - RATTLE: `max|g| = 3.33e-16`, `max|gdot| = 4.44e-16`, `max|dE| = 5.79e-02`. Exact.

---

## 3. Semantic Old-to-New Completeness & Rebuilt PDF Check

- **Semantic Old-to-New Status (`Grundlagen`, `Kapitel 1-8`, `Anhang B`)**: **100% Complete**. Both Pass-1 omissions (`Grundlagen G.7.2` Sobolev/trace theorem `M7-A-003` -> `sec:appC_sobolev_spur`; `Kapitel 8` continuous auxiliary LBM ODE `M7-A-004` -> `subsec:II_11_hilfs_ode` & `eq:III_5_lbm_aux_ode`) are now completely restored with cross-references and proofs.
- **Rebuilt PDFs Verified**:
  - `docs/ARGESIM_Band_I_Grundlagen.pdf`: 164 pages (`1.7 MB`)
  - `docs/ARGESIM_Band_II_Solvertechnik.pdf`: 172 pages (`1.7 MB`)
  - `docs/ARGESIM_Band_III_Anwendungen.pdf`: 185 pages (`1.8 MB`)
  - `docs/ARGESIM_SOLVER_STUDY.pdf`: 481 pages (`7.1 MB`)
  - Spot-checked TOC and formulas in `ARGESIM_SOLVER_STUDY.pdf` confirm `C.2.4 Sobolev-Raeume H^1(0,L), H_0^1(0,L) und eindimensionaler Spursatz` (p. 384), `1104/729 = 368/243`, `594 441` / `13,12 %`, `1,134944`, `165 %--286 %`, while exposing the remaining unfixed `2,146 rad` at `pdftotext` line 29042 (`ch33:283`).

---

## 4. Before-vs-After Scorecard Evaluation (1--10)

| Dimension | Baseline (`f9b70c0`) | Pass 1 | Pass 2 | Metric Justification |
|---|---:|---:|---:|---|
| **1. Mathematical quality (`dim_01_math`)** | `6.5 / 10` | `8.7 / 10` | **`9.6 / 10`** | `0` open P0/P1/P2 math findings (`M7-A-001`, `M7-A-002`, `M7-A-005`, `M7-A-006` all verified fixed; `C01`/`C05`/`C21`/`Baumgarte` exact; Sobolev trace theorem restored in `appC`). Clears `>= 9.0 / 10` rubric criterion. |
| **7. 3-volume consistency (`dim_07`)** | `5.0 / 10` | `8.7 / 10` | **`9.5 / 10`** | Canonical sources build all 4 PDFs cleanly (`164p/172p/185p/481p`); `ch03:266 <-> sec:appC_sobolev_spur` resolves to Band III Sec. C.2.4 (p. 384); Band I (`sol:I_6_4`) and Band II (`sol:II_2_3`) match identically (`368/243`). Clears `>= 9.0 / 10`. |
| **13. Scientific rigor (`dim_13` / `dim_04_sci_rigor`)** | `7.0 / 10` | `9.3 / 10` | **`9.4 / 10`** | Complete semantic Old-to-New migration (`100%`), `ch31:147` OOD range reconciled, `ch14` table/figure bit-accurate against solver kernel, `ch21`/`ch27` auxiliary LBM ODE caveat restored. Held `0.2` below `9.6` solely by leftover P3 `2,146 rad` in `ch33:283` (`M7-A-008`). |
