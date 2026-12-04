# M8 Read-Only Audit Review: Band I Part 1 (`00_frontmatter`, `ch01`--`ch05`, `appE_band1_p1`)

- **Audit Shard**: Band I Part 1 (acting as **Reviewer A** Mathematical Rigor, **Reviewer B** Didactic Excellence, **Reviewer H** Bachelor Student Reconstruction, **Reviewer K** Language and Editorial Quality)
- **Reviewed Commit**: `a84b939e0b9598293468337d9d98c9029248ac9a`
- **PDF Edition**: `docs/ARGESIM_Band_I_Grundlagen.pdf` (rendered PNG pages `page-009.png`..`page-078.png` and `page-149.png`..`page-157.png`)
- **Coverage Artifact**: `docs/quality/didactic_excellence/coverage/m8_band1_p1_coverage.json` (`66` unique section records across `7` files; `52` `finding`, `14` `pass`; `0` schema/sufficiency errors)
- **Findings Artifact**: `docs/quality/didactic_excellence/findings/m8_band1_p1_findings.json` (`18` confirmed findings `M8-B1A-001`..`M8-B1A-018`; `0` schema errors)

---

## 1. Executive Summary

Band I Part 1 establishes a mathematically sound foundation on arithmetic, conditioning, Taylor remainders, state-space representation, Picard--Lindeloef uniqueness, and explicit one-step methods: **no `P0` fundamental mathematical errors** were found in the checked derivations, proofs, or Appendix E Part 1 hand solutions, and the PR `#106` Codex P2 fix on energy drift vs. modified-Hamiltonian bounded oscillation (`ch05:258, 506, 511`) is verified present in source and PDF.

However, under the strict `v11.0` 15-point Didactic Sufficiency Criteria, Papula-style progressive narration, and Bachelor student reconstruction (`Reviewer H`), **18 confirmed findings (`14 P1`, `4 P2`)** block didactic sufficiency across four systemic areas:

1. **`DID-001` (Missing Geometric/Explanatory Figures & Plot Legibility)**: Sections explicitly titled for geometric intuition (`sec:I_2_geometrie`, `sec:I_3_geometrie`, `sec:I_5_geometrie`) promise control volumes, free-body diagrams, circuit schematics, norm balls (`Normkugeln`), Taylor parabolas, and slope fields, yet contain only multi-panel simulation result plots (`fig:I_01`..`fig:I_05`). Several existing plots suffer from legend-curve overlaps (`fig:I_01` Panel B, `fig:I_04` Panels A--C), label collisions (`fig:I_05b` Panels A--B), or unit/symbol mismatches (`fig:I_01` Panel C, `fig:I_04` Panel A, `fig:I_05` Panel A).
2. **`DID-002` (Leitbeispiel Continuity, esp. `LB-05`)**: `00_frontmatter.tex:82` (`tab:band1_leitbeispiele`) promises `LB-05` (Crane with swinging load / `C13`) entry in `ch02`, while `REQ-09` requires crane modeling and state-space/linearization in Band I (`ch02`, `ch04`, `ch08`, `ch09`). Neither `ch02` nor `ch04` contains any mention of `LB-05`, crane, or `C13`.
3. **`DID-003` & `DID-005` (Mathematical Compression & Reconstruction Gaps)**: Core concepts (elliptic-integral substitution in `ch01`; 2-block observability, pendulum torque, and nonlinear tank solution in `ch02`; tangent projection, full SVD construction, Radau-IIA orthogonality, Peano kernels, Liouville non-elementary integrals, and weak derivatives in `ch03`; 3rd-order cascade, matrix exponential derivative, and damped pendulum period in `ch04`; Butcher-tableau motivation before order conditions, $p=3,4$ order conditions, and Riccati-to-Airy enclosure in `ch05`) are compressed to single dense paragraphs or omit key intermediate steps needed for independent student reconstruction.
4. **Cross-Reference, Mechanical Box Labels, and PDF Typography (`M8-B1A-001`, `M8-B1A-003`, `M8-B1A-013`)**: `00_frontmatter.tex:44` enforces mechanical `(Niveau A/C/D/E/F/H)` box labels across every chapter; `\kapref` and `\volref` render chapters and appendices as `Abschn.` (e.g., `Abschn. A`, `Abschn. 2`); `\label` inside `tcolorbox` captures subsection numbers instead of box counters (`Satz 3.3` vs. `Satz 2`, `Bsp. 1.4` vs. `Rechenbeispiel 1`); listing captions print raw ASCII umlaut transliterations (`Eigenstaendiges`, `fuer`, `Ausloeschung`); and `ch04` leaves an ~85% empty orphan-heading page (`page-058.png` / p. 44) plus blank verso pages with running headers (`page-014.png`, `page-064.png`).

---

## 2. 15-Criterion Didactic Sufficiency Matrix (`ch01`--`ch05`)

Criteria 1--15 from `SPEC Section 6.1` (`tools/review_workflows/common.py`):

| Criterion | `ch01` | `ch02` | `ch03` | `ch04` | `ch05` | Primary Finding(s) |
|---|---|---|---|---|---|---|
| 1. Underlying problem understandable | `pass` | `pass` | `pass` | `pass` | `pass` | -- |
| 2. Need for method motivated | `pass` | `pass` | `finding` | `pass` | `finding` | `M8-B1A-009`, `M8-B1A-014` |
| 3. Essential prerequisites introduced | `pass` | `pass` | `finding` | `pass` | `pass` | `M8-B1A-009` |
| 4. Mathematical idea developed | `pass` | `finding` | `finding` | `finding` | `finding` | `M8-B1A-007`, `009`, `012`, `014` |
| 5. Physical interpretation explained | `pass` | `pass` | `pass` | `pass` | `pass` | -- |
| 6. Geometric interpretation explained | `finding` | `finding` | `finding` | `finding` | `finding` | `M8-B1A-005`, `006`, `010`, `013`, `015` |
| 7. Nontrivial derivation steps present | `finding` | `finding` | `finding` | `finding` | `finding` | `M8-B1A-004`, `007`, `009`, `012`, `014` |
| 8. Assumptions and limitations explicit | `pass` | `pass` | `pass` | `pass` | `pass` | `M8-B1A-017` (table gap) |
| 9. Worked numerical examples available | `pass` | `pass` | `pass` | `pass` | `finding` | `M8-B1A-014` (Riccati-Airy) |
| 10. Typical misunderstandings addressed | `pass` | `pass` | `pass` | `pass` | `pass` | -- |
| 11. Alternative methods considered | `pass` | `pass` | `pass` | `pass` | `pass` | -- |
| 12. Relationship to implementation explained | `pass` | `pass` | `pass` | `pass` | `pass` | `M8-B1A-003` (ASCII captions) |
| 13. Student can reconstruct method | `finding` | `finding` | `finding` | `finding` | `finding` | `M8-B1A-004`, `007`, `009`, `012`, `014` |
| 14. Student can apply to new problem | `pass` | `finding` | `finding` | `finding` | `pass` | `M8-B1A-002`, `008` (`LB-05`) |
| 15. Student can implement algorithm | `pass` | `pass` | `pass` | `pass` | `pass` | -- |

---

## 3. Source-by-Source & Page-by-Page Findings Summary

### 3.1 `00_frontmatter.tex` (PDF pp. 9--14; `page-009.png`..`page-014.png`)
- **Strengths**: Engaging opening Euler energy-growth diagnostic (`E0 = 0.0200 J` vs. `+0.0008 J` in one step), clear three-volume roadmap, explicit dot/prime and decimal-comma conventions.
- **Defects**:
  - `M8-B1A-001` (`P1`): Mandates mechanical 8-level A--H box structure (`sec:band1_didaktik`, PDF p. 10), echoed by `(Niveau A/C/D/E/F/H)` tags across `ch01`--`ch05`.
  - `M8-B1A-002` (`P1`): `tab:band1_leitbeispiele` (PDF p. 12) announces `LB-05` in `ch02`, which is absent from `ch02` and `ch04`.
  - `M8-B1A-003` (`P1`): `\kapref`/`\volref` print `Abschn. 2`, `Abschn. A (S. 129)`; `tab:band1_leitbeispiele` has wide justified gaps in narrow `X`-columns; `page-014.png` (xiv) is blank with a running header.

### 3.2 `ch01_motivation_modellierung.tex` (PDF pp. 15--26; `page-015.png`..`page-026.png`)
- **Strengths**: Excellent distinction among modeling error, discretization error, and physical validation (`tab:I_1_pendelperiode`, `def:I_1_verif_valid`); clean integrating-factor derivation (`subsec:I_1_skalierung`) and cooling-sensor hand calculation (`bsp:I_1_abkuehlung`).
- **Defects**:
  - `M8-B1A-004` (`P1`): Elliptic integral substitution (`ch01:75-83`, p. 17) skips intermediate half-angle steps and the `22.93 deg` threshold derivation; backward-difference noise bound (`ch01:100`, p. 18) and inhomogeneous heater solution (`ch01:359`, p. 24) are stated without derivation.
  - `M8-B1A-005` (`P1`): Lacks physical pendulum/sensor sketches and tangent-step geometry; `fig:I_01` (p. 20) has Panel B legend-curve overlap, Panel C axis label `Dimensionslose Zeit t [-]` (contradicting `00_frontmatter.tex:106`) and misleading `steifer Abfall` legend on a flat `f(t)` curve, and `h` vs. `Delta t` inconsistency in Panel A.
  - `M8-B1A-003` (`P1`): Box ref mismatches (`Def. 1.2.2`, `Bsp. 1.4`, `Alg. 1.5`), raw ASCII `Listing 1.1` caption with orphaned line 1 on p. 22, and stretched justification in `Aufgabe 1.4` (p. 26).

### 3.3 `ch02_phaenomene_zu_modellen.tex` (PDF pp. 27--38; `page-027.png`..`page-038.png`)
- **Strengths**: Unified control-volume balance template (`eq:I_2_allg_bilanz`); thorough `LB-01` energy balance, `LB-02` RC ODE/DAE switching consistency (`eq:I_2_rc_stromsprung`), and `LB-03` (`C01`) stoichiometric conservation (`eq:I_2_c01_atom_bilanz`); clear `bsp:I_2_hand` worked example.
- **Defects**:
  - `M8-B1A-006` (`P1`): `sec:I_2_geometrie` (p. 32) is titled `Kontrollvolumina, Freischnitt und Schaltzeichen` yet contains zero control-volume, free-body, or circuit diagrams; `fig:I_02` Panel C places an orange steady-state marker (`f* = 10`) at `t = 0` on radiation-off decay curves.
  - `M8-B1A-007` (`P1`): `subsec:I_2_therm_pendel`..`subsec:I_2_tank_vertraege` (pp. 30--31) compress pendulum torque, 2-block thermal eigenvalues/observability (`HA = -aH`), nonlinear tank Riccati integration, and DAE/PDE distinctions without intermediate steps; `\jac_{\tdot{\statevec{y}}}` renders with a clipped/barely visible dot on p. 31.
  - `M8-B1A-008` (`P1`): `LB-05` (Crane / `C13`) is completely missing from `ch02`.

### 3.4 `ch03_mathematische_grundlagen.tex` (PDF pp. 39--52; `page-039.png`..`page-052.png`)
- **Strengths**: Rigorous Fubini integral-remainder proof (`satz:I_3_taylor`, pp. 42--43), clean conditioning bound (`satz:I_3_kondition`, p. 41), IEEE-754 cancellation analysis (`eq:I_3_konjugiert`), ULP-protected Brent-Dekker pseudocode (`alg:I_3_brent`), and finite-difference crossover experiment (`tab:I_3_fd_crossover`).
- **Defects**:
  - `M8-B1A-009` (`P1`): Heavy compression in orthogonal projection (`ch03:63`), SVD (`subsec:I_3_svd`: omits existence/geometry, `v_2/u_2`, rectangular cases, and proof of `||K^{-1}||_2 = 1/sigma_min`), Gauss/Radau polynomial division, Peano kernel + unintroduced `Pumpenintegral` + opaque Liouville remark (`subsubsec:I_3_trapez_liouville`), and mixed Fourier/PDE-weak-form/weak-derivative/1D-regression (`subsec:I_3_fourier`).
  - `M8-B1A-010` (`P1`): `sec:I_3_geometrie` (p. 46) promises `Normkugeln` and `Taylor-Parabel`, but `fig:I_03` omits norm balls, Taylor approximations, Fubini triangle `Delta`, SVD geometry, and Newton/bisection diagrams.
  - `M8-B1A-011` (`P2`): Minor rounding discrepancy (`0,162761 ml` vs. exact `2000/12288 = 0,1627604... ml`) and missing `1000 ml` factor in `G(1)` (`ch03:256`, p. 44).

### 3.5 `ch04_dynamische_systeme_zustandsraum.tex` (PDF pp. 53--64; `page-053.png`..`page-064.png`)
- **Strengths**: Complete bidirectional order-reduction proof (`satz:I_4_ordnungsreduktion`), rigorous Picard--Lindeloef and Gronwall proof (`satz:I_4_picard`) with sharp counterexamples (`2*sqrt(|y|)` and `y^2`), and clean damped-pendulum equilibrium hand example (`bsp:I_4_pendel`).
- **Defects**:
  - `M8-B1A-008` (`P1`): `LB-05` crane state-space/linearization is absent from `ch04`.
  - `M8-B1A-012` (`P1`): Skips 3rd-order cascade root derivation (`ch04:117`), `d/dt(e^{tA}) = A e^{tA}` and defective modes, 2D trace-determinant geometric derivation, Lyapunov theorem statement, and damped pendulum period `T = 2*pi/sqrt(omega0^2 - gamma^2)` derivation (`ch04:132-173`).
  - `M8-B1A-013` (`P1`): Severe page-break gap on p. 58 (book p. 44, ~85% empty with orphaned `4.5` heading) and blank p. 64 (p. 50); `fig:I_04` (p. 57) uses `x [m]` instead of `q [m]` and has legend overlaps in all three panels; `eq:I_4_linearisierung` misplaces the dot over `delta`; `alg:I_4_zustandsraum` step 3 fraction collides vertically; lacks Picard/Lipschitz diagrams.

### 3.6 `ch05_ode_explizit.tex` (PDF pp. 65--78; `page-065.png`..`page-078.png`)
- **Strengths**: Rigorous Lax--Richtmyer one-step convergence proof (`satz:I_5_konvergenz`, p. 68), clear normalized phase-circle geometric proof of Euler energy growth (`eq:I_5_euler_energie`, p. 69), solid hand example (`bsp:I_5_vergleich`), and verified PR `#106` Codex P2 distinction on secular drift vs. bounded modified-Hamiltonian oscillation (`ch05:258, 506, 511`).
- **Defects**:
  - `M8-B1A-014` (`P1`): Introduces general Butcher tableau (`def:I_5_erk`, p. 66) before motivating 2nd-order stage weights (violating `SPEC Sec. 8.4`), omits Euler/Midpoint/Heun tableaux and $p=3,4$ order conditions, misprints `b = (1,4,1)/6^T` (p. 67), and omits the Riccati-to-Airy derivation and tail-bound proofs (`W`, `D`, `2a_7`, `42a_7`) in the `Zusatzbeispiel` (p. 74).
  - `M8-B1A-015` (`P1`): Lacks slope-field and geometric stage-construction figures (`sec:I_5_geometrie`, p. 72); `fig:I_05b` (p. 70) has two text-curve collisions; `fig:I_05` Panel A (p. 72) labels x-axis `Zeit t [-]` despite `h = 0,25 s`.
  - `M8-B1A-016` (`P2`): `tab:I_5_energie` (p. 71) lists `1001` steps for `euler (h = 0,01 s)` over `[0, 10 s]` without explaining the binary64 loop-termination overshoot.
  - `M8-B1A-017` (`P2`): `tab:I_5_energie` omits a Stoermer--Verlet row on the same `LB-01` oscillator parameters for direct comparison with `rk4`/`rk45`.

### 3.7 `appE_band1_p1_loesungen.tex` (PDF pp. 149--157; `page-149.png`..`page-157.png`)
- **Strengths**: All 20 exercises (`ex:I_1_1`..`ex:I_5_4`) have complete, numerically verified solutions (`sol:I_1_1`..`sol:I_5_4`) aligned with chapter numbering and back-references (`Aufg. 1.1`..`Aufg. 5.4`).
- **Defects**:
  - `M8-B1A-018` (`P2`): Inherits `preamble.tex` cross-reference bugs (`Abschn. 4`, `Satz 3.3`, `Bsp. 3.6`, `Satz 4.2`); `sol:I_2_2` c) omits units inside the intermediate quotient `-6,0 / 2,0`; `sol:I_5_2` c) stops at `N = 402` without checking the discrete bound `(1 + 4*(1/402)^2)^402 < 1,01`.

---

## 4. Confirmed Findings Index (`M8-B1A-001`..`M8-B1A-018`)

| Finding ID | Severity | Category | Location (Source & PDF Page) | Summary |
|---|---|---|---|---|
| `M8-B1A-001` | `P1` | `didactic_sufficiency` | `00_frontmatter.tex:41-55` (p. 10) | Mechanical A--H checkboxing and `(Niveau X)` tags across `ch01`--`ch05` |
| `M8-B1A-002` | `P1` | `leitbeispiel_continuity` | `00_frontmatter.tex:69-89` (p. 12) | Frontmatter Table 1 promises `LB-05` in `ch02` without prose (`DID-002`) |
| `M8-B1A-003` | `P1` | `language_editorial` | `00_frontmatter.tex:11-109` (p. 9+) | `\kapref`/`\volref` print `Abschn.`; `tcolorbox` labels mismatch headers; ASCII listing captions; blank versos |
| `M8-B1A-004` | `P1` | `reconstruction_gap` | `ch01:63-101, 359` (pp. 17--18, 24) | Skipped steps in elliptic integral, FD noise bound, and heater ODE (`DID-003`) |
| `M8-B1A-005` | `P1` | `visual_engineering` | `ch01:181-192` (p. 20) | Missing `ch01` physical/tangent sketches; `fig:I_01` legend overlap & axis/legend errors (`DID-001`) |
| `M8-B1A-006` | `P1` | `visual_engineering` | `ch02:213-224` (p. 32) | Missing control-volume/FBD/circuit diagrams; `fig:I_02` Panel C `t=0` marker (`DID-001`) |
| `M8-B1A-007` | `P1` | `didactic_sufficiency` | `ch02:140-195` (pp. 30--31) | Compressed pendulum, observability, Riccati tank, PDE/DAE; clipped dot on `J_{\dot{y}}` (`DID-003`) |
| `M8-B1A-008` | `P1` | `leitbeispiel_continuity` | `ch02:29-212`, `ch04` (pp. 27, 53) | Complete absence of `LB-05` Crane / `C13` in `ch02` and `ch04` (`DID-002`, `REQ-09`) |
| `M8-B1A-009` | `P1` | `didactic_sufficiency` | `ch03:63-284` (pp. 40--45) | Severe compression on tangent proj., SVD, Radau, Peano, Liouville, weak deriv. (`DID-003`) |
| `M8-B1A-010` | `P1` | `visual_engineering` | `ch03:285-296` (p. 46) | Missing `Normkugeln`, Taylor parabola, Fubini triangle, SVD, Newton/Brent figures (`DID-001`) |
| `M8-B1A-011` | `P2` | `numerical_correctness` | `ch03:256` (p. 44) | `0,162761 ml` rounding vs. `0,1627604 ml` and missing `1000 ml` factor on `G(1)` |
| `M8-B1A-012` | `P1` | `reconstruction_gap` | `ch04:117-174` (pp. 55--57) | Unproved cascade, `e^{tA}`/defective modes, Tab. 4.1, Lyapunov theorem, damped period (`DID-003`) |
| `M8-B1A-013` | `P1` | `visual_engineering` | `ch04:126-258` (pp. 56--64) | Orphan whitespace p. 44, blank p. 50, `fig:I_04` overlaps & `x [m]`, `\dot{\delta}y`, fraction collision |
| `M8-B1A-014` | `P1` | `didactic_sufficiency` | `ch05:59-374` (pp. 66--74) | Butcher before motivation, missing `p=3,4` conditions, `/6^T` typo, unreconstructible Airy enclosure |
| `M8-B1A-015` | `P1` | `visual_engineering` | `ch05:243-315` (pp. 70--72) | Missing slope-field/RK-stage diagrams; `fig:I_05b` collisions; `fig:I_05` Panel A `Zeit t [-]` |
| `M8-B1A-016` | `P2` | `numerical_correctness` | `ch05:261-277` (p. 71) | Unexplained `1001` steps in `tab:I_5_energie` for `h = 0,01 s` (`T/h = 1000`) |
| `M8-B1A-017` | `P2` | `didactic_sufficiency` | `ch05:258-303` (pp. 70--71) | `tab:I_5_energie` lacks Stoermer--Verlet row on matching `LB-01` parameters |
| `M8-B1A-018` | `P2` | `didactic_sufficiency` | `appE_band1_p1:33-324` (pp. 149--157) | Inherited box/chapter ref bugs, missing units in `sol:I_2_2`, missing `N=402` check in `sol:I_5_2` |
