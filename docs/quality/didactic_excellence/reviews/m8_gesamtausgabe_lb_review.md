# M8 Combined Edition (Gesamtausgabe) & Reviewer I Leitbeispiel Continuity Audit

- **Repository**: `/home/lstenzel/teamwork_projects/argesim_hyperposition_benchmarks`
- **Reviewed Commit**: `a84b939e0b9598293468337d9d98c9029248ac9a`
- **Edition Audited**: `docs/ARGESIM_SOLVER_STUDY.pdf` (`484` pages, A4, combined Bands I-III + Appendices A-F + Unified Bibliography)
- **Roles**: Reviewer I (Mandatory Leitbeispiel Continuity `LB-01`..`LB-09`) + Reviewer G/K (Gesamtausgabe Visual, Integration, and Editorial Quality)
- **Artifacts**:
  - `docs/quality/didactic_excellence/coverage/m8_gesamtausgabe_lb_coverage.json` (`26` coverage records)
  - `docs/quality/didactic_excellence/findings/m8_gesamtausgabe_lb_findings.json` (`19` confirmed findings: `2 P0`, `12 P1`, `4 P2`, `1 P3`)
  - `docs/quality/didactic_excellence/reviews/m8_gesamtausgabe_lb_review.md` (this report)

---

## 1. Executive Summary & PDF Integrity Metrics

Direct inspection of `docs/ARGESIM_SOLVER_STUDY.pdf` (`pdfinfo`, `pdfdetach -list`, `pdftotext`, and systematic PNG sampling of frontmatter, Part/Chapter transitions, dense math/figure pages, and Appendices A-F) alongside full prose inspection of `book/masters/*.tex`, `book/canonical/preamble.tex`, `book/canonical/band{1,2,3}/00_frontmatter.tex`, `book/canonical/band{1,2,3}/ch01..ch34`, `book/canonical/appendices/app*.tex`, `argesim_benchmarks/models/c13_crane.py`, and `argesim_benchmarks/solvers/control/crane_c13.py` establishes:

1. **Build & Packaging Integrity (PASS)**:
   - Total pages: `484` (`30` Roman frontmatter pages `i..xxx` + `454` Arabic main/appendix/bibliography pages `1..454`), A4 (`595.28 x 841.89 pts`), `0` blank pages.
   - Unresolved `??` references: `0` across all 484 pages.
   - Embedded attachments (`pdfdetach -list`): `20` CSV/archive files (`Archiv_qss-extension.csv` .. `rk23-devs.csv`).
   - Unified bibliography (`appF`, PDF pp. 477-484): `113` entries `[1]..[113]` shared across all three volumes.
   - Solution completeness (`appE_loesungen.tex`): all `142` exercises (`40` Band I + `48` Band II + `54` Band III) have corresponding `\label{sol:...}` entries across the six `appE_band*.tex` partials.
2. **Systemic Gesamtausgabe Integration Defects (CONFIRMED)**:
   - **Catcode-11 `:` cross-reference bug (`M8-GESA-001`, P1)**: In `book/canonical/preamble.tex:107-172`, `\ExplSyntaxOn` makes `:` catcode 11 while label prefixes (`ch:`, `app:`, `sol:`, `sec:`) have catcode 12. As a result, `\seq_set_split:Nnn` never splits, causing **390** false `Abschn. <chapter>` and **165** false `Abschn. <appendix/sol>` strings (**555** broken references), **118** `Band I-III, Abschn. E.<n>` solution links, **4** duplicate `Band X (Band X ...)` prefixes, and a dangling `(Band I, Abschn. (S. xix))` empty `\ref` in `ch34:11` (`page-385.png`).
   - **tcolorbox Title vs. `\label` Mismatch (`M8-GESA-002`, P1)**: All **142** numbered didactic boxes (`26` Definition, `28` Satz, `55` Rechenbeispiel, `33` Algorithmus) display per-chapter unprefixed counters (`Satz 1:`, `Rechenbeispiel 1:`, `Algorithmus 1:`), while `\label` captures the enclosing section/subsection number (`Def. 1.2.2`, `Bsp. 33.3`, `Alg. 34.4` on `page-393.png`).
   - **Two-Sided Pagination & Chapter Numbering Drift (`M8-GESA-003`..`M8-GESA-005`, P2)**: `openany` places `TEIL III` (Arabic p. `250`, PDF p. `280`) and `TEIL IV` (Arabic p. `364`, PDF p. `394`) on verso pages; sequential chapters `KAPITEL 1..34` clash with hardcoded `Kapitel I.1..III.12` headings in frontmatters, `ch34`, and Appendix E; and Band III `ch23..ch28` invert the standard `LF_FIRST` chapter structure (`SEC_BEFORE_LF`).
   - **Internal Ticket/PR ID Leaks & Minor Visual Polish (`M8-GESA-006` P2, `M8-GESA-007` P3)**: `27` prose lines leak `M0-P3-*`, `M2-SOL-*`, `ADR-002`, `R89-K-01`, `R90-K-01`, `PR #96/#97`; frontmatter cover shows `v10.0` and narrow `tabularx` columns show wide justification rivers (`page-022.png`).
3. **Mandatory Reviewer I Leitbeispiel Continuity (`DID-002`)**:
   - **Zero** of the 9 Leitbeispiele (`LB-01`..`LB-09`) currently have their required 15-field JSON specs in `docs/quality/didactic_excellence/leitbeispiele/` (`.gitkeep` only) or their 9 cross-volume visual learning maps (`M8-GESA-019`, P1).
   - **Prose Audit (`LB-01`..`LB-09`)**: Matches and refines the structural baseline (`w02_baseline_a84b939.json`): only `LB-09` achieves broad structural continuity across all three bands (with minor Appendix B link / ch10 taxonomy gaps), whereas `LB-01`..`LB-08` exhibit confirmed cross-volume prose breaks.
   - **Critical `LB-05` (`C13` Crane) Gap (`M8-GESA-008` P0, `M8-GESA-009` P0, `M8-GESA-010` P1)**: Band I lacks physical modeling, sketch, FBD, Euler-Lagrange, nonlinear/5D ODE, linearization, eigenfrequencies, equilibria, and DAE formulation (only 1 phrase each in `ch01`/`ch08` and 1 pulse paragraph in `ch09`); Band II has **0 mentions across all 12 chapters**; Band III `ch33` provides substantive ZOH/QP/Offset-free MPC/surrogate fallback coverage, while `ch32` and `ch33` miss explicit C13 PBH/Kalman verification, LQR derivation, reconciliation with original `c13_crane.py` Tasks A/B/C (brake, `MaxPos=5 m`), and disclosure of the linear-mismatch surrogate proxy in `crane_c13.py`.

---

## 2. Gesamtausgabe Integration & Pagination Matrix

| Check / Transition | PDF Pages (Arabic) | Source | Status | Finding IDs | Key Evidence |
|---|---|---|---|---|---|
| Cover & Metadata | PDF p. 1 | `book/masters/gesamtausgabe.tex` | FINDING | `M8-GESA-003`, `M8-GESA-007` | 484p A4, 0 `??` refs, 0 blank pages; cover prints `v10.0`. |
| Merged TOC | PDF pp. 2-18 (`ii..xviii`) | `book/masters/gesamtausgabe.tex` | FINDING | `M8-GESA-003` | 17-page TOC precedes all 3 volume prefaces; chapter numbers `1..34`. |
| Vorwort Band I + LB Table | PDF pp. 19-23 (`xix..xxiii`) | `book/canonical/band1/00_frontmatter.tex` | FINDING | `M8-GESA-001`, `M8-GESA-004`, `M8-GESA-007` | `page-020.png`: `Band II (Band II, Abschn. 11 (S. 126))`; `page-022.png`: justified rivers + `(Abschn. 2)`. |
| Vorwort Band II + LB Table | PDF pp. 24-26 (`xxiv..xxvi`) | `book/canonical/band2/00_frontmatter.tex` | FINDING | `M8-GESA-001`, `M8-GESA-004`, `M8-GESA-009` | `page-024.png`: `Abschn. 11..22` vs `II.1..II.12`; promises `LB-05` in `ch:II_4, ch:II_5` (absent). |
| Vorwort Band III + LB Table | PDF pp. 27-30 (`xxvii..xxx`) | `book/canonical/band3/00_frontmatter.tex` | FINDING | `M8-GESA-001`, `M8-GESA-004`, `M8-GESA-011` | `page-027.png`: `Abschn. 23-Abschn. 28`; promises `LB-01` in `ch:III_1` (absent). |
| Part I -> Band I (Ch 1-10) | PDF pp. 31-154 (`1..124`) | `book/masters/gesamtausgabe.tex`, `band1/ch01..ch10` | FINDING | `M8-GESA-001`, `M8-GESA-002`, `M8-GESA-003` | `TEIL I` on p. 1 (odd), `KAPITEL 1` immediately on p. 2 (even); `ch01..ch10` use `LF_FIRST`. |
| Part II -> Band II (Ch 11-22) | PDF pp. 155-279 (`125..249`) | `book/masters/gesamtausgabe.tex`, `band2/ch11..ch22` | FINDING | `M8-GESA-001`, `M8-GESA-003`, `M8-GESA-006` | `TEIL II` on p. 125 (odd), `KAPITEL 11` on p. 126 (even); ID leaks in `ch11`, `ch15`, `ch18`, `ch21`. |
| Part III -> Band III (Ch 23-34) | PDF pp. 280-393 (`250..363`) | `book/masters/gesamtausgabe.tex`, `band3/ch23..ch34` | FINDING | `M8-GESA-003`, `M8-GESA-005`, `M8-GESA-006` | `TEIL III` opens on p. `250` (EVEN); `ch23..ch28` use `SEC_BEFORE_LF`; `ch34:11` renders `Abschn. (S. xix)`. |
| Part IV -> Appendices A-D | PDF pp. 394-424 (`364..394`) | `book/canonical/appendices/appA..appD` | FINDING | `M8-GESA-003`, `M8-GESA-006`, `M8-GESA-007`, `M8-GESA-018` | `TEIL IV` opens on p. `364` (EVEN); internal IDs `M0-P3-*`, `M2-SOL-*` in `appB, C, D`. |
| Appendix E (Solutions) | PDF pp. 425-473 (`395..443`) | `book/canonical/appendices/appE*.tex` | FINDING | `M8-GESA-001`, `M8-GESA-004` | All 142 solutions present; 118 exercises print `Band I-III, Abschn. E.<n>`; `II.*` vs `11..22` naming drift. |
| Appendix F & Unified Bib | PDF pp. 474-484 (`444..454`) | `book/canonical/appendices/appF_literatur_und_rechenstand.tex` | FINDING | `M8-GESA-006` | 20 attachments + 113 bib entries `[1]..[113]` clean; `appF:69,81` leak `M2-SOL-002`, `M0-P3-014/015`. |
| Preamble Macros & Boxes | Global (484p) | `book/canonical/preamble.tex` | FINDING | `M8-GESA-001`, `M8-GESA-002` | Catcode-11 `:` breaks 555 refs; all 142 numbered tcolorboxes mismatch `\label` section numbers. |

---

## 3. Reviewer I Audit: Cross-Volume Leitbeispiel Continuity (`LB-01`..`LB-09`)

14-Stage Legend:
- `1:Phenomenon`, `2:Sketch`, `3:Assumptions`, `4:Laws`, `5:MathModel`, `6:Analytical`, `7:NumMethod`, `8:SolverAlgo`, `9:SoftwareImpl`, `10:NumVerif`, `11:Experiments`, `12:Comparison`, `13:Interpretation`, `14:Application`.

| ID | System / Benchmark | Band I Prose (Actual) | Band II Prose (Actual) | Band III Prose (Actual) | 14-Stage Coverage Summary | Finding IDs |
|---|---|---|---|---|---|---|
| `LB-01` | Feder-Masse-Daempfer | Strong in `ch02`, `ch05`; weak/1-mention in `ch01`, `ch04`, `ch06` | Strong in `ch11`, `ch12`; absent in `ch14`, `ch17` | Synthesis only in `ch34`; **0** prose in `ch23`, `ch24`, `ch29`, `ch31` | Stages 1-13 present in I-II; Stage 14 & III.1/SciML links broken | `M8-GESA-011`, `M8-GESA-019` |
| `LB-02` | Elektr. Schwingkreis / `C21` | Strong in `ch02`, `ch08` (RC DAE); missing in `ch07`, `ch09` | Strong in `ch14` (DAE + fold), `ch18` (`C21`); weak in `ch13`, `ch15` | Strong in `ch24`, `ch25` (Shockley fold `b_turn=0.280158 V`) | Stages 1-6, 8, 10-13 present; stiff/hybrid circuit bridge in `ch07, ch09, ch13, ch15` missing | `M8-GESA-012`, `M8-GESA-019` |
| `LB-03` | Chem. Reaktionen (`C01`) | Strong in `ch01`, `ch02`, `ch07` | **Gap**: `ch13:15` 1 mention; `ch18` **0** C01 prose/runs | Strong in `ch23`, `ch24` (`eq:III_2_c01`), `ch34` | Stages 1-6, 10-14 covered in I & III; Band II solver/LIQSS core missing | `M8-GESA-013`, `M8-GESA-019` |
| `LB-04` | Mechanisches / Stiftpendel (`C07`) | Strong in `ch01`, `ch02`, `ch04`, `ch08`; weak in `ch09` | Strong in `ch14` (Index-3 DAE & RATTLE); **0** C07 in `ch15` | Strong in `ch24` (polar jump + RATTLE), `ch31` (hybrid reset) | Missing Stage 7-9 event/saltation bridge in `ch09` & `ch15` | `M8-GESA-014`, `M8-GESA-019` |
| `LB-05` | Kran mit pendelnder Last (`C13`) | **CRITICAL GAP**: `ch02=0`, `ch04=0`, `ch01:46` 1 phrase, `ch08:16` 1 phrase, `ch09:40` 1 pulse para | **CRITICAL GAP**: **0** mentions across all 12 chapters `ch11..ch22` | Partial: `ch32` 2 passing mentions; `ch33` strong MPC (with 5 gaps) | Stages 1-10 missing in Band I-II; Stage 11-14 partial in `ch33` | `M8-GESA-008`, `M8-GESA-009`, `M8-GESA-010`, `M8-GESA-019` |
| `LB-06` | Stoss- & Kontakt (`C12`, `C21`) | Strong in `ch03`, `ch09` | Strong in `ch15` (ULP + bouncing ball); **0** in `ch19` | Strong in `ch24` (`C12` + `C21` Zeno); `ch25` diode only | Missing Band II scheduler (`ch19`) & Band III DES-contact link (`ch25`) | `M8-GESA-015`, `M8-GESA-019` |
| `LB-07` | Waermeleitung & Diffusion (`C19R`) | Strong in `ch01`, `ch10`; `ch02` lumped Heizstab only | Strong in `ch20` (`C19R` PDES); weak in `ch13`, `ch22` | Strong in `ch26` (full `C19R`), `ch28`, `ch30` (2-field) | Strongest PDE thread; needs Fourier bridge in `ch02` & sparse Jacobian in `ch13` | `M8-GESA-016`, `M8-GESA-019` |
| `LB-08` | Kavitaetsstroemung (`CP2`) | `ch01:49` 1 bullet only; no continuum PDE in `ch01/ch10` | Strong in `ch21` (D2Q9), `ch22` (AoS/SoA); **0** CP2 in `ch17` | Very strong in `ch27`, `ch28`, `ch30`, `ch31` | Exceptional II-III depth; missing Band I PDE & `ch17` grouped-QSS3/4 | `M8-GESA-017`, `M8-GESA-019` |
| `LB-09` | ARGESIM-Familie (`C01-C22`, `CP1-2`) | Covered in `ch01`, `ch02`; `ch10` partial | Covered in `ch11`, `ch12..ch22` | Covered in `ch23..ch28`, `ch34`, `appB` | Structurally complete (1/9 in W02); minor `ch10` & `appB` link/ID cleanup needed | `M8-GESA-006`, `M8-GESA-018`, `M8-GESA-019` |

---

## 4. Detailed `LB-05` (`C13` Crane) Audit Against `mission.md` Section 7.3 (`SPEC.md` 2.10)

### 4.1 Band I Requirements (`M8-GESA-008`, P0)
| Requirement (`mission.md` 7.3) | Status | Verified Evidence |
|---|---|---|
| Physical sketch + free-body diagram (trolley `mc=10 kg`, payload `ml=100 kg`, rope `r=5 m`) | MISSING | `ch02` and `ch04` have 0 crane figures/prose; `ch08:16` has 1 passing phrase. |
| Generalized coordinates `(x_c, alpha)`, kinetic/potential energy `T, V`, external/dissipative forces `(f_c, f_d, d_c, d_l)` | MISSING | Absent from all of Band I (`ch01..ch10`). |
| Euler-Lagrange derivation -> full nonlinear ODEs matching `c13_nonlinear_rhs` | MISSING | `c13_crane.py` implements nonlinear coupled `(x_c, x_c_dot, alpha, alpha_dot, f_c)` ODEs, never derived in book. |
| 5D state-space form with actuator lag `f_c_dot = -4(f_c - fc_desired)` | MISSING | Introduced abruptly only in linearized matrix form in Band III `ch33` Eq. (33.1). |
| Linearization around `(0, 0)`, eigenfrequencies, equilibrium analysis | MISSING | Absent in `ch04` (`0` mentions) and `ch05..ch10`. |
| Cartesian DAE cable constraint formulation (`(x_l - x_c)^2 + y_l^2 - r^2 = 0`) | MISSING | `ch08:16` only names `ARGESIM C13` in a motivating sentence; `ch08` derives only mathematical pendulum & RC DAE. |

### 4.2 Band II Requirements (`M8-GESA-009`, P0)
| Requirement (`mission.md` 7.3) | Status | Verified Evidence |
|---|---|---|
| Stateless model function contract (`c13_crane.py`) & 5D state vector | MISSING | `ch11..ch22` contain **0 mentions** of Kran, `C13`, or `LB-05`. |
| Explicit (`rk45`) vs implicit (`radau`/`bdf`) vs QSS suitability & why QSS fails (`0/24` in 456-matrix) | MISSING | Absent in `ch12`, `ch13`, `ch17`, `ch18`. |
| Cartesian DAE solver / RATTLE / Baumgarte on crane cable | MISSING | `ch14` treats mathematical pendulum & RC circuit only (despite `band2/00_frontmatter.tex:67`). |
| Time-event handling (`t=4,7,15 s` load pulses, `BrakeTimeout=3.0 s`, `dcBrake=1e5`) & `dt=0.1 s` sampling / ZOH | MISSING | `ch15` has **0** C13 prose (despite `band2/00_frontmatter.tex:67` promising `ch:II_5`). |
| Independent reference (`DOP853` / matrix-exp), convergence, energy/constraint verification, solver comparison | MISSING | Absent across all of Band II. |

### 4.3 Band III Requirements (`M8-GESA-010`, P1)
| Requirement (`mission.md` 7.3) | Status | Verified Evidence |
|---|---|---|
| Observability & controllability (`rank(O)=5`, `rank(C)=5`, PBH) on C13 matrices | INCOMPLETE | `ch32` has only 2 passing sentences (`L11, L336`); `ch33` assumes `(A_aug, C_aug)` observability in Satz 1 without explicit C13 PBH/rank computation. |
| Kalman observer design & tuning for C13 | PARTIAL | `ch33` describes disturbance-augmented Kalman filter (`eq:III_11_aug`, `crane_c13.py:197-199`), while `ch32` lacks a C13 Kalman example and `c13_crane.py`'s discrete `C13Controller` observer is unmentioned. |
| LQR anti-sway design derivation (`C13AntiSwayLQR`) | INCOMPLETE | Appears in `ch33` table (`LQR-AntiSway`) and import (`crane_c13.py:87-145`), without prose derivation of `Q=diag(450,25,1200,150,0.01)`, `R=0.005`, or current-estimator gain. |
| Constrained MPC (horizon, box/rate constraints, condensed QP, FISTA+Dykstra+SDA) | PASS (with note) | Well derived in `ch33.1.2` (`eq:33.3-33.5`, `N_p=25`, `|u|<=160 N`, `|du|<=40 N/step`); note `MaxPos=5 m` and sway `alpha` state constraints from Task C are omitted in QP. |
| Disturbance model, Offset-free MPC steady-state target proof | PASS | Derived and proved in `ch33.1.3` (`eq:33.6-33.7`, Satz 1) + Part 2 of `bsp:III_11_qp_hand` (`alpha_ss=-0.040775 rad`, `u_ss=+40 N`). |
| Neural Operator / surrogate MPC + residual fallback guard | PARTIAL | `ch33.1.4` & `fig_III_11` cover `e_surr > tol` fallback cleanly, but prose does not disclose that `build_c13_surrogate_mpc` (`crane_c13.py:348-418`) uses a mismatched linear ZOH rollout (`ml*3.0`), not a trained Neural Operator. |
| Closed-loop nonlinear validation, robustness, & limitations vs `c13_crane.py` Tasks A/B/C | PARTIAL | `m4_mpc_crane_study.json` closed-loop table is solid; missing explicit reconciliation with `c13_crane.py` Tasks A (`-750,-800,-850 N`), B (`BrakeTimeout=3 s`), and C (`MaxPos=5 m`), and `bsp:III_11_qp_hand` Part 1 uses a simplified 2D double integrator. |

---

## 5. Finding Summary Table

| Finding ID | Sev | Scope / Target | Summary |
|---|---|---|---|
| `M8-GESA-001` | P1 | `preamble.tex` / 484p PDF | Catcode-11 `:` breaks 555 `\kapref`/`\volref`/`\loesungsverweis` refs + 118 `Band I-III` + empty `\ref` in `ch34:11`. |
| `M8-GESA-002` | P1 | `preamble.tex` / 142 boxes | Numbered tcolorbox banners (`Satz 1:`, `Algorithmus 1:`) mismatch `\label` section numbers (`Bsp. 33.3`, `Alg. 34.4`). |
| `M8-GESA-003` | P2 | `masters/gesamtausgabe.tex` | `openany` puts `TEIL III` (p. 250) & `TEIL IV` (p. 364) on verso pages; 17-page TOC precedes merged prefaces. |
| `M8-GESA-004` | P2 | `00_frontmatter.tex`, `appE*.tex` | Chapter numbering drift (`1..34` in headers/TOC vs `I.1..III.12` in frontmatter, `ch34`, and App E titles). |
| `M8-GESA-005` | P2 | `band3/ch23..ch28` | `ch23..ch28` place `\section{Leitfrage}` before `leitfrage` box, unlike `ch01..ch22` and `ch29..ch34`. |
| `M8-GESA-006` | P2 | `ch11,15,18,21,27,appB,C,D,F` | 27 student-facing prose lines leak internal IDs (`M0-P3-*`, `M2-SOL-*`, `ADR-002`, `PR #96/#97`, `R89/R90`). |
| `M8-GESA-007` | P3 | `band1/00_frontmatter.tex`, `appB` | Cover `v10.0` badge, justified rivers in `tab:band1_leitbeispiele`, tight `\LaTeX` line spacing in `appB`. |
| `M8-GESA-008` | P0 | `LB-05` Band I (`ch01,02,04,08,09`) | Missing crane sketch, FBD, Euler-Lagrange, nonlinear/5D ODE, linearization, eigenfrequencies, equilibria, DAE. |
| `M8-GESA-009` | P0 | `LB-05` Band II (`ch11..ch22`) | Zero mentions of Kran/`C13`/`LB-05` across all 12 chapters of Band II. |
| `M8-GESA-010` | P1 | `LB-05` Band III (`ch32, ch33`) | Missing C13 PBH/Kalman in `ch32`, LQR derivation, Task A/B/C reconciliation, linear surrogate disclosure, 5D hand QP. |
| `M8-GESA-011` | P1 | `LB-01` Cross-Volume | Strong in `ch02,05,11,12,34`; breaks in `ch01,04,06,14,17` and absent in `ch23,24,29,31`. |
| `M8-GESA-012` | P1 | `LB-02` Cross-Volume | Strong in `ch02,08,14,18,24,25`; missing RC/RLC bridging in `ch07,09,13,15`. |
| `M8-GESA-013` | P1 | `LB-03` Band II (`ch13, ch18`) | Strong in I & III; drops out in Band II (`ch13:15` 1 mention, `ch18` 0 C01 prose/runs). |
| `M8-GESA-014` | P1 | `LB-04` Events (`ch09, ch15`) | Strong in `ch01,02,04,08,14,24,31`; missing C07 pin-contact localization & saltation in `ch09, ch15`. |
| `M8-GESA-015` | P1 | `LB-06` (`ch19, ch25`) | Strong in `ch03,09,15,24`; missing C12/C21 event-calendar walkthrough in `ch19` and contact link in `ch25`. |
| `M8-GESA-016` | P1 | `LB-07` (`ch02, ch13`) | Strong overall; lacks explicit Fourier continuum bridge in `ch02` and C19R sparse Jacobian example in `ch13`. |
| `M8-GESA-017` | P1 | `LB-08` (`ch01, ch10, ch17`) | Exceptional in `ch21,22,27,28,30,31`; lacks Band I PDE derivation (`ch01/10`) and grouped-QSS3/4 in `ch17`. |
| `M8-GESA-018` | P2 | `LB-09` (`ch10, appB`) | Structurally complete (`1/9` W02); lacks unified PDE table in `ch10` and full chapter links in `appB`. |
| `M8-GESA-019` | P1 | `leitbeispiele/` + maps | All 9 canonical 15-field JSON specs (`LB-01..LB-09`) and all 9 visual learning maps are missing. |
