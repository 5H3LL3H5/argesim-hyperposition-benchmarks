# M8 Cold-Start Didactic, Mathematical, Software & Visual Review: Band II Part 1

- **Reviewed Commit**: `a84b939e0b9598293468337d9d98c9029248ac9a`
- **Scope (100% Line-by-Line `.tex` + Rendered Band II PDF PNGs)**:
  1. `book/canonical/band2/00_frontmatter.tex` (`pdf_page` 9..12 / Roman `ix`..`xii`)
  2. `book/canonical/band2/ch11_softwarearchitektur.tex` (`pdf_page` 13..22 / pp. 1..10)
  3. `book/canonical/band2/ch12_ode_solver_adaptiv.tex` (`pdf_page` 23..32 / pp. 11..20)
  4. `book/canonical/band2/ch13_implizit_jacobi_linear.tex` (`pdf_page` 33..42 / pp. 21..30)
  5. `book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex` (`pdf_page` 43..52 / pp. 31..40)
  6. `book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex` (`pdf_page` 53..62 / pp. 41..50)
  7. `book/canonical/band2/ch16_des_devs_kopplung.tex` (`pdf_page` 63..72 / pp. 51..60)
  8. `book/canonical/appendices/appE_band2_p1_loesungen.tex` (`pdf_page` 151..161 / pp. 139..149; Part 1 ends p. 147 / `pdf_page` 159)
- **Reviewer Shard Roles**: Reviewers `A` (Mathematical Rigor), `B` (Didactic Excellence), `C` (Numerical Software Correctness), `F` (Software Architecture), `H` (Bachelor Student Reconstruction), `K` (Language and Editorial Quality), plus W08 visual inspection of every rendered PDF page.
- **Findings Summary**: `17` confirmed structured findings (`P0`: `0`, `P1`: `11`, `P2`: `5`, `P3`: `1`) in `docs/quality/didactic_excellence/findings/m8_band2_p1_findings.json` (`M8-B2A-001`..`M8-B2A-017`).

---

## 1. Executive Verdict

Band II Part 1 has strong architectural clarity in **Ch 11** (`Separation of Concerns`, stateless RHS contracts, `std::span` + `AllocGuard`) and sharp numerical edge-case engineering in **Ch 12/15/16** (`t + h == t` underflow guards, `BS3(2)` blind-spot polynomial, `EventBracket` ULP Fraction guard, `HyperTime` causal tie-breaking). Every numerical calculation in `appE_band2_p1_loesungen.tex` (`E.1`--`E.6`) checks out arithmetically.

However, our cold-start audit confirms **three systemic blockers (`DID-001`, `DID-002`, `DID-003`)** plus **major `W04` algorithmic reconstructibility gaps**, a **formal DEVS definition/proof mismatch in Ch 16**, **babel shorthand corruption inside `\texttt`**, and **figure legend/label collisions on rendered PDF pages**:

1. **`DID-002` (`LB-05` Crane / `C13` & `LB-01..09`)**: `00_frontmatter.tex:67` explicitly announces `LB-05 (C13)` in `ch14` and `ch15`, yet `ch11`, `ch14`, `ch15`, and `appE_band2_p1_loesungen.tex` contain **zero** treatment of the crane model function, state vector, solvers, events, sampling, ZOH, independent reference, convergence, or energy/constraint checks (`M8-B2A-001`). Broader `LB-01`/`LB-02`/`LB-04` promises in Table 1 also lack aligned chapter prose (`M8-B2A-002`).
2. **`W04` Algorithmic Reconstructibility & `DID-003`**: A Bachelor student cannot reconstruct **RK23/RK45/PI** (`ch12`), **ESDIRK 3/2a / Radau IIA / BDF / Colored FD / GMRES-JFNK** (`ch13`), **IDAS DAE BDF / general RATTLE** (`ch14`), **`brentq` / `simulate_hybrid` / Saltation** (`ch15`), or **Coupled Parallel-DEVS coordinator** (`ch16`) from the textbook prose alone (`M8-B2A-004`..`M8-B2A-007`, `M8-B2A-013`).
3. **Mathematical Rigor (`Reviewer A`)**: `ch16` mixes Classic DEVS (`Select`) and Parallel DEVS (`delta_con`, bags) across `Def. 6.1`, `Def. 6.2`, and `Satz 6.1`, conflates `S` vs `Q`, and cites `def:II_6_coupled_devs` (`Def. 6.1.2`) in the closure proof for the resultant atomic model (`M8-B2A-003`). `ch14` omits `F_{\dot{z}}=0` in `eq:II_4_dae_newton_mat`, leaves general RATTLE underived (`M8-B2A-006`), and drifts on Lagrange multiplier mass convention vs `ch11`/`appE`. `ch11:142-148` states the `(2h)^5/120` RK4 remainder bound without proving the alternating-series condition (`M8-B2A-017`).
4. **`DID-001` & `W08` Visual/Editorial Quality (`Reviewers B, G, K`)**: Every chapter `ch11`--`ch16` has only **1 figure** (mostly result plots, missing core principle diagrams, `M8-B2A-008`); **all 6 figures** have legend/label collisions with curves or arrows (`fig:II_01`, `fig:II_02`, `fig:II_06` severe, `M8-B2A-009`; `fig:II_03`--`fig:II_05` moderate, `M8-B2A-010`); straight quotes inside `\texttt{...}` trigger `ngerman` babel shorthands rendering `"eqss"`, `"step..."`, `"scheduler..."` as **`[e-diaeresis]qss"`**, **`[sharp-s]tep..."`**, and **`[sharp-s]cheduler..."`** (`M8-B2A-011`); and `00_frontmatter.tex:92` prints raw `\texttt{...}` (`M8-B2A-012`).

---

## 2. Fifteen-Criterion Didactic Sufficiency Assessment by Chapter

Legend: `PASS` = sufficient at undergraduate level; `GAP` = confirmed pedagogical, mathematical, or W04 deficiency.

| Criterion | Ch 11 (`II.1`) | Ch 12 (`II.2`) | Ch 13 (`II.3`) | Ch 14 (`II.4`) | Ch 15 (`II.5`) | Ch 16 (`II.6`) |
|---|---|---|---|---|---|---|
| 1. Problem understandable? | PASS | PASS | PASS | PASS | PASS | PASS |
| 2. Need motivated? | PASS | PASS | PASS | PASS | PASS | PASS |
| 3. Prerequisites introduced? | PASS | PASS | PASS | PASS | PASS | GAP (`M8-B2A-013`) |
| 4. Math idea developed? | PASS | GAP (`M8-B2A-004`) | GAP (`M8-B2A-005`) | GAP (`M8-B2A-006`) | GAP (`M8-B2A-007`) | GAP (`M8-B2A-003`) |
| 5. Physical interpretation? | PASS | PASS | PASS | PASS | PASS | PASS |
| 6. Geometric interpretation? | GAP (`M8-B2A-008/009`) | GAP (`M8-B2A-008/009`) | GAP (`M8-B2A-008/010`) | GAP (`M8-B2A-008/010`) | GAP (`M8-B2A-008/010`) | GAP (`M8-B2A-008/009`) |
| 7. Nontrivial derivations? | GAP (`M8-B2A-017`) | GAP (`M8-B2A-004`) | GAP (`M8-B2A-005`) | GAP (`M8-B2A-006`) | GAP (`M8-B2A-007`) | GAP (`M8-B2A-003`) |
| 8. Assumptions/limits explicit? | PASS | PASS | PASS | PASS | PASS | PASS |
| 9. Worked numerical examples? | PASS | PASS | PASS | PASS | PASS | PASS |
| 10. Misunderstandings addressed? | PASS | PASS | PASS | PASS | PASS | PASS |
| 11. Alternative methods? | PASS | PASS | PASS | PASS | PASS | PASS |
| 12. Link to implementation? | PASS | GAP (`M8-B2A-004/015`) | GAP (`M8-B2A-005/015`) | GAP (`M8-B2A-006`) | GAP (`M8-B2A-007/015`) | PASS |
| 13. Independent reconstruction? | PASS | GAP (`M8-B2A-004`) | GAP (`M8-B2A-005`) | GAP (`M8-B2A-006`) | GAP (`M8-B2A-007`) | GAP (`M8-B2A-003`) |
| 14. Apply to new problem? | GAP (`M8-B2A-001`) | GAP (`M8-B2A-002`) | GAP (`M8-B2A-002`) | GAP (`M8-B2A-001/006`) | GAP (`M8-B2A-001`) | GAP (`M8-B2A-013`) |
| 15. Implement algorithm (`W04`)? | PASS | GAP (`M8-B2A-004`) | GAP (`M8-B2A-005`) | GAP (`M8-B2A-006`) | GAP (`M8-B2A-007`) | GAP (`M8-B2A-013`) |

---

## 3. W04 Algorithmic Reconstructibility Preview

Can a Bachelor student implement each core Band II Part 1 solver from textbook prose alone (without peeking into `argesim_benchmarks/solvers/` or `nsa_devs/`)?

- **Ch 11 (`rhs_guard`, `InitialValueProblem`)**: **Reconstructible** (contract rules and `Alg. 1.1` are concrete).
- **Ch 12 (`rk23`, `rk45`, PI control, dense output)**: **NOT fully reconstructible** (`M8-B2A-004`). Missing full `DP5(4)`/`BS3(2)` Butcher tableaus, `initial_step = span/100` heuristic, exponent harmonization (`1/p` vs `1/q`), and 4th-order dense output for `DP5(4)`.
- **Ch 13 (`esdirk32`, `Radau IIA`, `BDF`, `colored FD`, `GMRES/JFNK`)**: **NOT reconstructible** (`M8-B2A-005`). `esdirk32` omits `(A, c)` and embedded `c_3=c_4=1` structure and diverges from `embedded23.py` on stage guess continuation and RMS scaling vectors; `Radau IIA`, `BDF3-6`, graph coloring, banded LU, Cholesky, CG, and GMRES lack executable algorithms.
- **Ch 14 (`solve_dae` / IDAS, `RATTLE`)**: **Partially reconstructible for 2D circle RATTLE only; NOT reconstructible for general RATTLE or DAE BDF** (`M8-B2A-006`). General holonomic RATTLE is underived; IDAS BDF time-stepping is a 1-line summary.
- **Ch 15 (`brentq`/`EventBracket`, `simulate_hybrid`, Saltation)**: **NOT reconstructible** (`M8-B2A-007`). `Alg. 5.1` leaves `previous`, `d`, and `bisected` undefined; `simulate_hybrid` / `_locate_event` / `StateThreshold` quadratic root splitting lack an algorithm box; Saltation is absent beyond a 1-word mention.
- **Ch 16 (`HyperTime`, `DesScheduler`, Coupled Parallel DEVS)**: **Atomic `DesScheduler` is reconstructible; Coupled Parallel-DEVS coordinator is NOT** (`M8-B2A-003`, `M8-B2A-013`).

---

## 4. Finding Register (`M8-B2A-001`..`M8-B2A-017`)

| ID | Sev | Scope | Summary |
|---|---|---|---|
| `M8-B2A-001` | P1 | `00_frontmatter`, `ch11`, `ch14`, `ch15` | `DID-002`: `LB-05` crane (`C13`) promised in frontmatter, completely absent in `ch11`/`ch14`/`ch15` (model fn, state, solvers, events, sampling, ZOH, reference, convergence, energy/constraint checks). |
| `M8-B2A-002` | P1 | `00_frontmatter`, `ch12`..`ch14` | `DID-002`: `LB-01`/`LB-02`/`LB-04` promises in Table 1 unfulfilled (`C21` bouncing ball vs diode ambiguity; missing RLC-diode in `ch13`; 3-line `C07` mention in `ch14`). |
| `M8-B2A-003` | P1 | `ch16` (`pdf_page` 64-65) | Classic (`Select`) vs Parallel DEVS (`delta_con`, bags) mismatch in `Def. 6.1`/`6.2`/`Satz 6.1`; `S` vs `Q` conflation; wrong label `\defref{def:II_6_coupled_devs}` (`Def. 6.1.2`) in closure proof. |
| `M8-B2A-004` | P1 | `ch12` (`pdf_page` 24-28) | `W04`/`DID-003`: Missing `BS3(2)`/`DP5(4)` Butcher tables, initial step rule, `1/p` vs `1/q` exponent mismatch, PI-vs-I provenance, and 4th-order dense output. |
| `M8-B2A-005` | P1 | `ch13` (`pdf_page` 33-39) | `W04`/`DID-003`: Missing ESDIRK `A, c` & embedded endpoint logic, `Alg. 3.1` vs `embedded23.py` drift, and missing algorithms for Radau IIA, BDF, colored FD, Cholesky, banded LU, CG, GMRES/JFNK. |
| `M8-B2A-006` | P1 | `ch14` (`pdf_page` 43-48) | `F_{\dot{z}}=0` unstated in `eq:II_4_dae_newton_mat`, `solve_dae` pre-check vs IDACalcIC obscured, general RATTLE underived, DAE BDF 1-line stub, `lambda` mass convention drift vs `ch11`/`appE`. |
| `M8-B2A-007` | P1 | `ch15` (`pdf_page` 53-59) | `Alg. 5.1` undefined `previous`/`d`/`bisected`, missing `simulate_hybrid`/`_locate_event` algorithm, promised Saltation absent, unexplained `0.00073575` threshold. |
| `M8-B2A-008` | P1 | `ch11`..`ch16` (`pdf_page` 16-66) | `DID-001`: Only 1 figure per chapter (`fig:II_01`..`fig:II_06`), missing principle/execution diagrams for core solver mechanisms. |
| `M8-B2A-009` | P1 | `ch11`, `ch12`, `ch16` (`pdf_page` 16, 27, 66) | Severe figure label/legend collisions in rendered PDFs (`fig:II_06A` illegible text overlap, `fig:II_01A/B`, `fig:II_02A/B`). |
| `M8-B2A-010` | P2 | `ch13`, `ch14`, `ch15` (`pdf_page` 37, 46, 56) | Legend/annotation overlaps with plotted curves in `fig:II_03A`, `fig:II_04A`, and `fig:II_05A/B`. |
| `M8-B2A-011` | P1 | `ch11`, `ch12`, `appE` (`pdf_page` 14, 23, 159) | `ngerman` babel `"` shorthands inside `\texttt{...}` render `"eqss"`, `"step..."`, `"scheduler..."` as `[e-diaeresis]qss"`, `[sharp-s]tep..."`, `[sharp-s]cheduler..."`. |
| `M8-B2A-012` | P2 | `00_frontmatter` (`pdf_page` 9-11) | Raw `\texttt{...}` printed literally in prose (`line 92`); `\volref[Anhang~A]{I}{app:A}` renders `Abschn. A (S. 131)` and `\kapref` renders `Abschn.`. |
| `M8-B2A-013` | P2 | `ch16` (`pdf_page` 66-71) | `Ex. 6.3` tests `ProcessedEvent` / `input_delay_microsteps` / checksum never introduced in `ch16` prose; coupled coordinator algorithm missing. |
| `M8-B2A-014` | P2 | `ch11`..`ch16` | Mechanical `(Niveau A..H)` checkboxing and rigid template across all 6 chapters (`DID-003` / Section 8.2). |
| `M8-B2A-015` | P2 | `ch12`, `ch13`, `ch15` | Missing script paths and tolerance/step provenance for `Table 2.1`, `Table 3.1`, `radau_iia.py`, and `ball.py`. |
| `M8-B2A-016` | P3 | `ch12`, `ch14`, `ch15`, `ch16` | W08 layout polish: low-contrast math in dark box header (`pdf_page` 57), wrapped `eq. (5.2)` (`pdf_page` 54), orphan headings (`pdf_page` 50, 70) and 1-line page (`pdf_page` 32). |
| `M8-B2A-017` | P2 | `ch11` (`pdf_page` 17) | Unjustified RK4 Taylor remainder step `(2h)^5/120` (valid for alternating series `2h<=6`, `lambda=-2`) and `32*eps_mach` heuristic in `Bsp. 1.1` Part 2. |
