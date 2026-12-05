# M9 Independent Challenger Gate Report (`LB-01..LB-09` & `LB-05` ARGESIM C13)

- **Role:** Independent Cold-Start M9 Challenger (`teamwork_challenger`)
- **Repository:** `/home/lstenzel/teamwork_projects/argesim_hyperposition_benchmarks`
- **Branch / Commit:** `rev/m9-leitbeispiele` @ `bd912e3e96c481301ee055e0d4c95d04e9975641` (baseline `2af039d`)
- **Verdict:** **`CHALLENGE_PASS_OPEN_PDF_GATE`**

## 1. Sequential Gate & Sanity Checks

| Check | Command | Outcome | Notes |
|---|---|---|---|
| ASCII hygiene | `python3 scripts/check_ascii.py` | **PASS** (exit 0) | 2323 files checked (317 legacy allowlisted) |
| Didactic Gate G-DID-04 | `python3 tools/review_workflows/run_didactic_gates.py --gate G-DID-04 --json` | **PASS** (exit 0) | `complete_threads = 9`, `specs_loaded = LB-01..LB-09`, `errors = []` |
| W02 live repo | `python3 tools/review_workflows/w02_leitbeispiel_continuity.py --root . --require-specs --json` | **PASS** (exit 0) | 9/9 complete threads, 0 gap findings |
| W02 tamper falsification | Removed LB-05 keywords (case-insensitive) from `ch04` in `$TMPDIR` copy | **FAILS AS EXPECTED** (exit 1) | `status = gap_detected`, `complete_threads = 8`, finding `W02-LB-05-I_4` |
| Targeted unit tests | `python3 -m unittest tests/test_preface_pendulum_hook.py tests/test_pr106_codex_energy.py tests/test_v11_workflows_and_state.py -v` | **PASS** (exit 0) | 25/25 tests passed in 4.145 s |

## 2. Cross-Volume LaTeX Labels, References & Learning Maps

### 2.1 Label Uniqueness & M9 Reference Resolution (`git diff 2af039d..bd912e3`)
- **Master label uniqueness (balanced-brace extraction across `\label` and `\bookfigure`):**
  - `band1_grundlagen.tex`: 18 `.tex` files, 411 unique labels, **0 duplicates**.
  - `band2_solvertechnik.tex`: 20 `.tex` files, 414 unique labels, **0 duplicates**.
  - `band3_anwendungen.tex`: 23 `.tex` files, 548 unique labels, **0 duplicates**.
  - `gesamtausgabe.tex`: 48 `.tex` files, 1305 unique labels, **0 duplicates**.
- **M9 diff reference audit:** 116 direct reference macros (`\kapref`, `\ref`, `\eqref`, `\abbref`, `\tabref`, `\glref`, `\abschnref`, `\algref`, `\bspref`, `\defref`, `\satzref`, `\aufgref`) and 136 `\volref` macros added or updated in `book/canonical/`:
  - **0 dangling references**, **0 cross-volume direct (non-`\volref`) references**, **0 `\volref` band mismatches**.
- **Full-corpus master check:** 0 unguarded broken references across all 4 master documents (`appB_argesim_katalog_migration.tex:102` uses `\ifgesamtausgabe\kapref{app:F}\else Anhang~F\fi`, which is safely guarded for standalone Band III).
- **LB-01..LB-09 JSON cited labels:** Every label-shaped token in `LB-01.json` (46), `LB-02.json` (40), `LB-03.json` (32), `LB-04.json` (41), `LB-05.json` (28), `LB-06.json` (33), `LB-07.json` (50), `LB-08.json` (48), and `LB-09.json` (51) resolves in `book/canonical/` (**0 missing**).

### 2.2 Learning Maps (`fig_LB_01_map`..`fig_LB_09_map`)
- All 9 PDFs (37,312..38,683 bytes) and 9 SVGs exist in `book/figures/common/`.
- All 9 figures are registered in `docs/quality/didactic_excellence/figure_audit/learning_maps_registry.json`, `book/figures/figure_registry.csv`, `book/figures/figure_registry_band0_maps.csv`, and `docs/quality/grand_revision/traceability/manifests/m9_fig_maps.json`.
- All 9 are embedded via `\bookfigure[0.96]{../../figures/common/fig_LB_XX_map.pdf}{...}{fig:LB_XX_map}` with non-empty German captions (308..374 chars):
  - `fig_LB_01_map`: `band1/ch02_phaenomene_zu_modellen.tex:286`
  - `fig_LB_02_map`: `band2/ch14_dae_solver_zwangsbedingungen.tex:192`
  - `fig_LB_03_map`: `band2/ch13_implizit_jacobi_linear.tex:153`
  - `fig_LB_04_map`: `band1/ch08_dae_zwangsbedingungen.tex:244`
  - `fig_LB_05_map`: `band3/ch33_mpc_kranregelung_c13.tex:159`
  - `fig_LB_06_map`: `band2/ch19_ereigniskalender_scheduler.tex:206`
  - `fig_LB_07_map`: `band1/ch10_pde_mol_auswahl.tex:212`
  - `fig_LB_08_map`: `band3/ch27_stroemung_kavitaet_cp2.tex:124`
  - `fig_LB_09_map`: `band3/ch34_methodenwahl_forschungsfragen.tex:190`
- All 4 master `.tex` files include both `book/canonical/band*/` and `book/figures/common/` in `\graphicspath`, ensuring standalone Band I/II/III and Gesamtausgabe resolution.

## 3. Empirical, Mathematical & Boundary Verification (`LB-01`, `LB-04`, `LB-05`)

### 3.1 `LB-01` (Damped Harmonic Oscillator & CP1/CP2 Ensembles)
- **Undamped single-step Euler energy drift (`m=1.0, k=4.0, q0=0.10 m, v0=0, h=0.1 s`):** `E0 = 0.020000 J`, `v1 = -0.0400 m/s`, `E1 = 0.020800 J`, `dE = +0.000800 J (+4.00%)`. Exact match.
- **Nominal Band I/II oscillator (`m=2.0, c=1.5, k=8.0`):** `omega_0 = 2.0000 rad/s`, `zeta = 0.1875`. Exact match.
- **CP1/CP2 Monte Carlo parameters (`cp1_parallel.py`, `cp2_parallel_and_distributed.py`, `ch31`):** `mass = 450.0 kg`, `stiffness = 9000.0 N/m`, `cp1_task_a_ivp(1000.0)` gives `rhs(0, (0.1, 0.0)) = (0.0, -2.0)` (`-9000*0.1/450`), and `c_krit = 2*sqrt(450*9000) = 4024.9224 N*s/m` (matching `ch31` `4024.9 N*s/m`). `LB-01.json` accurately flags the `appB.14` text typo `m=250` vs `m=450` in code.

### 3.2 `LB-04` (Pendulum Preface Hook & ARGESIM C07)
- **Elliptic-integral exact period `T(phi_0) = 4*sqrt(l/g)*K(sin^2(phi_0/2))` (`l=1.0, g=9.81`):**
  - `T_0 = 2.006067 s`; `T(5 deg) = 2.007022 s`; `T(15 deg) = 2.014694 s`; `T(30 deg) = 2.040990 s`; `T(60 deg) = 2.152875 s` (`(T-T0)/T = +6.819%`, `(T-T0)/T0 = +7.318%`). Exact match to `00_frontmatter.tex` and `ch01`.
- **C07 constrained pendulum (`c07_constrained_pendulum.py`):**
  - `C07Parameters`: `m=1.02`, `l=1.0`, `l_p=0.7`, `l_s=0.3`, `l/l_s = 10/3 = 3.333333`, `phi_p = -pi/12` (Task A/C) and `-pi/24` (Task B).
  - Undamped (`d=0.0`) energy conservation across 6 pin hits & releases on `[0, 5 s]`: `max|E - E0| = 7.091e-08 J` with exact angular-velocity jump ratios `3.333333333333` (`long -> short`) and `0.3` (`short -> long`).
  - `c07_task_c()`: `phi_dot_0 = -2.1846992944 rad/s`, Hermite turning-point `|min(phi) + pi/2| = 1.793e-10 < 1e-9`.
- **RATTLE Cartesian DAE (`solve_rattle_pendulum`, `h=0.04 s, T=10 s`):** `max|r-1| = 4.441e-16 m`, `max|g| = 3.331e-16 m^2`, `max|q^T v| = 1.110e-16`.

### 3.3 `LB-05` (ARGESIM C13 Crane: Lagrange, DAE, Linearization, Hybrid Events, QSS & MPC)
- **Euler-Lagrange & Cartesian Index-3/Index-1 DAE (`ch02`, `ch08`, `c13_crane.py`) under nominal and extreme/adversarial states:**
  - Book point probe `(1.0, 0.5, -pi/6, -0.2, 160.0), fd=-800`: `M_xc = 35.0000 kg`, `xc_dd = -13.572445 m/s^2`, `al_dd = 1.946177 rad/s^2`, `lambda = 118.1898 N/m`, `F_Seil = 590.95 N`, `res_EL = 1.776e-15`, `res_DAE = 1.776e-15`.
  - Static equilibrium `(alpha=0)`: `lambda = 196.2000 N/m`, `F_Seil = 981.00 N`, `res_EL = 0.0`, `res_DAE = 5.684e-15`.
  - Extreme sway `(alpha=pi/4, ald=1.5, fc=-160, fd=850)`: `M_xc = 60.0000 kg`, `res_EL = 3.553e-15`, `res_DAE = 1.776e-14`.
  - Horizontal cable `(alpha=pi/2, ald=-2.5, fc=120, fd=-1000)`: `M_xc = 110.0000 kg`, `res_EL = 0.0`, `res_DAE = 2.542e-14`.
  - Near-inverted `(alpha=0.95*pi, ald=0.5, fc=50, fd=200)`: `lambda = -143.0408 < 0` (correctly indicating slack/compressive regime), `res_EL = 3.553e-15`, `res_DAE = 3.553e-15`.
- **Linearization, ZOH & PBH (`ch04`, `ch17`, `ch32`, `crane_c13.py`):**
  - Central finite-difference Jacobian of `c13_nonlinear_rhs` matches `c13_linear_matrices` within `1.047e-11`; every `A_c` entry in `ch04` (`-0.05, 98.1, 0.1, 0.009998, -21.582, -1e-5, -0.02, -4.0, 0.002`) matches.
  - `omega_sway = 4.645643 rad/s`, `T_sway = 1.352490 s`; `eig(A_c) = {0, -0.00455459, -0.02272771 +/- 4.6455653j, -4.0}`.
  - ZOH `eig(A_d)` at `dt=0.1 s`: `{1.0, 0.99954464, 0.89199074 +/- 0.44700927j, 0.67032005}`.
  - PBH ranks, singular values, and condition numbers in `ch32`:
    - 5D `(A, B)`: `rank=5`, `cond=2.2833e6`, `sigma_min_PBH=1.3812e-4`.
    - 5D `C1 (x_c only)`: `rank=5`, `cond=7.1665e5`, `sigma_min_PBH=2.8279e-4`.
    - 5D `C2 (x_c, alpha)`: `rank=5`, `cond=1.0009e4`, `sigma_min_PBH=8.0049e-4`.
    - 6D `C1`: `rank=6`, `cond=2.2019e7`, `sigma_min_PBH=1.9533e-4`.
    - 6D `C2`: `rank=6`, `cond=1.7417e5`, `sigma_min_PBH=1.9540e-4` (126x better conditioned).
- **Cartesian DAE drift study (`ch14`, `[0, 15 s]`, `RK4 h=0.01 s`):**
  - Unstabilized Index-1: `max_eps = 2.293e-07 m`, `max|gdot| = 1.739e-07`, `xc(15) = -47.507737 m`.
  - Baumgarte (`alpha=beta=10`): `max_eps = 1.933e-08 m`.
  - M-orthogonal projection: `max_eps = 8.882e-16 m <= 1e-12 m` (machine epsilon, book notes `1.776e-15 m`), `xc(15) = -47.507737 m` (`h=0.01`) and `-47.507738 m` (`h=0.005`, matching minimal nonlinear ODE `-47.507738 m`).
- **Task A impulse balance & Task C emergency boundary (`ch15`, `ch17`, `c13_crane.py`):**
  - `solve_c13_task_a(-750/-800/-850)`: linear `(299.361523, -0.005707, -299.372937)` and nonlinear `(299.361204, -0.005996, -299.373240)`.
  - Unsplit `fd=-800`: `rk45 (max_step=10)` rejects 2827 steps and yields `xl(2000) = 0.03030 m`; `rk4 (h=0.13)` yields `xl(2000) = 6.913 m`. Exact match to `ch15`.
  - Linear `t=15 s` state (`fd=-800`): `xc = -47.644422 m`, `alpha = -0.095794 rad`, `fc = 160.0 N`, horizontal momentum `-16.129665 N*s`. Exact match to `ch17`.
  - `c13_task_c_study()`: `emergency_stop` triggers at `t = 7.70 s` (`idx = 77`, `x_c = 5.0560 m > 5.0 m`), stays locked for 524 steps, and brakes `v_c` from `1.8571 m/s` to `-0.0038 m/s` in one `0.1 s` cycle. Exact match to `ch15`.
- **Closed-loop LQR, Offset-free MPC & 3x Surrogate Fallback (`ch33`, `crane_c13.py`):**
  - `K_LQR = [201.2295, 233.8581, 1410.4397, 765.2605, 1.5035]`, closed-loop poles `{0.5311, 0.6999 +/- 0.3673j, 0.9461 +/- 0.0958j}`. Exact match.
  - Constant disturbance `f_d = -40 N` (`t >= 8 s`): `Standard-MPC` steady-state offset `0.4954 m` vs `OffsetFree-MPC` `0.0020 m` (`d_hat_end = -39.78 N`). Exact match.
  - 3x payload mismatch (`pulse f_d = -120 N` on `[12, 13] s`): unguarded `max|alpha| = 2.1629 rad` (`ss_offset = 6.6009 m`); guarded fallback bounds `max|alpha| = 0.210082 rad` (`217` fallbacks, `ss_offset = 0.010060 m`) at `residual_threshold = 0.05` and `max|alpha| = 0.193974 rad` (`216` fallbacks, `ss_offset = 0.010033 m`) at `residual_threshold = 0.15`.

## 4. Non-Blocking Metadata Observations (`LB-05.json` only)

No reproducible failures were found in `book/canonical/`, `book/masters/`, `book/figures/`, `argesim_benchmarks/`, or `tools/review_workflows/`. Two minor metadata discrepancies exist solely inside `docs/quality/didactic_excellence/leitbeispiele/LB-05.json` (recommended for cleanup in a follow-up sweep, non-blocking for the PDF build gate):

1. **M9-CHAL-01 (`LB-05.json` lines 57, 125, 167, 184 -- surrogate threshold vs study metrics):** `LB-05.json` pairs `"surrogate_residual_threshold": 0.15` (the default parameter of `build_c13_surrogate_mpc` in `crane_c13.py:356`) with `max|alpha| = 0.210 rad`, which comes from `argesim_benchmarks/experiments/mpc_crane_study.py:138` overriding `residual_threshold=0.05`. With `residual_threshold=0.15`, the guarded run achieves `max|alpha| = 0.1940 rad` (216 fallbacks). Note that `ch33_mpc_kranregelung_c13.tex` itself leaves `\tau_{\mathrm{MPC}}` symbolic and cites `m4_mpc_crane_study.json` accurately (`0.210 rad`, `217` fallbacks, `0.01006 m`).
2. **M9-CHAL-02 (`LB-05.json` lines 136--144 -- stale `"planned"` tags):** `book_section_references` still marks Band I/II/III `LB-05` sections as `"planned WP-M9-02/03/04..."` even though all nine target subsections (`subsec:I_2_c13_kran`, `subsec:I_4_c13_zustandsraum`, `subsec:I_8_c13_dae`, `subsec:I_9_c13_ereignisse`, `subsec:II_1_c13_rhs`, `subsec:II_4_c13_dae`, `subsec:II_5_c13_ereignisse`, `subsec:II_7_c13_qss_vergleich`, `subsec:III_10_c13_pbh`) are implemented in `bd912e3`.
