# M9 Gate Review Report (Reviewer I + A/C Cross-Check)

- **Reviewer Role**: Independent cold-start M9 Gate Reviewer (`Reviewer I: Leitbeispiele & Durchgaengigkeit` + `Reviewer A/C` math/code cross-check)
- **Repository**: `/home/lstenzel/teamwork_projects/argesim_hyperposition_benchmarks`
- **Branch / HEAD**: `rev/m9-leitbeispiele` @ `630c4252557f0dd942cc3a825a1b751da4c0bf90`
- **Inspected Commits**: `43f5157` (WP-M9-02 Band I LB-05), `c455e70` (WP-M9-03 Band II LB-05), `e02b5cb` (WP-M9-04 Band III LB-05 + LB-01..09 + appB + 9 maps), `630c425` (state sync)
- **Verdict**: `REJECTED` (3 localized P1 defects in `e02b5cb` + 1 minor P3 rounding typo; all LB-05 math/code cross-checks and all 6 automated gate/test commands pass)

---

## 1. Executive Summary & Verdict Rationale

The M9 implementation delivers a mathematically rigorous, numerically verified `LB-05` (ARGESIM C13 Crane) thread across Band I, Band II, and Band III, creates all 9 canonical 15-field `LB-01..LB-09.json` specs, embeds all 9 vector learning maps (`fig_LB_01_map.pdf`..`fig_LB_09_map.pdf`), updates `appB` catalog links, and passes all 6 automated workflow/gate/unit-test checks.

However, independent line-by-line and code cross-check auditing identified **three P1 defects** introduced or left open in commit `e02b5cb` that require a small targeted fix before M9 gate sign-off:

1. **P1-1 (`ch08:46` and `ch10:168`, Markdown `**...**` in LaTeX prose)**: Commit `e02b5cb` introduced literal Markdown bold markers (`**RLC-Schwingkreis mit Shockley-Diode**` in `book/canonical/band1/ch08_dae_zwangsbedingungen.tex:46` and `**Kavit\"atsstr\"omung**` in `book/canonical/band1/ch10_pde_mol_auswahl.tex:168`), which XeLaTeX renders as literal asterisks `**` instead of `\textbf{...}`.
2. **P1-2 (`ch15:146`, ARGESIM C07 parameter contradiction in `M8-GESA-014` fix)**: Newly added prose in `book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:146` describes C07 (`Stiftpendel`) with pin angle `\varphi_{\mathrm{pin}} = 0`, guard `g_{C07}(\varphi) = \varphi`, pin offset `d = 0,6 m`, and shortened length `L_2 = 0,4 m`. This directly contradicts `argesim_benchmarks/models/c07_constrained_pendulum.py`, `LB-04.json`, `ch09:61` (cited via `vgl. Abschn. I.9`), and `ch24:67` (`phi_p = -pi/12`, `g(phi) = phi + pi/12`, `l_p = 0.7 m`, `L_2 = l_s = 0.3 m`, ratio `10/3`).
3. **P1-3 (`band3/00_frontmatter.tex:69` vs `ch29`/`ch31`, incomplete `M8-GESA-011` closure)**: `band3/00_frontmatter.tex:69` and `LB-01.json` still promise LB-01 (`Feder-Masse-Daempfer`) coverage in `ch29` (`ch:III_7`, `Physik-Schichten`) and `ch31` (`ch:III_9`, `UQ`), yet `ch29` and `ch31` contain 0 mentions of `LB-01`/`Feder-Masse`/`Federwagen` and `band3/00_frontmatter.tex:69` was not updated in `e02b5cb`.

Minor non-blocking observation:
- **P3-1 (`ch33:64`, 4th-decimal rounding)**: `ch33_mpc_kranregelung_c13.tex:64` prints the real closed-loop LQR pole as `0{,}5312`, whereas `C13AntiSwayLQR` (`dlqr`) yields `0.5311478972...` (rounds to `0{,}5311`).

---

## 2. Independent Python Math & Code Verification (`LB-05` / ARGESIM C13)

Executed directly against `argesim_benchmarks/models/c13_crane.py` and `argesim_benchmarks/solvers/control/crane_c13.py` (using disk-backed `TMPDIR`):

| Verification Check | Book Claim | Independent Python Result | Status |
|---|---|---|---|
| Euler-Lagrange ODE vs `c13_nonlinear_rhs` (`ch02:90`, `ch02:443`) | Residual `< 1e-13`; `M_xc=35.0`, `M_alpha=875.0`, `xc_ddot=-13.5724`, `alpha_ddot=+1.9462`, `fc_dot=0` | Residual `1.776e-15`; `M_xc=35.0000`, `M_alpha=875.0000`, `xc_ddot=-13.572445`, `alpha_ddot=1.946177`, `fc_dot=0.0` | PASS |
| Cartesian DAE vs `c13_nonlinear_rhs` + static tension (`ch08:223`) | Static `lambda=196.2 N/m`, `F_Seil=981.0 N`; moving `lambda~118.1898 N/m`, `F_Seil~590.95 N`, residual `< 1e-13` | Static `lambda=196.2000 N/m`, `F_Seil=981.0000 N`; moving `lambda=118.189781 N/m`, `F_Seil=590.9489 N`, residual `1.776e-15` | PASS |
| Linearized matrices & spectrum (`ch04:147-172`, `ch17:156-162`, `ch32:528-530`) | `c13_linear_matrices` == `c13_linear_rhs`; `omega_sway=4.6456 rad/s`, `T_sway=1.3525 s`; `sigma(A_c)={0, -0.004555, -0.022728+/-4.645565i, -4.0}`; `sigma(A_d)={1, 0.999545, 0.891991+/-0.447009i, 0.670320}` | Residual `7.105e-15`; `omega_sway=4.645643 rad/s`, `T_sway=1.352490 s`; exact match on all continuous and ZOH eigenvalues | PASS |
| PBH controllability & observability (`ch32:532-538`) | 5D ctrl `rank=5`, `cond=2.283e6`, `sv=1.381e-4`; 5D obs `C1 rank=5`, `cond=7.166e5`; `C2 rank=5`, `cond=1.001e4`; 6D aug `PBH(lam=1) rank=6`, `cond C1=2.202e7`, `C2=1.742e5` | 5D ctrl `rank=5`, `cond=2.2833e6`, `sv=1.3812e-4`; 5D obs `C1 rank=5`, `cond=7.1665e5`, `sv=2.8279e-4`; `C2 rank=5`, `cond=1.0009e4`, `sv=8.0049e-4`; 6D aug `rank=6`, `pbh_rank_at_1=6`, `cond C1=2.2019e7`, `C2=1.7417e5` | PASS |
| Task A steady-state load position (`ch15:111`) | Lin: `299.362`, `-0.00571`, `-299.373`; Nonlin: `299.361`, `-0.00600`, `-299.373` | Lin: `299.361523`, `-0.005707`, `-299.372937`; Nonlin: `299.361204`, `-0.005996`, `-299.373240` | PASS |
| Task C emergency stop (`ch15:119`) | `t=7.7 s`, `xc=5.0560 m`, `524` steps, `v_c: 1.857 -> -0.0038 m/s` | `t=7.70 s`, `xc=5.0560 m`, `emerg_count=524`, `v_c: 1.8571 -> -0.0038 m/s` | PASS |
| LQR gain & poles (`ch33:62-64`) | `K=[201.23, 233.86, 1410.44, 765.26, 1.5035]`, poles `{0.9461+/-0.0958i, 0.6999+/-0.3673i, 0.5312}` | `K=[201.2295, 233.8581, 1410.4397, 765.2605, 1.5035]`, poles `{0.9461+/-0.0958i, 0.6999+/-0.3673i, 0.531148}` | PASS (P3: `0.5312` vs `0.5311`) |
| Step-disturbance MPC (`ch33:161`) | `f_d=-40 N`: Standard-MPC offset `0.495 m` (`2.505 m`); Offset-free `0.002 m`, `d_hat=-39.78 N` | Standard-MPC offset `0.4954 m` (`2.5046 m`); Offset-free `0.0020 m`, `d_hat=-39.7845 N` | PASS |

---

## 3. Finding-by-Finding Audit (`M8-GESA-008` through `M8-GESA-019`)

| Finding ID | Scope / Thread | Audit Outcome | Evidence & Notes |
|---|---|---|---|
| `M8-GESA-008` | `LB-05` Band I (`ch02, ch04, ch08, ch09, 00_frontmatter`) | **VERIFIED** | `43f5157`: Substantive prose & derivations in `subsec:I_2_c13_kran`, `subsec:I_4_c13_zustandsraum`, `subsec:I_8_c13_dae`, `subsec:I_9_c13_ereignisse`; 0.0000... residual verified vs `c13_nonlinear_rhs`; `tab:band1_leitbeispiele` updated; `00_frontmatter.tex:11` period wording polished. (Note: schematic sketch is in prose rather than a separate Band I TikZ/PDF figure, tracked under `M8-B1A-006`.) |
| `M8-GESA-009` | `LB-05` Band II (`ch11, ch14, ch15, ch17`) | **VERIFIED** | `c455e70`: Stateless 5D RHS vs `C13Controller` (`subsec:II_1_c13_rhs`), Cartesian DAE index reduction & M-orthogonal projection (`subsec:II_4_c13_dae`), Task A splitting + Task B/C ZOH/brake/emergency (`subsec:II_5_c13_ereignisse`, `alg:II_5_c13_zoh`), and QSS 0/24 & 0/54 failure analysis vs `rk4`/`rk45`/`DOP853` (`subsec:II_7_c13_qss_vergleich`, `tab:II_7_c13_qss`). |
| `M8-GESA-010` | `LB-05` Band III (`ch32, ch33, ch34`) | **VERIFIED (minor P3)** | `e02b5cb`: `subsec:III_10_c13_pbh` (5D/6D PBH ranks 5 & 6 + Kalman), `subsec:III_11_c13_model` (3 model variants, Tasks A/B/C link, `C13AntiSwayLQR` weights/gain/estimator), `subsec:III_11_surrogate_mpc` (linear-mismatch proxy & input-vs-state constraint disclosure), `bsp:III_11_qp_hand` Part 1 framing, `ch34` synthesis. Minor P3: `0.5312` vs `0.531148` in `ch33:64`. |
| `M8-GESA-011` | `LB-01` Continuity (`ch01, ch06, ch11, ch12, ch14, ch17, ch23, ch24` vs `ch29/ch31` & `band3/00_frontmatter:69`) | **REJECTED (P1)** | `e02b5cb` added LB-01 prose in `ch01, ch06, ch11, ch12, ch14, ch17, ch23, ch24` and embedded `fig_LB_01_map` in `ch02`. However, `ch29` (`ch:III_7`) and `ch31` (`ch:III_9`) still have 0 mentions of `LB-01`/Feder-Masse/Federwagen, while `band3/00_frontmatter.tex:69` and `LB-01.json` still promise `ch:III_7` and `ch:III_9`. |
| `M8-GESA-012` | `LB-02` Continuity (`ch07, ch08, ch09, ch13, ch15, ch18, ch25`) | **REJECTED (P1 syntax)** | Substantive prose added in `ch07`, `ch08`, `ch09`, `ch13`, `ch15`, `ch18`, `ch25` and `fig_LB_02_map` embedded in `ch14`. **Defect**: `ch08_dae_zwangsbedingungen.tex:46` contains literal Markdown `**RLC-Schwingkreis mit Shockley-Diode**` instead of `\textbf{...}`. |
| `M8-GESA-013` | `LB-03` Continuity (`ch13, ch18`) | **VERIFIED** | `e02b5cb`: `subsec:II_3_leitbeispiele` (C01 analytical 3x3 Jacobian & L-stable solvers), `subsec:II_8_c01_c21_liqss` (C01 stoichiometry & mLIQSS/LIQSS-BDF), `fig_LB_03_map` embedded in `ch13`. |
| `M8-GESA-014` | `LB-04` Continuity (`ch09, ch15`) | **REJECTED (P1 physics)** | `ch09:61` (`subsec:I_9_c07_c21_hybrid`) matches `c07_constrained_pendulum.py`, and `fig_LB_04_map` is embedded in `ch08`. **Defect**: `ch15_ereignislokalisierung_hybrid.tex:146` uses wrong C07 parameters (`\varphi_{pin}=0`, `g_{C07}(\varphi)=\varphi`, `d=0,6 m`, `L_2=0,4 m`) contradicting `ch09:61`, `ch24:67`, `LB-04.json`, and `c07_constrained_pendulum.py` (`\varphi_p=-\pi/12`, `g(\varphi)=\varphi+\pi/12`, `l_p=0,7 m`, `L_2=0,3 m`). |
| `M8-GESA-015` | `LB-06` Continuity (`ch19, ch25`) | **VERIFIED** | `e02b5cb`: `subsec:II_9_c12_zeno` in `ch19` (IndexedHeap/LadderQueue O(1)/O(log N) neighbor rescheduling, HyperTime Zeno guard, link to `ch:III_3`), `subsec:III_3_c21_c12_hybrid` in `ch25`, `fig_LB_06_map` embedded in `ch19`. |
| `M8-GESA-016` | `LB-07` Continuity (`ch02, ch13`) | **VERIFIED** | `e02b5cb`: `subsec:I_2_lb07_waermeleitung` in `ch02` (Fourier law PDE -> C19R -> `ch:I_10`), `subsec:II_3_leitbeispiele` item 3 in `ch13` (C19R 65x33 5-point stencil coloring & banded LU/GMRES), `fig_LB_07_map` embedded in `ch10`. |
| `M8-GESA-017` | `LB-08` Continuity (`ch01, ch10, ch17, ch27`) | **REJECTED (P1 syntax)** | Substantive prose added in `ch01`, `ch10` (`eq:I_10_cp2_vorticity`), `ch17` (`subsec:II_7_leitbeispiele_qss` grouped QSS3/QSS4), and `fig_LB_08_map` embedded in `ch27`. **Defect**: `ch10_pde_mol_auswahl.tex:168` contains literal Markdown `**Kavit\"atsstr\"omung**` instead of `\textbf{...}`. |
| `M8-GESA-018` | `LB-09` & `appB` Links (`ch10, appB`) | **VERIFIED** | `e02b5cb`: `tab:I_10_argesim_pde` in `ch10` classifies `C17R, C19R, CP1-C, CP2-2, CP2-3`; `tab:appB_24_katalog` in `appB` adds Band I--III `\volref` links for all 24 benchmarks A.1..A.24; `fig_LB_09_map` embedded in `ch34`. |
| `M8-GESA-019` | `LB-01..09` 15-field JSONs & 9 Learning Maps | **VERIFIED** | All 9 JSON specs (`LB-01.json`..`LB-09.json`, 14 stages + all required fields) exist and validate; all 9 PDFs (`fig_LB_01_map.pdf`..`fig_LB_09_map.pdf`) exist under `book/figures/common/` and are embedded once each via `\bookfigure` with matching labels (`fig:LB_01_map`..`fig:LB_09_map`); all 4 masters (`band1_grundlagen.tex`, `band2_solvertechnik.tex`, `band3_anwendungen.tex`, `gesamtausgabe.tex`) include `{/work/book/figures/common/}{book/figures/common/}` in `\graphicspath`. |

---

## 4. Cross-Cutting Structural & Quality Checks

- **Duplicate Labels**: `0` duplicate `\label` or `\bookfigure` labels across all `1452` labels in `book/canonical/`.
- **Cross-Reference Target Resolution**: `0` broken `\ref` / `\eqref` / `\glref` / `\kapref` / `\abschnref` / `\volref` targets across `book/canonical/`.
- **Mechanical `(Niveau X)` Tags & Internal Ticket IDs**: `0` `(Niveau X)` tags and `0` `WP-M9-*` / `M8-GESA-*` ticket IDs introduced in `book/canonical/` prose by M9 commits `43f5157..630c425` (M9 also removed `(Niveau~C)` from `fig:I_02`, `fig:II_04`, `fig:III_11` captions).

---

## 5. Sequential Workflow, Gate, and Unit-Test Results

All 6 commands were executed sequentially under disk-backed `TMPDIR` (`/home/lstenzel/.cache/argesim-tmp/b992c7f5-4a8b-4222-8eae-148b47762895/m9_gate_rev_i`):

1. `python3 tools/review_workflows/w02_leitbeispiel_continuity.py --dry-run --json` -> **exit 0** (`status: "pass"`, `complete_threads: 9/9`, `spec_errors: []`)
2. `python3 tools/review_workflows/run_didactic_gates.py --gate G-DID-04 --json` -> **exit 0** (`overall_status: "PASS"`, `G-DID-04: PASS`)
3. `python3 scripts/check_ascii.py` -> **exit 0** (`ASCII check PASS: 2322 files checked (317 legacy allowlisted)`)
4. `python3 scripts/merge_revision_state.py --check --require-synced` -> **exit 0** (`Revision state check PASS: findings=22 coverage=5 traceability=7 figures=4`)
5. `python3 scripts/verify_traceability.py --check-files` -> **exit 0** (`Traceability check PASS: 48 record(s) across 7 file(s)`)
6. `python3 -m unittest tests.test_preface_pendulum_hook tests.test_pr106_codex_energy tests.test_resource_controller tests.test_v11_workflows_and_state tests.test_grand_revision_infra -v` -> **exit 0** (`Ran 62 tests in 9.855s`, `OK`)

---

## 6. Required Remediation Before M9 Sign-Off

1. Replace `**RLC-Schwingkreis mit Shockley-Diode**` with `\textbf{RLC-Schwingkreis mit Shockley-Diode}` in `book/canonical/band1/ch08_dae_zwangsbedingungen.tex:46` and `**Kavit\"atsstr\"omung**` with `\textbf{Kavit\"atsstr\"omung}` in `book/canonical/band1/ch10_pde_mol_auswahl.tex:168`.
2. Fix ARGESIM C07 (`Stiftpendel`) parameters in `book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:146` to match `c07_constrained_pendulum.py` and `ch09:61`: `\varphi_p = -\pi/12`, `g_{\mathrm{C07}}(\varphi) = \varphi + \pi/12`, pin distance `l_p = 0{,}7\,\unit{m}`, and `L_2 = l_s = L_1 - l_p = 0{,}3\,\unit{m}`.
3. Close `M8-GESA-011` (`LB-01`) consistency between `band3/00_frontmatter.tex:69`, `LB-01.json`, and `ch29`/`ch31` (either add a concise LB-01 harmonic-oscillator SciML/UQ link in `ch29` and `ch31` or align `band3/00_frontmatter.tex:69` and `LB-01.json` with `ch23`, `ch24`, `ch32`, `ch34`).
4. (Optional P3 polish) Correct `0{,}5312` to `0{,}5311` in `book/canonical/band3/ch33_mpc_kranregelung_c13.tex:64`.

---

## W07 Re-Verification Addendum (d4ef7b0 -> bd912e3)

- **Re-Verified Commits**: `d4ef7b038a07328566a187b5375fbfe0577ac770` (W07 surgical repair) and `bd912e3e96c481301ee055e0d4c95d04e9975641` (state sync)
- **Updated Verdict**: `M9_LOCAL_VERIFIED_OPEN_PDF_GATE` (all local/text/code/math/test gates verified; Docker XeLaTeX PDF rebuild remains gated by `resource_controller` while `max_heavy_tasks=0`)

### 1. Verification of All Prior Defect Fixes
1. **LaTeX Bold Syntax (`ch08:46`, `ch10:168`, and repo-wide scan)**:
   - `book/canonical/band1/ch08_dae_zwangsbedingungen.tex:46` now uses `\textbf{RLC-Schwingkreis mit Shockley-Diode}`.
   - `book/canonical/band1/ch10_pde_mol_auswahl.tex:168` now uses `\textbf{Kavit\"atsstr\"omung}`.
   - Repo-wide scan across `book/canonical/**/*.tex` (outside `lstlisting` environments and `%` comments) confirmed `0` Markdown `**...**` artifacts and `0` duplicate `\label`s. Regression guard added in `tests/test_v11_workflows_and_state.py`.
2. **ARGESIM C07 Parameters (`ch15:146`, `M8-GESA-014`)**:
   - `book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:146` now states `m = 1,02 kg`, `d = 0,2 kg/s`, `g = 9,81 m/s^2`, `L_1 = 1,0 m`, `\varphi_p = -\pi/12` (`-15 deg`), `l_p = 0,7 m`, `L_2 = l_s = L_1 - l_p = 0,3 m`, `g_{C07}(\varphi) = \varphi + \pi/12`, and `\omega^+ = (L_1/L_2)\omega^- = (10/3)\omega^-`, matching `argesim_benchmarks/models/c07_constrained_pendulum.py`, `LB-04.json`, `ch09:61`, and `ch24:67`.
3. **LB-01 Band III SciML/UQ Closure (`ch29`, `ch31`, `M8-GESA-011`)**:
   - `book/canonical/band3/ch29_sciml_grundlagen_c18.tex` (`subsec:III_7_lb01_physikschicht`) covers `LB-01` (`m = 2,0 kg`, `c = 1,5 N*s/m`, `k = 8,0 N/m`, `\omega_0 = 2,0 rad/s`), physics layers (PINN/APHYNITY), and `eq:III_7_breakeven`.
   - `book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex` (`subsec:III_9_lb01_uq`) covers `LB-01` (`m = 450 kg`, `k = 9000 N/m`, `c ~ U[800, 1200] N*s/m`), independent Python check `2*sqrt(450*9000) = 4024.922359 N*s/m` (`c_krit ~ 4024,9 N*s/m`), and conformal exchangeability breakdown above `c_krit` (`\zeta > 1`), aligning with `band3/00_frontmatter.tex:69` and `LB-01.json`.
4. **LQR Pole Rounding (`ch33:64`, `M8-GESA-010`)**:
   - `book/canonical/band3/ch33_mpc_kranregelung_c13.tex:64` now prints `0{,}5311`, matching `0.5311478972...`.
5. **State & Findings Tracking (`bd912e3`)**:
   - `findings_db_v11.json` records `M8-GESA-008..019` with `fixing_commit` (`43f5157`, `c455e70`, `e02b5cb`, `d4ef7b0`) and `open_gate: "pdf_rebuild_deferred_resource"`; `progress.json` records `WP-M9-04` and open PDF gate accurately.

### 2. Re-Executed Gate & Test Checks (All PASS)
1. `python3 scripts/check_ascii.py` -> **PASS** (`2323 files checked (317 legacy allowlisted)`)
2. `python3 tools/review_workflows/w02_leitbeispiel_continuity.py --dry-run --json` -> **PASS** (`status: "pass"`, `complete_threads: 9/9`, `spec_errors: []`)
3. `python3 tools/review_workflows/run_didactic_gates.py --gate G-DID-04 --json` -> **PASS** (`overall_status: "PASS"`, `G-DID-04: PASS`)
4. `python3 scripts/merge_revision_state.py --check --require-synced` -> **PASS** (`findings=22 coverage=5 traceability=7 figures=4`)
5. `python3 -m unittest tests.test_preface_pendulum_hook tests.test_pr106_codex_energy tests.test_resource_controller tests.test_v11_workflows_and_state tests.test_grand_revision_infra -v` -> **PASS** (`Ran 62 tests in 9.871s`, `OK`)
