# Reviewer A (Mathematischer Gutachter) -- Pass 3 Final Signoff Report (M7)

- **Reviewer Role**: Reviewer A -- Mathematical Reviewer (`dim_01_math`, `dim_07_consistency`, `dim_13_sci_rigor`)
- **Pass**: Pass 3 (Final Mathematical Signoff on commit `06a3f49`, branch `rev/m7-reviews-and-release`, PR #105)
- **Repository Root**: `/home/lstenzel/argesim-hyperposition-benchmarks`
- **Pass-3 Verdict**: **`PASS`** (`0` open findings across `M7-A-001` .. `M7-A-008`; all Pass-1/Pass-2 repairs plus `PR#100-3`, `PR#100-4`, `PR#103-3`, and `PR#104-4` independently verified exact.)

---

## 1. Final Signoff Table (`M7-A-001` .. `M7-A-008`)

| Finding ID | Sev | Location | CSV Status | Pass-3 Verification Evidence |
|---|---|---|---|---|
| `M7-A-001` | P1 | `band2/ch18_liqss_stiff_qss.tex:310-312` | `verified` | `ex:II_8_4` consistently uses `a_{11} < 0` and states `p'' + a_{11} p' = a_{11} x' - 2 q_2`, matching `sol:II_8_4`. **Signed off.** |
| `M7-A-002` | P1 | `appendices/appE_band1_loesungen.tex:87` | `verified` | `sol:I_6_4` exact rational `p(4/9) = 1104/729 = 368/243 ~ 1.514403`, matching `sol:II_2_3`. **Signed off.** |
| `M7-A-003` | P1 | `band1/ch03:266` <-> `appendices/appC:292-333` | `verified` | `sec:appC_sobolev_spur` proves `|u(0)| <= L^{-1/2}||u||_{L^2} + sqrt(L)||u'||_{L^2}` (`H_0^1 = ker(gamma_0)`), cross-linked from `ch03:266`. **Signed off.** |
| `M7-A-004` | P2 | `band2/ch21:244-251`, `band3/ch27:41-46` | `verified` | Auxiliary LBM ODE `\dot{f} = (G(f)-f)/\Delta t` (`594,441` populations, `2.6e-15 U` vs `13.12%`) restored in both `ch21` and `ch27`. **Signed off.** |
| `M7-A-005` | P2 | `band2/ch21_pde_lbm_solver.tex:375-381` | `verified` | `bsp:II_11_scaling` explicitly shows `dt = (H/L)*(U_L/U_phys) = 5e-4 s` and `T/dt = L/U_L = 2000`. **Signed off.** |
| `M7-A-006` | P3 | `band3/ch30_neural_operators.tex:195` | `verified` | `bsp:III_8_dft_modal` intermediate values `cosh(omega*T) ~ 1.134944`, `sinh(omega*T)/omega ~ 0.417836` reproduce `E_{11}..E_{12}` exactly. **Signed off.** |
| `M7-A-007` | P3 | `ch31:147`; `appE_band1:49,193` | `verified` | `ch31:147` caption (`165%--286%`) and `appE_band1` 6-digit values (`0.970686`, `1.419195`, `0.00169198`) verified exact; remaining `ch33:283` item tracked and closed via `M7-A-008`. **Signed off.** |
| `M7-A-008` | P3 | `band3/ch33_mpc_kranregelung_c13.tex:283` | `verified` | `ch33:283` (`fehlerquelle` #3) now prints `$2{,}163\,\unit{rad}$ Pendeln`, matching `ch33:143` (`2,163 rad`) and `ch33:262` (`2.1629`). `pdftotext` confirms `(2,163 rad Pendeln)` in both `ARGESIM_Band_III_Anwendungen.pdf` (line 9184) and `ARGESIM_SOLVER_STUDY.pdf` (line 29084) with zero occurrences of `2,146`. **Signed off.** |

---

## 2. Independent Verification of PR #104-4, PR #100-3/4, and PR #103-3

1. **`PR#104-4` (`ch17_qss_hoeherer_ordnung.tex:424` `ex:II_7_3` & `appE_band2_loesungen.tex:66-93` `sol:II_7_3`)**:
   - Matrix `A = [[-2, 1], [0, -3]]` gives `||A||_inf = 3` and `e^{At} = [[e^{-2t}, e^{-2t} - e^{-3t}], [0, e^{-3t}]]`.
   - For all `t >= 0`, row 1 sum is `e^{-2t} + (e^{-2t} - e^{-3t}) = 2 e^{-2t} - e^{-3t} >= e^{-3t}` (row 2 sum) and `<= 2 e^{-2t}`, establishing the exact unweighted max-norm semigroup bound `||e^{At}||_inf = 2 e^{-2t} - e^{-3t} <= 2 e^{-2t}` (`M = 2, gamma = 2`).
   - Counter-proof for why `M = 1, gamma = 2` fails in unweighted max-norm is explicit and exact: `e^{-2t} - e^{-3t} > 0` for all `t > 0`, hence `||e^{At}||_inf > e^{-2t}` (e.g., at `t = 1`: `0.220883 > 0.135335`).
   - With `dq = 0.04`, asymptotic bounds from `satz:II_7_global_error` (`eq:II_7_err_vector`) yield `limsup ||x - y||_inf <= (M ||A||_inf / gamma)*dq = (2*3/2)*0.04 = 0.12` and `limsup ||q - y||_inf <= (3 + 1)*0.04 = 0.16`. **Exact.**

2. **`PR#100-3` & `PR#100-4` (`argesim_benchmarks/solvers/dae.py:112-155` `solve_rattle_pendulum`)**:
   - **`PR#100-3` (`acc_from`)**: Computes the consistent index-1 Lagrange constraint multiplier `lam = (pos . raw + ||vel||^2) / ||pos||^2` with `raw = (-drag * vx, -g - drag * vy)` and records `acc = raw - lam * pos` in `derivs` at `t = 0` and every accepted step. Independent Python execution (`t_bound=1.000000000000001, step=0.1, damping=0.2`) confirms `|q . a + v . v| = 8.88e-16` and `max_residual = 2.78e-16`.
   - **`PR#100-4` (endpoint snapping)**: `if nominal_next >= t_end or (t_end - nominal_next) <= 1.0e-12 * nominal_h: next_t = t_end` cleanly eliminates `O(1e-15)` sliver final steps (`10` steps total instead of an extra machine-epsilon sliver step), preventing time-advance stalls while hitting `t_bound` exactly. **Exact.**

3. **`PR#103-3` (`ConformalUQCalibrator` in `argesim_benchmarks/solvers/sciml/operators.py:543-613`)**:
   - Calibrates strictly over `n = y.shape[0]` independent calibration samples (never inflating `N` by flattening grid pixels), supporting `mode='sample_max'` (per-sample supremum score -> simultaneous field-level coverage `>= 1 - alpha`) and `mode='pixel_wise'` (coordinate-wise quantile over independent calibration samples).
   - Computes exact finite-sample rank `k = math.ceil((n + 1) * (1.0 - self.alpha))` and selects sorted order statistic `[k - 1]`. For `N_cal = 19, alpha = 0.10`, `k = ceil(20 * 0.90) = 18` (`index 17`), giving `P(Y_{n+1} in C(X_{n+1})) >= 18/20 = 0.90`. Rejects `k > n` unless `allow_insufficient=True` (`N_cal >= ceil((1 - alpha)/alpha)`). **Exact.**

---

## 3. Final Before-vs-After Scorecard (`1--10`)

| Dimension | Baseline (`f9b70c0`) | Pass 1 | Pass 2 | Final Pass 3 | Objective Metric Justification |
|---|---:|---:|---:|---:|---|
| **1. Mathematical quality (`dim_01_math`)** | `6.5` | `8.7` | `9.6` | **`9.7 / 10`** | `0` open findings (`M7-A-001..008` all `verified`); `PR#104-4` unweighted semigroup proof (`M=2, gamma=2`, `0.12`/`0.16`) exact; `PR#100-3/4` `dae.py` acceleration constraint (`8.88e-16`) & endpoint snapping exact; `PR#103-3` finite-sample conformal rank exact. |
| **7. 3-volume consistency (`dim_07_consistency`)** | `5.0` | `8.7` | `9.5` | **`9.6 / 10`** | All 4 canonical PDFs (`164p/172p/185p/481p`) synchronized; `ch03:266 <-> sec:appC_sobolev_spur` resolves to Band III Sec. C.2.4; `M7-A-008` (`2,163 rad`) unified across `ch33:143, 262, 283` and rebuilt Band III & Gesamtausgabe PDFs. |
| **13. Scientific rigor (`dim_13_sci_rigor`)** | `7.0` | `9.3` | `9.4` | **`9.6 / 10`** | `0` open findings; 100% Semantic Old-to-New migration (`Grundlagen`, `Kap 1-8`, `Anhang B`); `ConformalUQCalibrator` enforces independent-sample finite-sample calibration; `ch21`/`ch27` auxiliary LBM ODE caveat and `ch14` Baumgarte/RATTLE parity exact. |
