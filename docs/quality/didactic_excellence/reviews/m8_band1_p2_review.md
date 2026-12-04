# M8 Didactic, Mathematical, Student-Reconstruction, and Editorial Audit: Band I Part 2 & Appendix A

- **Audit Shard**: `m8_band1_p2` (acting as Reviewers A, B, H, K)
- **Reviewed Commit**: `a84b939e0b9598293468337d9d98c9029248ac9a`
- **Target Edition**: `band1` (`docs/ARGESIM_Band_I_Grundlagen.pdf`, rendered PNGs `page-079.png`..`page-166.png`)
- **Outputs**:
  - `docs/quality/didactic_excellence/coverage/m8_band1_p2_coverage.json` (40 section records, 15/15 criteria evaluated per section)
  - `docs/quality/didactic_excellence/findings/m8_band1_p2_findings.json` (19 confirmed findings: `M8-B1B-001`..`M8-B1B-019`)
  - `docs/quality/didactic_excellence/reviews/m8_band1_p2_review.md` (this report)

---

## 1. Scope Read and Verified

All 7 assigned canonical `.tex` sources were read completely line-by-line, cross-checked against repository implementations (`argesim_benchmarks/solvers/*.py`, `hybrid.py`, `pde.py`, `models/c13_crane.py`, `labs/core_bachelor/experiments/beispiele/*.py`, `book/figures/band1/generate_band1_figures.py`), and visually inspected in the rendered Band I PDF PNGs:

1. `book/canonical/band1/ch06_rk_adaptiv.tex` (486 lines; PDF pp. 79-92 / printed pp. 65-78)
2. `book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex` (498 lines; PDF pp. 93-106 / printed pp. 79-92)
3. `book/canonical/band1/ch08_dae_zwangsbedingungen.tex` (381 lines; PDF pp. 107-118 / printed pp. 93-104)
4. `book/canonical/band1/ch09_hybride_systeme.tex` (343 lines; PDF pp. 119-130 / printed pp. 105-116)
5. `book/canonical/band1/ch10_pde_mol_auswahl.tex` (373 lines; PDF pp. 131-142 / printed pp. 117-128)
6. `book/canonical/appendices/appA_notation_glossar.tex` (261 lines; PDF pp. 143-148 / printed pp. 129-134)
7. `book/canonical/appendices/appE_band1_loesungen.tex` (299 lines; PDF pp. 157-164 / printed pp. 143-150; `page-165.png`..`page-166.png` belong to `appF_literatur_und_rechenstand.tex`)

---

## 2. Executive Summary & Priority Target Verification

Band I Part 2 (`ch06`..`ch10`) contains strong numerical hand-worked examples (`bsp:I_6_riccati`, `bsp:I_7_newton`, `bsp:I_8_rattle_hand`, `bsp:I_9_saltation`, `bsp:I_10_mol_heat`) and accurate Appendix E numerical solutions (`sol:I_6_1`..`sol:I_10_4`), all of which passed independent numerical verification. However, the audit **confirms major didactic, continuity, visual, algorithmic-reconstruction, and PDF cross-referencing defects** (0 P0, 14 P1, 4 P2, 1 P3):

- **`DID-002` (`LB-05` Crane / `ARGESIM C13`) Confirmed (`M8-B1B-001`, `M8-B1B-002`)**:
  - `00_frontmatter.tex:82` explicitly anchors `LB-05` (`Kran mit pendelnder Last`) to `ch08` (`DAE-Koppelstruktur`), yet `ch08:16` has only a single-clause name-drop (`"am Kran mit pendelnder Last (ARGESIM C13)"`).
  - Completely absent from `ch08`: physical crane sketch, free-body diagram ($m_c$, $m_l$, $r$, $\alpha$), generalized coordinates $(x_c, \alpha)$, kinetic/potential energies ($T, V$), Euler-Lagrange derivation, complete nonlinear ODE and equivalent index-3 DAE, state-space form, equilibrium, linearization matching `c13_linear_rhs`, and eigenfrequency $\sqrt{(g/r)(1 + m_l/m_c)}$.
  - `ch09:40` mentions only the rectangular crane load pulse at $t=4\,\unit{s}, 7\,\unit{s}$ without modeling the crane's discrete hybrid modes (`dcBrake`, `brake_active`, `emergency_mode` in `c13_crane.py`).

- **`DID-001` (Single Multi-Panel Plot per Chapter / Missing Geometric & Physical Diagrams) Confirmed (`M8-B1B-003`..`M8-B1B-007`)**:
  - Each of `ch06`..`ch10` contains **only one** 3-panel matplotlib result plot (`fig_I_06`..`fig_I_10`). Legacy explanatory/schematic SVGs (`rk-stufen.svg`, `nebenbedingung.svg`, `ladekreis.svg`, `schaltmodell.svg`, `kontakte.svg`) were collapsed without preserving geometric intuition.
  - Across all 5 chapters, there are **zero** physical sketches, **zero** free-body diagrams, **zero** geometric constructions (RK stages, Hermite overshoot, Newton tangent vs frozen chord, Radau collocation defect, RATTLE circle/tangent projection, Saltation trajectory-shift geometry, Filippov vector fields, CFL cone of dependence, FV cell fluxes/Minmod, FEM hat functions), and **zero** algorithm/selection flowcharts.
  - Additionally, `fig_I_07` Panel A (`page-101.png`) renders an unexplained stray green contour dot at $\mathrm{Re}(z) \approx 1{,}5$, and `fig_I_10` Panel B (`page-136.png`) mislabels the parabolic diffusion stability limit $r = 0{,}52 > 0{,}5$ as `"CFL-Bruch"`.

- **`DID-003` & Bachelor Student Reconstruction (`Reviewer H`, `M8-B1B-008`..`M8-B1B-014`)**:
  - **`ch06`**: Inverted RK pedagogy (`def:I_6_butcher` appears before slope intuition or order conditions), unmotivated PI exponents $\alpha=0{,}7, \beta=0{,}4$ and `E_alt=1`, plus a mismatch between Listing 6.1 (caption promises Hermite check, code lacks it; `argesim_benchmarks.solvers.rk23` gives `31` steps / `5.704e-7`) and the Laborbox table (`rk_adaptiv.py` gives `38` steps / `3.167e-7`).
  - **`ch07`**: `ESDIRK 3/2a` Butcher tableau $(c, A, b, \hat{b})$ is completely omitted (only $\gamma \approx 0{,}4358665215$ is stated), blocking `W04` blind implementation of `alg:I_7_esdirk` (`M8-B1B-010`). Also skips operator Neumann-series background (`ch07:176`), variable BDF2 Lagrange derivation (`eq:I_7_var_bdf2`), $A(\alpha)$ wedge construction, and miscounts 6 lab files as `"vier"` (`ch07:397`).
  - **`ch08`**: `satz:I_8_rattle` skips elimination of $\lambda_{n+1/2}$, omits why $\statevec{w}$ embeds the half-step constraint impulse, omits general holonomic RATTLE ($\convec(\statevec{q})=\zero$), leaves symplecticity/time-reversibility unproven, cites the unintroduced Pantelides algorithm (`err:I_8_pantelides`), and skips the MVT step in the rotor phase bound (`ch08:187`).
  - **`ch09`**: Priority topic `Brent-Dekker` (`brentq`) lacks its inverse-quadratic-interpolation formula and pseudocode (`ch09:60`); `ch09:75` drops $(1+h/4)$ without proof; `bsp:I_9_saltation` applies multi-phase flow composition $\mat{F}_2\mat{S}\mat{F}_1$ without deriving it first.
  - **`ch10`**: Conflates parabolic diffusion number $r = \alpha\hstep/\dx^2$ with hyperbolic $\CFL = \abs{a}\hstep/\dx$; skips modified-PDE Taylor algebra (`ch10:123-135`), FEM weak-form/CP2 Thom wall derivations (`ch10:154-168`), and $\rho$ definition in 1D mass (`ch10:106`); compresses DES/QSS, CA, LBM, and SciML into glossary-like bullets.

- **Rendered PDF Cross-Reference, Layout, and Editorial Defects (`W08`, `Reviewer K`, `M8-B1B-015`..`M8-B1B-019`)**:
  - Systemic macro defect visible throughout PDF pp. 79-163: `\kapref{ch:...}` prints `"Abschn. N"` instead of `"Kap. N"`; `\loesungsverweis` prints `"Abschn. E.N"`; and every `\satzref`, `\bspref`, `\algref` resolves to the **section number** (`Satz 6.1.1`, `Alg. 6.5`, `Bsp. 7.5`, `Satz 8.3`, `Bsp. 8.4`, `Bsp. 9.5`, `Alg. 10.5`) while box headers print bare per-chapter integers (`Satz 1`, `Algorithmus 1`, `Rechenbeispiel 1/2`).
  - Orphaned 1-2 line exercise box spillovers create trailing near-empty pages at `page-117.png` (`ch08`), `page-129.png` (`ch09`), and `page-142.png` (`ch10`), plus single-symbol wrap `"sigma."` on `page-119.png`.
  - Editorial slips: `ch06:176` `"siebzigfach bewaehrte"`, `ch06:193` `"fuenfster Ordnung"`, `ch06:428` `"Band II, Kap. II.1 im Band II"`, `ch10:194` `\texttt{BDF1--5}` (`BDF1- -5`).
  - `appA` lacks disambiguation for overloaded symbols ($d, m, w$) and omits Band I Part 2 symbols ($\nu, \mathcal{S}, \gamma, \eta, \mathrm{Ma}$).

---

## 3. Chapter-by-Chapter 15-Criterion Sufficiency Summary

| Unit | Criteria Passing | Criteria Flagged | Key Findings |
|---|---|---|---|
| `ch06_rk_adaptiv.tex` | 1, 3, 5, 8, 10, 11, 14, 15 | 2, 4, 6, 7, 9, 12, 13 | `M8-B1B-003`, `M8-B1B-008`, `M8-B1B-009`, `M8-B1B-015`, `M8-B1B-017` |
| `ch07_stabilitaet_steifheit_implizit.tex` | 1, 2, 4, 5, 8, 9, 10, 11, 14 | 3, 6, 7, 12, 13, 15 | `M8-B1B-004`, `M8-B1B-010`, `M8-B1B-011`, `M8-B1B-015` |
| `ch08_dae_zwangsbedingungen.tex` | 1, 2, 8, 9, 10, 11, 12, 15 | 3, 4, 5, 6, 7, 13, 14 | `M8-B1B-001`, `M8-B1B-005`, `M8-B1B-012`, `M8-B1B-015`, `M8-B1B-016` |
| `ch09_hybride_systeme.tex` | 1, 2, 3, 4, 5, 8, 9, 10, 11, 14 | 6, 7, 12, 13, 15 | `M8-B1B-002`, `M8-B1B-006`, `M8-B1B-013`, `M8-B1B-015`, `M8-B1B-016` |
| `ch10_pde_mol_auswahl.tex` | 1, 2, 5, 8, 9, 10, 11, 12, 14, 15 | 3, 4, 6, 7, 13 | `M8-B1B-007`, `M8-B1B-014`, `M8-B1B-015`, `M8-B1B-016`, `M8-B1B-017` |
| `appA_notation_glossar.tex` | 1, 2, 4-7, 9-15 | 3, 8 | `M8-B1B-018` |
| `appE_band1_loesungen.tex` | 1-6, 9-15 | 7, 8 | `M8-B1B-015`, `M8-B1B-019` |

---

## 4. Complete Finding Register (`M8-B1B-001`..`M8-B1B-019`)

| ID | Sev | Category | Location (`.tex` : lines, PDF p.) | Summary |
|---|---|---|---|---|
| `M8-B1B-001` | P1 | `leitbeispiel_continuity` | `ch08:16-18` (p. 107) | `DID-002`: `LB-05` crane (`C13`) promised in frontmatter, only 1-clause mention in `ch08`; missing sketch, FBD, Lagrange, ODE/DAE, linearization, eigenfrequencies |
| `M8-B1B-002` | P1 | `leitbeispiel_continuity` | `ch09:40-41` (p. 120) | `DID-002`: `LB-05` (`C13`) pulse mentioned in passing without hybrid brake/emergency-stop automaton |
| `M8-B1B-003` | P1 | `visual_engineering` | `ch06:284-285` (p. 86) | `DID-001`: Only 1 plot (`fig_I_06`); missing RK stage geometry, PI loop, Hermite overshoot diagrams |
| `M8-B1B-004` | P1 | `visual_engineering` | `ch07:299-300` (p. 101) | `DID-001`: Only 1 plot (`fig_I_07`); missing Newton/Radau/BDF wedges + stray green contour dot at `Re(z) ~ 1.5` |
| `M8-B1B-005` | P1 | `visual_engineering` | `ch08:194-195` (p. 112) | `DID-001`: Only 1 plot (`fig_I_08`); missing RC schematic, pendulum/crane FBD, RATTLE circle/tangent projection diagram |
| `M8-B1B-006` | P1 | `visual_engineering` | `ch09:154-155` (p. 124) | `DID-001`: Only 1 plot (`fig_I_09`); missing hybrid automaton, grazing/root-failure, Saltation shift, Filippov diagrams |
| `M8-B1B-007` | P1 | `visual_engineering` | `ch10:183-184` (p. 136) | `DID-001`: Only 1 plot (`fig_I_10`); missing CFL cone, FV flux/Minmod, FEM hat basis, selection flowchart |
| `M8-B1B-008` | P1 | `didactic_sufficiency` | `ch06:38-240` (p. 79) | `DID-003`: Inverted Butcher-before-intuition order, DP5(4) construction opaque, PI exponents unmotivated |
| `M8-B1B-009` | P1 | `mathematical_rigor` | `ch06:372-413` (p. 89) | Listing 6.1 caption promises Hermite check absent in code; `rk23` (`31` steps) vs `rk_adaptiv.py` (`38` steps) unexplained |
| `M8-B1B-010` | P1 | `reconstruction_gap` | `ch07:236-242` (p. 99) | `ESDIRK 3/2a` Butcher tableau omitted from `ch07`; `alg:I_7_esdirk` unreconstructible without reading `embedded23.py` |
| `M8-B1B-011` | P2 | `mathematical_rigor` | `ch07:176-398` (p. 97) | `DID-003`: Undefined Neumann-series leap, un-derived variable BDF2, unexplained `A(alpha)`, `"vier"` vs 6 lab files |
| `M8-B1B-012` | P1 | `mathematical_rigor` | `ch08:112-190` (p. 111) | Missing RATTLE elimination & general holonomic form, unproven symplecticity, unintroduced Pantelides, skipped MVT step |
| `M8-B1B-013` | P1 | `reconstruction_gap` | `ch09:59-118` (p. 120) | Missing Brent IQI formula/pseudocode, un-derived `(1+h/4)` Hermite bound, missing Saltation composition rule |
| `M8-B1B-014` | P1 | `mathematical_rigor` | `ch10:87-184` (p. 133) | Diffusion `r` mislabeled `"CFL-Bruch"`, skipped modified-PDE/FEM/CP2 derivations, undefined `rho`, compressed paradigm bullets |
| `M8-B1B-015` | P1 | `language_editorial` | `ch06:38-453` (p. 81) | Systemic PDF ref bug: `\kapref` prints `"Abschn."`, box refs print section numbers (`Satz 6.1.1`, `Alg. 6.5`, `Bsp. 7.5`), duplicate `"Band II"` |
| `M8-B1B-016` | P2 | `visual_engineering` | `ch08:371-379` (p. 117) | Orphaned 1-2 line exercise box spillovers (`page-117`, `page-129`, `page-142`) and `"sigma."` orphan (`page-119`) |
| `M8-B1B-017` | P2 | `language_editorial` | `ch06:176-193` (p. 83) | `"siebzigfach bewaehrte"`, `"fuenfster Ordnung"`, and `BDF1- -5` monospace en-dash gap (`ch10:194`) |
| `M8-B1B-018` | P2 | `language_editorial` | `appA:53-78` (p. 144) | Undocumented symbol collisions (`d`, `m`, `w`) and missing symbols (`nu`, `S`, `gamma`, `eta`, `Ma`) in Appendix A |
| `M8-B1B-019` | P3 | `didactic_sufficiency` | `appE:20-299` (p. 157) | Inherited broken box refs in `appE`; minor step omissions in `sol:I_6_4`, `sol:I_7_4`, and `sol:I_10_4` |
