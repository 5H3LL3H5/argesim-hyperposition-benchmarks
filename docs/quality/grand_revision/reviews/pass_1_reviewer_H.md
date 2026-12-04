# Pass 1 Review -- Reviewer H (Bachelor Student & Empirical Challenger)

- **Repository:** `/home/lstenzel/argesim-hyperposition-benchmarks`
- **Branch:** `rev/m7-reviews-and-release`
- **Findings CSV:** `docs/quality/grand_revision/findings/m7_pass1_H.csv`
- **Severity Counts (m7_pass1_H.csv):** `P0=0`, `P1=6`, `P2=10`, `P3=1` (Total: `17` confirmed findings; also empirically re-confirmed open prior finding `M6-BOOK-003`)

---

## 1. Executive Summary

From the perspective of a B.Sc. engineering student following the three-volume textbook (*Band I* `ch01..ch10`, *Band II* `ch11..ch22`, *Band III* `ch23..ch34`) alongside Appendices `A..F` and the 20 executable laboratories under `labs/`, the mathematical exposition, progressive difficulty structure, worked hand calculations, and reference solver implementations are unusually cohesive and reproducible across almost the entire codebase:

- **All 135 exercises** (`\label{ex:...}` across `ch01..ch34`) map **1:1** to **135 solutions** (`\label{sol:...}`) in `appE_band1*.tex`, `appE_band2*.tex`, and `appE_band3*.tex` (`0` missing, `0` unreferenced).
- **All 20 standardized `labs/*/evaluate.py`** entrypoints pass sequentially (`20/20`, `rc=0`), **all 4 C++20 kernels** pass `-std=c++20 -O2 -Wall -Wextra -Werror -pedantic` (`make -C argesim_benchmarks/kernels test`), **all 10 field archives** (`252,817,273` bytes) pass `labs/_shared/field_loader.py --verify`, **all 75 smoke tasks** pass `python3 -m argesim_benchmarks.cli run-suite --profile smoke`, **all 38 traceability records** pass `scripts/verify_traceability.py`, and **33/33 Python `lstlisting` blocks** extracted from `ch01..ch34` execute cleanly (30 on stdlib/system Python 3.14.7; 3 in `ch29..ch31` on `ops-venv312` with PyTorch).
- **Legacy migration** from `docs/lehrbuch/gesamtausgabe/lehrbuch_numerische_simulation.md` (`12,218` lines, `79` exercises/examples/lab sections) is thoroughly tracked in `docs/quality/grand_revision/migration_matrix.csv` (`574` entries: `565 migrated`, `9 merged`, `0 dropped`).

However, empirical challenging uncovered **6 P1 bugs** (including wrong C01 ODEs in `ch24`/`appB`, a pervasive sign error in the C21 Shockley diode fold equation and its worked solution `sol:III_2_4`, stale `M0-P3-004` pass counts in `ch24`, wrong C01 atom-balance weights `r + 2m + f` in `generate_band1_figures.py` & `ch02`, Pull-vs-Push mismatch in `ch21`, and `5/5` direct execution failures in legacy/standalone `labs/**/pruefen.py`, `kapitelvergleich.py`, and `auditproben.py`) plus **10 P2** and **1 P3** readability/reproducibility/cross-reference issues.

---

## 2. Didactic & Bachelor-Readability Audit (Band I, Band II, Band III, Appendices)

### 2.1 Overall Progression & Prerequisites
- **Band I (`ch01..ch10`):** Smooth onboarding from modeling/dimensional analysis (`ch01..ch02`) through floating-point conditioning (`ch03`), state-space/Picard-Lindeloef (`ch04`), explicit Euler/RK (`ch05..ch06`), stability/stiffness/implicit methods (`ch07`), DAEs/RATTLE (`ch08`), hybrid events/Zeno (`ch09`), and MOL/PDEs (`ch10`). Forward references to Band II/III solvers (`ch01:222`, etc.) are minor signposting opportunities (`M7-H-017`, P3). Empirically confirmed prior finding `M6-BOOK-003` (`ch02` has prose summary without an explicit `merksatz` environment).
- **Band II (`ch11..ch22`):** Clean transition from contracts/architecture (`ch11`) to adaptive FSAL/Hermite (`ch12`), implicit Newton/Jacobians (`ch13`), RATTLE/DAE (`ch14`), ULP-aware Brent localization (`ch15`), `HyperTime`/DEVS (`ch16`), QSS1--QSS4 (`ch17`), stiff/LIQSS/mLIQSS (`ch18`), 7 event calendars (`ch19`), PDES/Time Warp (`ch20`), D2Q9 LBM (`ch21`), and AoS/SoA/Karp-Flatt performance (`ch22`). Confirmed prior `M6-BOOK-003` (`ch22` lacks an explicit `fehlerquelle` box).
- **Band III (`ch23..ch34`):** Strong methodological rigor on Dolan-More profiles (`ch23`), ARGESIM benchmarks (`ch24..ch27`), parallel scaling (`ch28`), SciML identification (`ch29`), 10 Neural Operators (`ch30`), OOD/Conformal UQ/Hybrid fallback (`ch31`), POD-Galerkin/PBH/Kalman (`ch32`), Offset-free MPC (`ch33`), and synthesis (`ch34`).

### 2.2 Confirmed Mathematical, Algorithmic, and Readability Defects
1. **C01 Lithium Cluster ODEs Wrong in `ch24` & `appB` (`M7-H-001`, P1):**
   - `ch24:29-35` (`eq:III_2_c01`) writes `\dot{r} = p - k_1 r - k_2 r m`, `\dot{m} = k_2 r m - k_3 m`, `\dot{f} = k_3 m - k_4 f`, and `appB:129-135` writes `\dot{r} = P - k_r r - k_f r m`, `\dot{m} = k_f r m - \gamma_r r - \gamma_m m`, `\dot{f} = L_{loss}(f_{eq} - f)`.
   - Both directly contradict `argesim_benchmarks/models/c01_lithium_cluster.py:63-75` and `ch02` (`eq:I_2_c01`):
     `r' = -decay_r*r + k_r*m*f`, `m' = decay_r*r - decay_m*m + k_f*f^2 - k_r*m*f`, `f' = decay_r*r + 2*decay_m*m - k_r*m*f - 2*k_f*f^2 - loss_f*f + P`. `appB:129` also swaps species names (`r` called free atoms, `f` called bound clusters; `f` is free 1-atom monomer, `r` is 3-atom R-centers).
2. **C21 Shockley Diode Fold Sign & Root-Count Errors (`M7-H-002`, P1):**
   - `ch24:118-124,192-202,331`, `appB:246`, and `appE_band3_p1_loesungen.tex:156-163` (`sol:III_2_4`) write `F(b, z) = b - z - R_2 I_S (\exp(z/U_T) - 1) = 0`. For this formula, `\partial F/\partial z = -1 - (R_2 I_S/U_T)e^{z/U_T} < 0` NEVER vanishes (contradicting their own next line `e^{z_*/U_T} = +U_T/(R_2 I_S)`). In `c21_state_events.py`, the actual algebraic residual is `z - b - R_2 I_S(\exp(z/U_T) - 1) = 0`, i.e., `b = z - R_2 I_S(\exp(z/U_T) - 1)`.
   - Consequently, `ch24:124` gets the inequality backwards: two roots (`0.200446 V` and `0.352082 V` at `b = 0.20 V`) exist for **`b < b_turn`** (`b_turn = 0.280158 V` at `z_* = 0.306158 V` for `R_2=20, U_T=0.026`), NOT `b > b_turn`.
   - `ch24:192-202` silently blends two parameter sets (`R_2=50, U_T=0.02585 -> z_*=0.2804 V` vs `R_2=20, U_T=0.026 -> z_*=0.306158 V, b_turn=0.2802 V`).
   - `sol:III_2_4` (`appE_band3_p1_loesungen.tex:163`) adds `+0.024999` instead of subtracting `-0.024999`, giving `0.278165 V` instead of `0.228167 V`.
3. **Stale `M0-P3-004` Pass Counts in `ch24` (`M7-H-003`, P1):**
   - `ch24:267,278,280,281,282` (`tab:III_2_matrix`) still print `C03: 5/57`, `C07: 28/57`, `C11: 52/57`, `C12: 53/57`. Verified counts in `labs/qss_pruefung/results/messung/kontakt_v919/extension.csv` (and corrected `appB` & `ch34`) are **`4/57`, `26/57`, `49/57`, `51/57`**.
4. **C01 Atom Conservation Figure & Caption (`M7-H-004`, P1):**
   - `book/figures/band1/generate_band1_figures.py:405-419` plots `r_c + 2.0 * m_c + f` as `"Bilanzsumme r + 2m + f"` and labels `r(t)` as `"monomere Zentren"`; `ch02:219` repeats `r + 2m + f`, contradicting `eq:I_2_c01_atom_bilanz` (`3r + 2m + f`).
5. **LBM Algorithm Pull-vs-Push Contradiction (`M7-H-005`, P1):**
   - `ch21:291` header declares `Pull-Streaming`, while `ch21:312-320` comments `Push-Streaming ins Innere` and executes scatter `f_next[idx(nx, ny, k)] = fpost`.
6. **Exercise/Solution Contradiction in `ch18` vs `appE_band2` (`M7-H-009`, P2):**
   - `ex:II_8_4` (`ch18:310-312`) switches ODE sign between stem (`dx/dt = -a*q + u0`, `a > 0`) and part (a) (`dx/dt = a*q + u0`, `a < 0`, `a_11 = -alpha < 0`) and writes `p'' - a_11*p' = -a_11*x' + ...`, whereas `sol:II_8_4` (`appE_band2:145-149`) derives `p'' + a_11*p' = a_11*x' - 2*q_2`.
7. **Editorial Draft Note in `appE_band2` (`M7-H-010`, P2):**
   - `appE_band2_loesungen.tex:176` retains `(Wait: die aktuelle Epoche der Queue sei ...)`.
8. **Terminology & Clarity Defects (`M7-H-011`, `M7-H-012`, `M7-H-015`, P2):**
   - `ch01:21`, `ch27:14,49,90,110,225,269`, `ch28:245` repeatedly say `"Kavitation"` (= cavitation) instead of `"Kavitaet"` (= cavity) for Lid-Driven Cavity CP2 (`M7-H-011`).
   - `ch27:88` prints `"saemtliche 315 + 128 (insgesamt 442/442 geprueften)"` without stating the single shared timestamp (`315 + 128 - 1 = 442` per legacy `buch.tex:8445`) (`M7-H-012`).
   - `ch33:283` prints `2,146 rad` instead of `2,163 rad` (`m4_mpc_crane_study.json`: `2.16292 rad`); `ch08:237` uses `\scinum{0}{0}`; `ch10:322` writes `"Eine Verlaessliche Simulation"`; `ch26:99` calls pore volume `4 m^3 -> 1 m^3` a `"Querschnitt"` (`M7-H-015`).
9. **Cross-Reference & Repo Link Defects (`M7-H-007`, `M7-H-008`, `M7-H-013`, P2):**
   - 7 stale `Anhang B` refs (`ch11:77,189`, `ch12:127,340`, `ch14:56`, `ch15:37,40`, `appE_band2_p1:127`) pointing to material now in Anhang C (`M7-H-007`).
   - 6 `\kapref` bugs: 3 doubled `Kapitel~\kapref{...}` (`ch23:150`, `ch24:311`, `ch26:280`) and 3 `\kapref{sec:...}` (`ch17:433`, `ch19:302`, `ch22:330`) (`M7-H-013`).
   - 4 non-existent repo filenames (`tests/test_verif_dae_rattle.py`, `tests/test_verif_roots_hybrid.py`, `tests/test_nsa_devs.py`, root `rechenlabor/qss_pruefung/messung/kontakt_v919/extension.csv`) (`M7-H-008`).

---

## 3. Hand Calculation & Worked Solution Audit (Appendix E & Chapters)

All other checked numerical examples in Band I, Band II, and Band III reproduce accurately in Python (`ch01` cooling `24.261226389 K` & heater `4.700123897 K`; `ch25` `ex:III_3_1` `0.03125 s^-1 / 35.1556 s`, `ex:III_3_3` `660+50+72+528=1310`, `ex:III_3_4` `679 / 42`; `ch29` `bsp:III_7_arx_mlp` & `ex:III_7_1` `a1=0.930636, b0=0.533526`; `ch30` `bsp:III_8_dft_modal` `E=[0.535123, 0.222055, 0.429927]` & `ex:III_8_3` Strang `S12=0.2215453`; `ch31` `bsp:III_9_uq_hybrid` `q=0.111111, bound=0.055556`; `ch32` `ex:III_10_1` & `ex:III_10_3` `p_pred=0.173160, K_inf=0.519750`; `ch33` `bsp:III_11_qp_hand` `detH=0.578164, U_unc=[2.824134, -1.540436]` & `ex:III_11_2`), EXCEPT `ch24` Shockley diode / `sol:III_2_4` (`M7-H-002`) and `ch18` `ex:II_8_4` (`M7-H-009`).

JSON traceability cross-checks against `m4_sciml_operator_study.json` and `m4_mpc_crane_study.json` confirm all tables in `ch29..ch33` and `appD` match recorded study values (with the sole `ch33:283` typo `2,146` vs `2,163` in `M7-H-015`).

---

## 4. Labs 1:1 Sync & Empirical Execution Matrix

All empirical probes were executed sequentially with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1`:

| Probe / Command | Result | Notes |
|---|---|---|
| `python3 -m argesim_benchmarks list` / `describe C01` / `run C01 C` | PASS (`rc=0`) | 24 benchmarks registered (`15 validated, 8 implemented, 1 specified`) |
| `which argesim argesim-cifasis-oracle` | Not in PATH | `pyproject.toml` console scripts require `pip install -e .` (`M7-H-017`) |
| `python3 -m argesim_benchmarks.cli run-suite --profile smoke` | PASS (`75/75`) | `failed: 0, passed: 75` |
| `python3 scripts/build_studienbuch.py --check` | PASS (`rc=0`) | Verified canonical tree |
| `python3 scripts/verify_traceability.py` | PASS (`rc=0`) | `38 record(s) across 6 file(s)` |
| `python3 scripts/run_quality_gates.py --gate fast` | FAIL (`exit 1`) | `compileall`, `ruff`, `check_ascii`, `build_studienbuch --check`, `77` core unit tests, `17` smoke benchmarks PASS; `merge_revision_state_check` FAIL due to unmerged Pass 1 CSV fragments (`M7-H-016`) |
| `python3 labs/_shared/field_loader.py --verify` | PASS (`rc=0`) | `10 archive(s), 252817273 bytes verified` |
| All 20 `labs/*/evaluate.py` | PASS (`20/20`) | Executed sequentially |
| `labs/core_bachelor/experiments/pruefen.py` | FAIL (`rc=1`) | `FileNotFoundError: .../experiments/rechenlabor` (`M7-H-006`) |
| `labs/core_bachelor/experiments/kapitelvergleich.py` | FAIL (`rc=1`) | `FileNotFoundError: .../experiments/c21-idas.json` (`M7-H-006`) |
| `labs/core_bachelor/experiments/auditproben.py` | FAIL (`rc=1`) | `ModuleNotFoundError: No module named 'ereignis'` (`M7-H-006`) |
| `labs/kavitaet_kleingitter/experiments/pruefen.py` | FAIL (`rc=1`) | `ModuleNotFoundError` (no `PYTHONPATH=.`); `FileNotFoundError: .../daten/methodenmatrix.csv` (with `PYTHONPATH=.`) (`M7-H-006`) |
| `labs/kavitaet_vollgitter/experiments/src/pruefen.py` | FAIL (`rc=1`) | `ModuleNotFoundError` (no `PYTHONPATH=.`); `FileNotFoundError: .../basis/zeitkerne.npz` (with `PYTHONPATH=.`) (`M7-H-006`) |
| Book-to-`labs/` 1:1 discovery | 17/20 linked | `cp2_feldlabor`, `cp2_genauigkeit`, `transferatlas` unmentioned in `book/canonical/` (`M7-H-014`) |
| `make -C argesim_benchmarks/kernels test` | PASS (`4/4`) | All 4 C++20 kernels pass `-Werror -pedantic` (`allocs=0`, `max_diff=0`) |
| 33 Book Python `lstlisting` extractions | `30+3` PASS | `ch01..ch28, ch32..ch34` pass on system Python 3.14.7; `ch29 (39.16s), ch30 (5.73s), ch31 (2.33s)` pass on `ops-venv312` (`torch 2.8.0+cpu`), fail `ModuleNotFoundError: torch` on stdlib Python (`M7-H-016`) |
| Solver Edge-Case Challenger Probes | PASS (verified) | `brent_bracketed` at `2**30` returns `EventBracket(..., 'time_resolution')`; `InitialValueProblem` raises exact `ValueError` contracts; `cqss1` on `500*(0.02-x)` rejects zero-time cycle (`IntegrationError`), `liqss1` completes in `0` internal events; `esdirk32` `acc=453, rej=3`; `solve_rattle_pendulum` `max_residual=4.441e-16`; `ChronologicalGroupSplit` embargo gap `=9`; `C13OffsetFreeMPC(track_load=True)` `c_track=[[1,0,5,0,0]]`; `HybridCorrectedSolver` NaN guard returns finite fallback (`fallback_triggered=True`) |
