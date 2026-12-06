# M8 Independent Audit Report: Band III Part 1, Appendix B, and Appendix E (Part 1)

- **Audit Shard**: `m8_band3_p1` (acting as Reviewers `A` + `B` + `D` + `E` + `H` + `K`)
- **Reviewed Commit**: `a84b939e0b9598293468337d9d98c9029248ac9a`
- **Artifacts Inspected**:
  1. `book/canonical/band3/00_frontmatter.tex` (`page-011.png`..`page-014.png`)
  2. `book/canonical/band3/ch23_methodik_vergleichsstudien.tex` (`page-015.png`..`page-026.png`)
  3. `book/canonical/band3/ch24_argesim_klassische_systeme.tex` (`page-027.png`..`page-036.png`)
  4. `book/canonical/band3/ch25_argesim_hybride_des_systeme.tex` (`page-037.png`..`page-046.png`)
  5. `book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex` (`page-047.png`..`page-054.png`)
  6. `book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex` (`page-055.png`..`page-064.png`)
  7. `book/canonical/band3/ch28_parallelisierungsstudien.tex` (`page-065.png`..`page-074.png`)
  8. `book/canonical/appendices/appB_argesim_katalog_migration.tex` (`page-141.png`..`page-150.png`)
  9. `book/canonical/appendices/appE_band3_p1_loesungen.tex` (`page-163.png`..`page-173.png`)
- **Persistent Outputs**:
  - `docs/quality/didactic_excellence/coverage/m8_band3_p1_coverage.json`
  - `docs/quality/didactic_excellence/findings/m8_band3_p1_findings.json` (`24` confirmed findings: `M8-B3A-001`..`M8-B3A-024`)
  - `docs/quality/didactic_excellence/reviews/m8_band3_p1_review.md`

---

## 1. Executive Summary

Band III Part 1 (`ch23`-`ch28`) and Appendices `B` and `E` (Part 1) contain strong empirical material, honest reporting of historical `mliqss` timeouts and negative trajectory-transfer results (`DID-006`), and arithmetically accurate solutions across all 30 Part 1 exercises in `appE_band3_p1_loesungen.tex`.

However, full line-by-line source reading, numerical verification against `argesim_benchmarks/models/`, and rendered PDF PNG inspection revealed **24 confirmed defects** (`18 P1`, `6 P2`, `0 P0`), including several cross-module contradictions and severe didactic compression (`DID-001`, `DID-002`, `DID-003`):

1. **Cross-Chapter / Figure / Model Contradictions (`P1`)**:
   - `ch26` (`fig:III_04` Panel B, `page-050.png`): Prose (`ch26:126, 243`) claims error decreases smoothly over `dx = 8, 4, 2 m`, whereas `fig_04_c19r_groundwater` (`generate_band3_figures.py:444-448`) actually plots error **rising** from `0.07474` (`dx=4`) to `0.11773` (`dx=2`) due to mixed even/odd grids and source-offset shifts (`M8-B3A-014`).
   - `ch24` (`fig:III_02` Panel B, `page-031.png`): Prose (`ch24:153`) reverses `(y_1, y_2)` axes (`waagerecht` / `senkrecht`) relative to `fig:III_02` Panel B (`M8-B3A-007`), and `ch24:67-70` omits C07 pendulum damping `-(d/m)*omega` present in `appB:168` and `fig:III_02` Panel C (`M8-B3A-008`).
   - `ch26` vs `appB` & `c19_groundwater.py`: `ch26` omits C19R nominal isotropic parameters while `bsp:III_4_step_bound` and `ex:III_4_2` label an anisotropic `D_x = 0.864 m^2/d` (20x larger) grid as `'C19R-Gitter'` (`M8-B3A-015`).
2. **Missing Derivations & Severe Compression (`DID-003`, `P1`)**:
   - `ch23` (`subsec:III_1_messplanung`, `page-019.png`): Quantized channels, harmonic minimax, DP recursion `C(A,k)`, dual affine witness `r <= 1`, and `'gelerntes Aktionsnetz'` are compressed into 33 lines without definitions or worked chapter examples (`M8-B3A-004`).
   - `ch25` (`satz:III_3_c09_sampling`, `page-038.png`): `T_ab < ln(3)/0.05` is stated without the ZOH closed-loop derivation or the required gain condition `gamma = K/(A_t * alpha) = 2`, despite `Verstaendnisfrage 2` asking about `ln 3` (`M8-B3A-011`).
   - `ch27` (`subsec:III_5_komponenten_qss`, `subsec:III_5_transient_hankel`): Relies on Rank-24 POD-Galerkin ROM, 24-mode Hankel correction `u_Hankel`, Fourier time kernels, and 64-tanh neural timesteppers prior to `ch32` without mathematical definitions (`M8-B3A-018`).
3. **HPC & Numerical Correctness (`P1`)**:
   - `ch23`: `alg:III_1_evaluation` Step 5 omits secondary tie-break `S` ascending, and `fig:III_01` Panel A clamps zero errors to `1e-12` and includes `S > 1` in `Pareto-Front (2)` (`M8-B3A-005`).
   - `ch26`: `tvd_advection_1d_rhs` leaves outflow `flux[n] = 0.0` (closed wall) (`M8-B3A-016`).
   - `ch27`: `lbm_step_cavity` overwrites corners order-dependently after periodic `np.roll` and omits `L=N` vs `L=N-1` scaling (`M8-B3A-017`).
   - `ch28`: Applies strong-scaling Karp-Flatt `f_e` to weak scaling, hides `ProcessPoolExecutor` spawn cost under `E_weak(4) = 31.1%`, and mixes pinned local runs with `--oversubscribe` virtualized cluster runs in `tab:III_6_summary` (`M8-B3A-020`).
4. **Cross-Volume References, Leitbeispiele (`DID-002`), & Visuals (`DID-001`)**:
   - `preamble.tex` causes `\kapref{ch:*}` and `\volref` in `00_frontmatter.tex` (`page-011.png`, `page-013.png`) and `appB` (`page-142.png`) to emit `'Abschn.'` and drop Band I/II pointers (`M8-B3A-001`, `M8-B3A-022`).
   - `tab:band3_leitbeispiele` promises `LB-01` `RMSE/sigma_y` in `ch23` (absent) and omits `LB-05` links in `ch24`/`ch25` (`M8-B3A-002`).
   - Each chapter relies on a single 2- or 4-panel result plot (`fig_III_01`..`fig_III_06`); principle diagrams (Evidence Gates, DP tree, C03/C21 circuits, HyperTime timelines, FVM fixed-centers vs fixed-faces, Peaceman radius, D2Q9 stencil, half-way bounce-back, GIL/SMT, MPI halos, Time Warp rollbacks) are absent (`M8-B3A-003`, `M8-B3A-006`, `M8-B3A-010`, `M8-B3A-013`, `M8-B3A-016`, `M8-B3A-018`, `M8-B3A-020`).
   - Visual/editorial PDF defects: `fig:III_03` Panels B & C legend collisions (`page-040.png`), `fig:III_02` Panel A `'r(t) (Zentren)'` (`page-031.png`), `ch28:26` tautologies `'T_1 = T_1'` (`page-065.png`), low-contrast `Gl. (4.5)` / `Gl. (5.5)` in `rechenbeispiel` headers (`page-051.png`, `page-059.png`), and unconverted ASCII `fuer`/`Ueberblendung`/`Dolan-More` in listing captions (`M8-B3A-009`, `M8-B3A-019`, `M8-B3A-021`).

---

## 2. 15-Criterion Didactic Sufficiency Summary (`ch23`..`ch28`)

| Chapter | Strongest Aspects | Primary Sufficiency Failures (Criteria) | Linked Findings |
|---|---|---|---|
| `III.1` (`ch23`) | Problem motivation (C1-C2), budget near zero-crossing (C10), Dolan-More hand example (C9), mLIQSS historical boundary | Compression of DP, dual witness, harmonic minimax, Aktionsnetz (C3, C4, C7, C9, C13, C15); missing diagrams (C6); Pareto tie-break & `fig:III_01` mismatch | `M8-B3A-004`, `M8-B3A-005`, `M8-B3A-006`, `M8-B3A-021` |
| `III.2` (`ch24`) | Crisp taxonomy of stiff/invariant/collision regimes (C11), C05/C21 hand calculations | C05 axes reversal vs `fig:III_02`B (C6); C07 missing damping vs `appB` (C3, C8); C03/C11/C15/C21 equation & diagram compression (C3, C4, C7, C9, C13, C15) | `M8-B3A-007`, `M8-B3A-008`, `M8-B3A-009`, `M8-B3A-010`, `M8-B3A-021` |
| `III.3` (`ch25`) | `HyperTime` `(t, m)` determinism, Hoeffding vs CLT contrast, Python scheduler | Missing ZOH gain `gamma=2` derivation for `ln(3)` (C3, C4, C7, C8, C13); 9 DES benchmarks compressed to 17 lines without diagrams (C4, C6, C9); `bsp:III_3_c10` phantom conflict; `fig:III_03` legend overlaps | `M8-B3A-011`, `M8-B3A-012`, `M8-B3A-013`, `M8-B3A-021` |
| `III.4` (`ch26`) | Peclet sign-change explanation, subgrid cell-averaging vs point value insight | `fig:III_04`B uptick contradicts prose (C6, Sci.); C19R isotropic vs `D_x=0.864` mismatch (C3, C8, C9); `tvd_advection_1d_rhs` closed outflow (C12, C15); unproved TVD CFL factor 2 & Peaceman link (C7) | `M8-B3A-014`, `M8-B3A-015`, `M8-B3A-016`, `M8-B3A-021` |
| `III.5` (`ch27`) | Model vs time error decomposition, honest negative trajectory table (`0/14` vs `8/14` endpoints, `DID-006`) | Undefined POD/Hankel/Fourier/64-tanh operators prior to `ch32` (C3, C4, C7, C13, C15); `lbm_step_cavity` corner overwrite & `L=N` vs `L=N-1` gap (C8, C12, C15); missing D2Q9/bounce-back/Hermite diagrams (C6) | `M8-B3A-017`, `M8-B3A-018`, `M8-B3A-021` |
| `III.6` (`ch28`) | Physical cores vs SMT distinction (`p=2` vs `p=4`), GIL negative speedup, `sched_getaffinity` caveat (`DID-006`) | Un-derived Karp-Flatt (C4, C7); strong `f_e` applied to weak scaling & spawn cost unseparated (C8, C10); cluster unpinned rows mixed in `tab:III_6_summary`; interface band allocation undefined (C13); macro tautologies `T_1=T_1` | `M8-B3A-019`, `M8-B3A-020`, `M8-B3A-021` |

---

## 3. Finding Index (`M8-B3A-001` .. `M8-B3A-024`)

- `M8-B3A-001` (`P1`, `00_frontmatter.tex:11-100`, p. 11): `\kapref` / `\volref` render as `Abschn.` instead of `Kap.` / `Anhang`.
- `M8-B3A-002` (`P1`, `00_frontmatter.tex:60-80`, p. 13): `LB-01` `RMSE/sigma_y` promised for `ch23` is absent (`DID-002`).
- `M8-B3A-003` (`P2`, `00_frontmatter.tex:55-101`, p. 13): Missing cross-volume learning maps and orphaned `merksatz` on p. 14.
- `M8-B3A-004` (`P1`, `ch23:156-189`, p. 19): Severe compression of `subsec:III_1_messplanung` (DP, dual witness, harmonic minimax, Aktionsnetz).
- `M8-B3A-005` (`P1`, `ch23:197-370`, p. 21): Alg. 1 Pareto tie-breaking gap + `fig:III_01` Panel A floor/infeasible Pareto & `'rechts unten'` mismatch.
- `M8-B3A-006` (`P2`, `ch23:142-422`, p. 18): Unexplained 520-run suite, cryptic `tab:III_1_messplanung`, missing methodology diagrams (`DID-001`).
- `M8-B3A-007` (`P1`, `ch24:153-155`, p. 31): `ch24:153` swaps `(y_1, y_2)` axes relative to `fig:III_02` Panel B.
- `M8-B3A-008` (`P1`, `ch24:67-188`, p. 28): `ch24` C07 omits damping `-(d/m)*omega` present in `appB`, `fig:III_02`C, and `c07_constrained_pendulum.py`.
- `M8-B3A-009` (`P2`, `ch24:93-155`, p. 31): `fig:III_02`A stray legend `'r(t) (Zentren)'` and C12 gap/radius notation drift.
- `M8-B3A-010` (`P1`, `ch24:37-124`, p. 28): Compression & missing sketches for C03, C11, C15, C21 (`DID-001`, `DID-003`).
- `M8-B3A-011` (`P1`, `ch25:66-273`, p. 38): `satz:III_3_c09_sampling` omits ZOH derivation and gain `gamma=2` behind `ln(3)`.
- `M8-B3A-012` (`P2`, `ch25:135-142`, p. 41): `bsp:III_3_c10` references phantom waiting candidate at `G_3` and differs from `appB:302`.
- `M8-B3A-013` (`P1`, `ch25:34-113`, p. 37): 9 DES models compressed to 17 lines without diagrams; `fig:III_03`B/C legend overlaps; blank p. 46.
- `M8-B3A-014` (`P1`, `ch26:126-244`, p. 50): `ch26` claims smooth `dx=8,4,2` convergence while `fig:III_04`B error rises from `dx=4` to `dx=2`.
- `M8-B3A-015` (`P1`, `ch26:37-309`, p. 48): C19R omits nominal parameters and uses anisotropic `D_x=0.864` in `bsp:III_4_step_bound`/`ex:III_4_2`.
- `M8-B3A-016` (`P1`, `ch26:24-233`, p. 48): `tvd_advection_1d_rhs` closed outflow, unproved CFL factor 2, Peaceman/coupled-diff gaps, missing diagrams.
- `M8-B3A-017` (`P1`, `ch27:34-225`, p. 60): `lbm_step_cavity` periodic wrap + corner overwrite order; missing `L=N` vs `L=N-1` distinction.
- `M8-B3A-018` (`P1`, `ch27:76-281`, p. 57): Undefined POD/Hankel/time-kernel operators before `ch32`, compressed `CP2/3`, missing D2Q9/Hermite diagrams.
- `M8-B3A-019` (`P2`, `ch28:26-33`, p. 65): Rendered macro tautologies `'T_1 = T_1'`, `'p = p'`, `'T_p = T_p'` and wrapped eq. `(6.1)` tag.
- `M8-B3A-020` (`P1`, `ch28:26-240`, p. 65): Un-derived Karp-Flatt, weak-scaling `f_e` & spawn overhead, unpinned cluster rows in `tab:III_6_summary`, undefined interface band allocation, missing HPC diagrams.
- `M8-B3A-021` (`P2`, `ch26:159-180`+, p. 51): Low-contrast `Gl. (4.5)` / `Gl. (5.5)` in `rechenbeispiel` headers and ASCII listing captions in `ch23`-`ch27`.
- `M8-B3A-022` (`P1`, `appB:41-102`, p. 142): `\volref` drops Band I/II pointers and multi-chapter ranges in `Tab. B.1` / `Tab. B.2`.
- `M8-B3A-023` (`P1`, `appB:166-251`, p. 144): `appB` C07/C12/C19R parameter drift vs `ch24`/`ch26`, omitted C21 RLC ODEs, blank p. 150.
- `M8-B3A-024` (`P2`, `appE_band3_p1_loesungen.tex:95-371`, p. 165): All 30 numerical answers verified exact; minor `lambda_2` vs `lambda_1` drift, English decimal dot `0.74074`, inherited `gamma=2`/`D_x` omissions, and missing `/dt` in `sol:III_5_5`.
