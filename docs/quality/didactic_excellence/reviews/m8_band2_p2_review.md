# M8 Independent Audit Review: Band II Part 2 (Chapters II.7--II.12 and Appendix E.7--E.12)

- **Reviewed Commit**: `a84b939e0b9598293468337d9d98c9029248ac9a`
- **Audit Role**: M8 Read-Only Audit Shard (`Reviewer A + B + C + D + H + K`, with `G/I` observations on visual and Leitbeispiel artifacts)
- **Scope**:
  - `book/canonical/band2/ch17_qss_hoeherer_ordnung.tex` (PDF pp. 73--86, book pp. 61--74)
  - `book/canonical/band2/ch18_liqss_stiff_qss.tex` (PDF pp. 87--96, book pp. 75--84)
  - `book/canonical/band2/ch19_ereigniskalender_scheduler.tex` (PDF pp. 97--106, book pp. 85--94)
  - `book/canonical/band2/ch20_pdes_synchronisation.tex` (PDF pp. 107--116, book pp. 95--104)
  - `book/canonical/band2/ch21_pde_lbm_solver.tex` (PDF pp. 117--130, book pp. 105--118)
  - `book/canonical/band2/ch22_speicher_parallel_performance.tex` (PDF pp. 131--142, book pp. 119--130)
  - `book/canonical/appendices/appE_band2_loesungen.tex` (PDF pp. 159--168 for E.7--E.12; pp. 169--172 are Bibliography)
- **Linked Artifacts**:
  - `docs/quality/didactic_excellence/coverage/m8_band2_p2_coverage.json` (56 section records)
  - `docs/quality/didactic_excellence/findings/m8_band2_p2_findings.json` (20 confirmed findings: 10 `P1`, 10 `P2`)

---

## 1. Executive Summary

Band II Part 2 covers the event-driven, quantized-state, discrete-event scheduling, parallel discrete-event simulation (PDES), Lattice-Boltzmann (D2Q9), and high-performance memory/scaling foundations of the textbook. The prose is generally fluent, well-structured, and anchored to real repository implementations (`qss.py`, `advanced_qss.py`, `mixed_qss.py`, `nsa_devs/calendars.py`, `nsa_devs/pdes.py`, `cavity_d2q9.cpp`, `parallel.py`) and benchmark measurements (`m3_perf_scaling_study.json`), with exact numerical solutions in Appendix E (`E.7`--`E.12`) across almost all exercises.

However, full line-by-line source reading, rendered PDF PNG inspection, and cross-checks against `SPEC` Sections 7.3, 8.5, 9.2, the 15 Didactic Sufficiency Criteria, and `DID-001`--`DID-003` reveal **20 confirmed findings** (10 `P1`, 10 `P2`):

1. **SPEC Section 8.5 Gap (`M8-B2B-001`, P1)**: `ch17` does **not** include the required *"complete hand-worked coupled two-state example with event calendar at every step"*. `Rechenbeispiel 1` works only 1D scalar steps; `Rechenbeispiel 2` only computes matrix norms and quotes final counts (`19` active, `10` stale) without showing a single step or calendar snapshot.
2. **DID-002 Leitbeispiel Gaps (`M8-B2B-002`, `M8-B2B-009`, `M8-B2B-013`, P1/P2)**: `ch17` omits both `LB-05` (Crane / `C13` QSS suitability analysis required by SPEC 7.3) and `LB-01` (Feder-Masse-Daempfer, announced in `band2/00_frontmatter.tex:63`). `ch18` omits `LB-02` (`C21` electrical circuit) and `LB-03` (`C01` stiff chemical kinetics) announced in `band2/00_frontmatter.tex:64-65`. `ch19` omits substantive `LB-09` benchmark traces (`C02/C20/C22`).
3. **DID-003 Mathematical Compression (`M8-B2B-004`, `M8-B2B-007`, `M8-B2B-012`, `M8-B2B-015`, `M8-B2B-017`, P1/P2)**:
   - `ch17`: QSS2--QSS4 RHS Taylor composition, `_certified_roots` Sturm-chain theorem, and `_CENTRED_TAYLOR_STENCILS` bootstrap are compressed or opaque (`M8-B2B-004`).
   - `ch18`: `def:II_8_liqss` (`d_hat_fut` and backward recursion `eq:II_8_liqss_poly`), `mLIQSS` $2p \times 2p$ matrix + $H$-bisection, and `eLIQSS`/`CheQSS` horizon equations are stated without derivation, and no worked numerical example exists for `LIQSS2`, `mLIQSS`, or `LIQSS-BDF` (`M8-B2B-007`).
   - `ch19`: `CalendarQueue` width/resize rules and `LadderQueue` `Top`/`Rungs`/`Bottom` transitions lack algorithmic pseudocode for `W04` reconstruction (`M8-B2B-012`).
   - `ch20`: Local rollback bound `eq:II_10_local_rollback` leaves `z(t)` and `eta_y(s)` undefined, and `eq:II_10_lagrange_bands` omits the Lagrange derivation (`M8-B2B-015`).
   - `ch21`: Chapman-Enskog proof omits the $\mathcal{O}(\varepsilon^1)$ Euler equations eliminating $\partial_{t_1} f_i^{\mathrm{eq}}$ (`M8-B2B-017`).
4. **DID-001 Visual Engineering & Caption-to-Figure Contradictions (`M8-B2B-003`, `M8-B2B-010`, `M8-B2B-011`, `M8-B2B-014`, `M8-B2B-016`, `M8-B2B-019`, P1/P2)**:
   - `fig:II_07` (`ch17`, PDF p. 80): caption/prose claim event count drops from `13` to `1`, whereas Panel A legend explicitly reads `QSS4 (5 E., max 0,016)` and `QSS3 (6 E.) > QSS2 (5 E.)`; Panel B omits the `CQSS1` trajectory (`M8-B2B-003`).
   - `fig:II_08` (`ch18`, PDF p. 92): caption claims `LIQSS1`/`mLIQSS1`/`LIQSS-BDF` follow decay *"mit wenigen Schritten"* and *"reduzieren die Ereigniszahl drastisch"*, whereas Panel A legend shows `QSS1 (103 Ereignisse)`, `LIQSS1 (102)`, `mLIQSS1 (102)`, `LIQSS-BDF (1777 Schr.)` (`M8-B2B-010`).
   - `fig:II_09` (`ch19`, PDF p. 100): Panel A truncates `BucketCalendar`/`CalendarQueue` to `Bucket`/`Queue`; zero structural diagrams exist for the 7 scheduler architectures (`M8-B2B-011`).
   - `ch20` (`M8-B2B-014`): zero space-time diagrams for Conservative CMB, Time Warp Rollback/GVT, or C19R partition maps.
   - `fig:II_11` (`ch21`, PDF p. 124): caption promises BGK collision/streaming cycle and Bounce-Back/Ladd vs Zou-He wall diagrams, both completely absent from the figure (`M8-B2B-016`).
   - `fig:II_12` (`ch22`, PDF p. 135): legend overlaps the ideal line in Panel A; gridlines cut through bar-top labels in Panel B; no AoS/SoA cache-line or Roofline diagram (`M8-B2B-019`).
5. **Software Contract, PDF Layout, and Cross-Reference Bugs (`M8-B2B-005`, `M8-B2B-006`, `M8-B2B-008`, `M8-B2B-018`, `M8-B2B-020`)**:
   - `ch18` running header overlaps `Band II -- Solvertechnik` on PDF pp. 88--95 (`M8-B2B-008`, P1).
   - `ch22` `Algorithmus 1` (`compute_scaling_metrics -> dict`) contradicts `ch22` Listing 12.1 and `argesim_benchmarks/parallel.py` (`ScalingMetrics` dataclass + `topology` kwarg) (`M8-B2B-018`, P1).
   - `ch17` Listing 7.1 prose claims coupled decay+oscillator, code runs 1D scalar decay (`M8-B2B-005`, P2); `Laborbox` table overflows right border on PDF p. 82 and `(7.8)` in `Rechenbeispiel 2` title is low-contrast (`M8-B2B-006`, P2).
   - `appE` `sol:II_8_2` b) hedges `CQSS1` with an invalid lower-edge rule `q_0 = 45` (`M8-B2B-020`, P2).
   - Cross-chapter macro bugs: `\kapref{ch:II_X}` renders `"Abschn. X"` instead of `"Kap. X"`, and `tcolorbox` labels (`\satzref`, `\defref`, `\ref{alg:...}`) bind to section numbers (`Satz 7.3`, `Def. 10.1`, `Algorithmus 11.5`) instead of box numbers (`Satz 2`, `Definition 1`, `Algorithmus 1`).

---

## 2. Chapter-by-Chapter Assessment (15 Didactic Criteria)

### Chapter II.7 (`ch17_qss_hoeherer_ordnung.tex`, PDF pp. 73--86)
- **Strengths**: Clear motivation of state quantization over synchronous time stepping; clean DEVS mapping with explicit two-phase confluent example (`\dot{x}_1=\dot{x}_2=1`, `\dot{x}_3=q_1-q_2`); rigorous proof of the $4/a$-period (`satz:II_7_hysterese_4a`) and global error bounds (`satz:II_7_global_error`); sharp numerical root-finding edge cases (Vieta cancellation, subnormal scaling, double-root cubic $1000s^3 - 1100s^2 + 320s - 28$).
- **Deficiencies**: Missing coupled 2-state QSS hand calculation with event calendar (`M8-B2B-001`, P1); missing `LB-05` QSS suitability and `LB-01` (`M8-B2B-002`, P1); `fig:II_07` caption vs legend contradiction (`M8-B2B-003`, P1); compressed QSS2-4 Taylor/Sturm/stencil algorithms (`M8-B2B-004`, P1); Listing 7.1 prose/code mismatch (`M8-B2B-005`, P2); PDF table overflow & dark-bar link contrast (`M8-B2B-006`, P2).

### Chapter II.8 (`ch18_liqss_stiff_qss.tex`, PDF pp. 87--96)
- **Strengths**: Good motivation of stiff explicit chattering via $4/a$, clear warning on `CQSS1` limitations (`M2-SOL-003`), concrete $45^\circ$ rotated stiff matrix showing failure of diagonal `LIQSS`, honest documentation of the `M2-SOL-002` `mLIQSS` $O(N^3) \to O(N)$ fix, clear `LIQSS-BDF` rollback invariance rule.
- **Deficiencies**: Compressed derivations in `LIQSSp`, `mLIQSS`, `eLIQSS`/`CheQSS` and missing worked examples for `LIQSS2`/`mLIQSS`/`LIQSS-BDF` (`M8-B2B-007`, P1); colliding running header on PDF pp. 88--95 (`M8-B2B-008`, P1); missing announced `LB-02` and `LB-03` (`M8-B2B-009`, P1); `fig:II_08` caption vs legend count mismatch and missing conceptual diagrams (`M8-B2B-010`, P2).

### Chapter II.9 (`ch19_ereigniskalender_scheduler.tex`, PDF pp. 97--106)
- **Strengths**: Clean `(HyperTime, priority, sequence)` determinism contract, bag cost equation `eq:II_9_bag_cost`, accurate Python vs C++20 trade-off analysis (`LadderQueue` vs `DaryHeap4`), honest Amdahl profiling reality check (`0.04%` calendar time in dense CP2 QSS), sound hand-worked `IndexedHeap` and `CalendarQueue` examples.
- **Deficiencies**: Zero structural/data-flow diagrams for the 7 calendar architectures and truncated y-axis labels in `fig:II_09` (`M8-B2B-011`, P1); prose-only summaries for `CalendarQueue` resize and `LadderQueue` rung management (`M8-B2B-012`, P2); `floor(0/2)` index typo and missing `LB-09` benchmark trace discussion (`M8-B2B-013`, P2).

### Chapter II.10 (`ch20_pdes_synchronisation.tex`, PDF pp. 107--116)
- **Strengths**: Rigorous Local Causality Constraint (`def:II_10_lcc`), explicit counterexample proving why QSS boundary-hit time $s_*$ is NOT a valid conservative lookahead, certified Taylor integral-remainder lookahead envelopes (`eq:II_10_qss_envelope`), complete 3-case anti-message annihilation semantics, honest reporting of negative MPI speedups in C19R/CP1C and edge-count vs activity-weighted partitioning.
- **Deficiencies**: Missing all 4 SPEC 9.2 space-time/partition diagrams (`M8-B2B-014`, P1); compressed `eq:II_10_local_rollback` (undefined `z(t)`, `eta_y(s)`) and `eq:II_10_lagrange_bands` derivation plus missing C19R physical context (`M8-B2B-015`, P2).

### Chapter II.11 (`ch21_pde_lbm_solver.tex`, PDF pp. 117--130)
- **Strengths**: Effective contrast of macroscopic Poisson coupling vs mesoscopic D2Q9, complete 4th-order isotropy proof, clear unit-conversion and Mach-number checks, insightful auxiliary-ODE vs discrete-characteristic comparison, strong coverage of `equilibrium` mass-loss failure (`-9.23%` at $65^2$) vs Half-Way Bounce-Back + Ladd and Zou-He (including negative-population early warning in `bsp:II_11_zouhe`).
- **Deficiencies**: `fig:II_11` caption promises collision/streaming and wall-BC diagrams absent from the figure (`M8-B2B-016`, P1); compressed $\mathcal{O}(\varepsilon^1)$ Euler elimination in Chapman-Enskog and `Algorithmus 11.5` cross-reference bug (`M8-B2B-017`, P2).

### Chapter II.12 (`ch22_speicher_parallel_performance.tex`, PDF pp. 131--142)
- **Strengths**: Sharp Roofline and MLUPS arithmetic intensity analysis (`144 B` vs `216 B` write-allocate, L3-residency explanation for `468`/`1195` MLUPS), rigorous derivation of Karp-Flatt $f_e(p)$ for strong and weak scaling, transparent reporting of Python GIL thrashing, SMT stagnation, Xeon/EPYC barrier contention, row-vs-column MPI striping, and QSS prefix-extrapolation caveats.
- **Deficiencies**: `Algorithmus 1` signature/return-type contradiction vs Listing 12.1 and `parallel.py` (`M8-B2B-018`, P1); `fig:II_12` legend/grid overlaps and missing AoS/SoA stride, false-sharing, and Roofline diagrams (`M8-B2B-019`, P2).

### Appendix E (`appE_band2_loesungen.tex`, PDF pp. 159--168)
- **Strengths**: All 24 exercises across `II.7`--`II.12` have complete, mathematically accurate step-by-step solutions (`sol:II_7_1`..`sol:II_12_4` independently verified, including matrix exponentials, Vieta cancellation, `mLIQSS1` eigenmode projections, CMB rounds, GVT, D2Q9 isotropy, Zou-He, and Karp-Flatt).
- **Deficiencies**: `sol:II_8_2` b) hedges `CQSS1` with an invalid lower-edge option `q_0 = 45`; `sol:II_11_4` inherits `Algorithmus 11.5` (`M8-B2B-020`, P2).

---

## 3. Finding Register (`M8-B2B-001`..`M8-B2B-020`)

| ID | Severity | Location | Summary |
|---|---|---|---|
| `M8-B2B-001` | P1 | `ch17:255-289` (p. 80) | Missing complete hand-worked coupled 2-state QSS example with event calendar at every step (SPEC 8.5) |
| `M8-B2B-002` | P1 | `ch17` (p. 73) | Missing `LB-05` (C13) QSS suitability analysis and announced `LB-01` (`DID-002`) |
| `M8-B2B-003` | P1 | `ch17:246-249` (p. 80) | `fig:II_07` caption/prose (`13 -> 1`) contradict legend (`5 E.`); Panel B lacks `CQSS1` trace (`DID-001`) |
| `M8-B2B-004` | P1 | `ch17:179-240` (p. 77) | Compressed QSS2-4 Taylor composition, Sturm-chain, and stencil/bootstrap algorithms (`DID-003`) |
| `M8-B2B-005` | P2 | `ch17:306-328` (p. 81) | Prose announces coupled oscillator for Listing 7.1, code integrates 1D scalar decay |
| `M8-B2B-006` | P2 | `ch17:276-365` (p. 82) | `Laborbox` table overflows right border; `(7.8)` in `Rechenbeispiel 2` dark header is low-contrast |
| `M8-B2B-007` | P1 | `ch18:64-173` (p. 89) | Unmotivated `LIQSSp`/`mLIQSS`/`CheQSS` formulas; no worked `LIQSS2`/`mLIQSS`/`LIQSS-BDF` example (`DID-003`) |
| `M8-B2B-008` | P1 | `ch18:7-8` (p. 88) | Chapter title lacks short running header, colliding with `Band II -- Solvertechnik` on pp. 88--95 |
| `M8-B2B-009` | P1 | `ch18` (p. 87) | Announced `LB-02` (`C21`) and `LB-03` (`C01`) absent in `ch18` (`DID-002`) |
| `M8-B2B-010` | P2 | `ch18:144-147` (p. 92) | `fig:II_08` caption claims drastic reduction, legend shows `103` vs `102` events / `1777` steps; missing diagrams |
| `M8-B2B-011` | P1 | `ch19:44-115` (p. 100) | Zero structural/algorithm diagrams for 7 schedulers; `fig:II_09` truncates `Bucket`/`Queue` (`DID-001`) |
| `M8-B2B-012` | P2 | `ch19:82-106` (p. 99) | `CalendarQueue` resize and `LadderQueue` rung logic lack explicit pseudocode for `W04` |
| `M8-B2B-013` | P2 | `ch19:130, 235` (p. 101) | `floor(0/2)` index slip in `bsp:II_9_hand` and missing `LB-09` benchmark trace narrative |
| `M8-B2B-014` | P1 | `ch20:34-147` (p. 111) | Missing CMB, Time Warp, Rollback, and Partition Map diagrams required by SPEC 9.2 (`DID-001`) |
| `M8-B2B-015` | P2 | `ch20:67-128` (p. 110) | Undefined `z(t)`/`eta_y(s)` in `eq:II_10_local_rollback`; compressed Lagrange & C19R derivations (`DID-003`) |
| `M8-B2B-016` | P1 | `ch21:292-293` (p. 124) | `fig:II_11` caption promises collision/streaming and Bounce-Back/Zou-He diagrams absent in figure (`DID-001`) |
| `M8-B2B-017` | P2 | `ch21:213-520` (p. 121) | Chapman-Enskog skips $\mathcal{O}(\varepsilon^1)$ Euler elimination; `\ref{alg:...}` renders `Algorithmus 11.5` |
| `M8-B2B-018` | P1 | `ch22:165-292` (p. 135) | `Algorithmus 1` signature/return type contradicts Listing 12.1 and `argesim_benchmarks/parallel.py` |
| `M8-B2B-019` | P2 | `ch22:39-158` (p. 135) | `fig:II_12` legend/grid overlaps; missing AoS/SoA stride, false-sharing, and Roofline diagrams (`DID-001`) |
| `M8-B2B-020` | P2 | `appE:126-359` (p. 161) | `sol:II_8_2` hedges `CQSS1` with invalid lower edge `45`; systemic `\kapref` & box-label macro bugs |
