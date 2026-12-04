# Pass 1 Independent Scientific Review -- Reviewer E

- **Repository**: `/home/lstenzel/argesim-hyperposition-benchmarks` (branch `rev/m7-reviews-and-release`)
- **Reviewer Role**: Reviewer E (Scientific Reviewer & Semantic Old-to-New Completeness Auditor)
- **Scope**:
  - Band III (`book/canonical/band3/ch23..ch34`) and Appendices B/C/D/F (`book/canonical/appendices/app[BCDF]_*.tex`)
  - Traceability & evidence pipelines (`ARGESIM_Buchstand.json`, `scripts/verify_traceability.py`, `docs/quality/grand_revision/traceability/data/*.json`, `manifests/m6_fig_band23.json`)
  - Supporting benchmark & experiment code (`argesim_benchmarks/models/c01_lithium_cluster.py`, `c05_two_state.py`, `c18_nonlinear_identification.py`, `c19_groundwater.py`, `c21_state_events.py`, `argesim_benchmarks/experiments/sciml_operator_study.py`, `mpc_crane_study.py`, `book/figures/band3/generate_band3_figures.py`)
  - Compiled PDFs (`docs/ARGESIM_Band_III_Anwendungen.pdf`, `docs/ARGESIM_SOLVER_STUDY.pdf`) and Gate reports (`docs/quality/grand_revision/gates/*.json`)
  - Semantic Old-to-New completeness vs. `docs/lehrbuch/gesamtausgabe/lehrbuch_numerische_simulation.md` (`Kapitel 9`..`Kapitel 18`, `Anhaenge C, D`) and `docs/quality/grand_revision/migration_matrix.csv`
- **Deliverables**:
  - This review report: `docs/quality/grand_revision/reviews/pass_1_reviewer_E.md`
  - Findings DB fragment: `docs/quality/grand_revision/findings/m7_pass1_E.csv`

---

## 1. Executive Outcome & Finding Summary

Band III and Appendices B/C/D contain strong scientific material -- especially the PR #102 leakage-free multi-seed SciML operator evaluation, the honest admission of negative CPU break-even on small grids (`Strang-FD 0.199 ms` vs. deep NOs `0.294-0.783 ms`), the autoregressive rollout blowup, conformal UQ under-coverage under frequency shift, and the MPC mismatch fallback demonstration. However, Pass 1 identified **17 confirmed scientific, traceability, and migration findings** (**5 P0**, **8 P1**, **4 P2**, **0 P3**) that block release readiness:

| Severity | Count | Key Finding IDs | Summary |
| --- | ---: | --- | --- |
| **P0** | 5 | `M7-E-001` .. `M7-E-005` | False H2->Band I mapping in `migration_matrix.csv`; fabricated/wrong C01 & C05 ODEs; inverted C21 fold inequality (`b > b_turn`); PR #96/#97 Hankel field blending rewritten as a 32768-tick lid-velocity ramp; omission & `14/13/13` distortion of legacy Kap. 17 |
| **P1** | 8 | `M7-E-006` .. `M7-E-013` | Stale pre-M0-P3-004 pass counts in `ch24`; C18 5 Hz vs. 100 Hz provenance contradiction; stale PR #102 UQ split text (`ch31:72`), crane sway peak (`ch33:283`), and `M4-SCI-003`; major omissions from legacy Kap. 9 & Kap. 16; Gate 5 `publication` FAIL (timeouts) |
| **P2** | 4 | `M7-E-014` .. `M7-E-017` | C03 state-vector mismatch (`ch24` vs. `appB`); garbled prose & draft formula in `ch24`; double `"Kapitel Kap."` & misdirected `\kapref` / `\volref`; unexplained `OOD Param` fallback limitation in Table D.6 |
| **P3** | 0 | -- | None logged separately |

---

## 2. Empirical Evidence Traceability & PR #102 Refresh Audit

### 2.1 Traceability Infrastructure
- `python3 scripts/verify_traceability.py --check-files --json` passes structurally: `files_checked=6`, `records_checked=38`, `error_count=0`.
- `docs/ARGESIM_Buchstand.json` provides SHA-256 digests matching the cited ARGESIM v10.0 reference snapshot and `appF_literatur_und_rechenstand.tex`.
- `docs/quality/grand_revision/traceability/data/m4_sciml_operator_study.json`, `m4_mpc_crane_study.json`, and `m3_perf_scaling_study.json` cleanly store multi-seed and single-run artifacts.

### 2.2 PR #102 Codex-P2 Refreshed Metrics Audit
Most tables in `ch30` and `appD` (Tables D.6 and D.7) accurately reflect PR #102 refreshed values (`train=66, select_val=17, conformal_cal=17, test=20`; `conformal_q_hat=1.93188`; `in_dist_empirical_coverage=0.92959`; `ood_high_freq_empirical_coverage=0.74421`; `in_dist_mean_alpha=0.89102`; `ood_mean_alpha=0.21704`; `Classical-Strang-FD 0.199 ms`, deep NOs `0.294-0.783 ms`, `HybridCorrectedSolver 0.801 ms`; `OOD HighFreq` pure NOs `1.80-2.69`, `HybridCorrectedSolver 0.04084`). Four stale pre-PR #102 remnants remain:

1. **`M7-E-008` (P1) -- `ch31_fehler_ood_uq_hybrid.tex:72` (`Band III` p.88, `SOLVER_STUDY` p.345)**: Prose states conformal calibration scores are computed on `"in sciml_operator_study.py der Validierungs-Split"`, contradicting PR #102's dedicated `conformal_cal=17` split (disjoint from `select_val=17`, correctly stated at `ch31:77`).
2. **`M7-E-009` (P1) -- `ch33_mpc_kranregelung_c13.tex:283` (`Band III` p.113, `SOLVER_STUDY` p.368)**: Takeaway #3 still states `2,146 rad` pendulum sway, contradicting `m4_mpc_crane_study.json:51` (`2.162921437 rad`) and `ch33:143,262` (`2,163 rad`, `Band III` p.110).
3. **`M7-E-010` (P1) -- `docs/quality/grand_revision/findings/m4_sciml_mpc.csv:4` (`M4-SCI-003`)**: Findings DB entry still cites pre-PR #102 timings/errors (`0.93-1.02 ms`, `0.27 ms`, `1.55-2.63`) instead of refreshed `m4_sciml_operator_study.json` values (`0.294-0.801 ms`, `0.199 ms`, `1.65-2.86`).
4. **`M7-E-007` (P1) -- C18 5 Hz vs. 100 Hz Provenance Contradiction**: `sciml_operator_study.py:613` runs `c18_digitized_data(sampling_hz=5)` to produce `negative_results.c18_identification_gap` (`ARX r=0.94916`, `Parallel-ANN 0.95068`, `Dyn.-ANN one-step 0.50680`, `free-run 0.57014`), yet `c18_nonlinear_identification.py:265` hardcodes provenance `"digitized official C18 Figure 1, PDF vector traces on a 100 Hz grid"`, `generate_band3_figures.py:667` plots those 5 Hz M4 curves under legend `"Gemessen (100 Hz)"` (`Band III` p.70), and `appD:218` Table D.7 (`Band III` p.153) cites them `"auf digitalisierten 100-Hz-Kurven"`.

Additionally, **`M7-E-017` (P2)**: Table D.6 (`Band III` p.152) reports `HybridCorrectedSolver OOD Param = 0.65920` (no gain over pure NOs `0.6595-0.7039`) while leaving `Classical-Strang-FD OOD Param = ---` without explaining in `ch31` or `appD` why the residual/alpha fallback fails under diffusivity-parameter shift while succeeding under frequency shift (`0.04084`).

---

## 3. ARGESIM Benchmark & PDE/LBM Scientific Rigor (Band III & Appendices B/C)

1. **`M7-E-002` (P0) -- Fabricated/Wrong C01 and C05 Governing Equations**:
   - **C01**: `argesim_benchmarks/models/c01_lithium_cluster.py:60-75` implements `r' = -gamma_r*r + k_r*m*f`, `m' = gamma_r*r - gamma_m*m + k_f*f^2 - k_r*m*f`, `f' = gamma_r*r + 2*gamma_m*m - k_r*m*f - 2*k_f*f^2 - L_loss*f + P`. In contrast, `ch24:30-34` (`eq:III_2_c01`, `Band III` p.26) prints invented equations (`r' = p - k_1*r - k_2*r*m`, `m' = k_2*r*m - k_3*m`, `f' = k_3*m - k_4*f`), and `appB:132-134` (`Band III` p.133) prints a third incompatible system (`r' = P - k_r*r - k_f*r*m`, etc.) while citing `\eqref{eq:III_2_c01}`.
   - **C05**: `argesim_benchmarks/models/c05_two_state.py:19-68` and legacy `Kapitel 11` (`L6117-L6120`) define `y1' = a*(y2 + c2 - y1)`, `y2' = b*(c4 - y2)` starting at `(4.2, 0.3)` with mode pairs `(0.4, 5.5)` and `(-0.3, 2.73)`. Instead, `ch24:53-58` (`Band III` p.26) swaps the state variables and writes `x1' = x2 - x1`, `x2' = a*(b*s(t) - x2)` from `(0, 0)` with `b = 3.5651205` and `s in {0, 1}` -- from `(0, 0)`, `x1, x2 <= 3.5651205`, making the upper hysteresis threshold `5.8` mathematically unreachable and contradicting `fig_III_02` Panel B.
2. **`M7-E-003` (P0) -- Inverted C21 Fold Existence Inequality (`ch24:124` vs. `202`)**: `ch24:124` (`Band III` p.27) claims two diode roots exist for `b > b_turn` (~0.2802 V). Because `b(z) = z - R_2*I_S*(exp(z/U_T)-1)` has `b''(z) < 0` on `z > 0` and a strict maximum at `(z_*, b_turn)`, two positive roots exist for `0 < b < b_turn` (`b < b_turn`, as stated at `ch24:202`, `Band III` p.30, and `generate_band3_figures.py:375`).
3. **`M7-E-004` (P0) -- Misrepresentation of PR #96/#97 Hankel Blending in `ch27` (`Band III` p.51-57)**: Legacy `Kapitel 16` (`L8976-L9045`) defines the cubic Hermite weight `w(s) = s^2*(3 - 2*s)` over `K_1 = 32768 .. K_2 = 65536` as field blending `u = (1 - w)*u_fein + w*u_Hankel` between a `257^2` fine field and a `65^2` + Hankel coarse field (suppressing the 4-tick switching spike from `0.00739746 U_0` to `3.31e-10 U_0` and delivering `2.74x-5.09x` speedup). `ch27:14,83-98,148-196,250,257,277-280` turns this into a boundary-condition lid-velocity ramp `u_lid(n) = U_0 * w(s_n)` starting at `u_lid = 0` for `32768` ticks, which changes the physical startup problem and cannot yield the claimed `2.74x-5.09x` acceleration.
4. **`M7-E-006` (P1) -- Stale Pre-M0-P3-004 Pass Counts in `ch24`**: `ch24:267,278,280-282` (`Band III` p.31-32, `SOLVER_STUDY` p.292) still cite `5/57` (C03), `28/57` (C07), `52/57` (C11), and `53/57` (C12), contradicting the fixed counts `4/57`, `26/57`, `49/57`, and `51/57` in `appB` (`Band III` p.134-135), `appC`, and `ch34`.
5. **`M7-E-014` (P2) -- C03 State Vector Mismatch**: `ch24:41` writes `(u_{C1}, u_{C2}, i_{L1}, i_{L2})^T` while `appB:146` writes `(i_{L1}, u_{C2}, i_{L3}, u_{C4})^T`.
6. **`M7-E-015` (P2) -- Garbled Prose & Draft Formula in `ch24`**: `ch24:134` (`Band III` p.28) reads `"verfehlt radau bereits bei 0,0152 us nicht an der Steifigkeit"`, and `ch24:169` (`Band III` p.29) leaves an unfinished placeholder `(\sin 0 - \sin(-\pi/2 + \dots))`.
7. **`M7-E-016` (P2) -- Broken Cross-References**: `Kapitel~\kapref{...}` in `ch23:150`, `ch24:311`, `ch26:280` expands via `preamble.tex:129` (`\newcommand{\kapref}[1]{Kap.~\ref{#1}}`) to `"Kapitel Kap. 5"` / `"Kapitel Kap. 3"` (`Band III` p.18, p.33, p.49; `SOLVER_STUDY` p.293, p.308). Moreover, `ch23:150` points the `mliqss` `O(N^3)` caching fix to `ch:III_5` (CP2 cavity) instead of Band II `ch18` (LIQSS), and `appD:118` `\volref[Kap.~III.5, III.7, III.8]{III}{ch:III_8}` drops its optional argument in single-volume mode and prints `"Abschn. 8 (S. 63)"` (`Band III` p.150).

---

## 4. Semantic Old-to-New Completeness Audit (`lehrbuch_numerische_simulation.md` Kap. 9..18 vs. Band III + Appendices)

1. **`M7-E-001` (P0) -- Broken `migration_matrix.csv` Accounting for `Kapitel 10..18`**:
   - All 159 `legacy_subsection` rows for `Kapitel 10..18` (`H2-143..H2-301`, `L5829-L9896`) are falsely mapped to Band I (`19` to `ch:I_1`, `140` to `ch:I_5`).
   - Zero H2 rows map to `ch:III_1..III_7, III_11, III_12`.
   - The file lacks the per-row semantic migration rationale mandated by `ORIGINAL_REQUEST.md`.
2. **`M7-E-005` (P0) -- Legacy `Kapitel 17` (`L9081-L9456`) Omission & `14/13/13` Distortion**:
   - Almost all of legacy Chapter 17 (`DP recursion C(A,k)`, undecidable pairs, dual witness `r <= 1`, all eight 28-task tables `tab-k17-01..08`, 352-scenario action network `538 vs 535 vs 528 vs 1014`, 5101-rate C19R evaluation `9.48 vs 11.65`, Hoeffding `n=738`) is absent from Band III and Appendices.
   - `ch23:161,223-236` (`Band III` p.19-20) misinterprets C19R's `G/F/A = 14/13/13` selection-plan counts as a spatial `"Verhaeltnis 14/13/13"` sensor allocation and pairs it with the single day-4.75 uncertainty drop `13.26% -> 8.51%`.
3. **`M7-E-011` (P1) -- Legacy `Kapitel 9` (`9.6-9.7`, `9.29-9.36`, `9.38`, `9.44`) Omissions**:
   - Missing quantitative studies and negative results: wave-law selection (`1.62874/0.11403/1.72070`), PINN curvature reduction (`3.3120%->0.2589%`), Physics-Layer (`tab-k09-03`), damped string `beta` (`62.1529% vs 0.1778%`), dual action-selection & Chebyshev analytical dual filter (`1/s, 2*rho^j/s`), C++20/GMP `481` exact checks, `432` string evals (`1.985 vs 0.567 ms`), hardened well (`121/162`), 7-kernel `tab-k09-05` (`352` finite + `5101` C19R + 800-iter overfitting `4410->4172`), CP1/B peak overshoot negative result (`9.38`: `6.35586 vs 6.68025`), and `9.44` D2Q5/param-varying/17x17 cavity studies (`tab-modal-04`, `tab-modal-06` `65.413% vs 0.335%`, `2.41 ms vs 57.87 ms`, `23.98x`).
4. **`M7-E-012` (P1) -- Legacy `Kapitel 16` PDES & Failure-Mode Omissions**:
   - Missing PDES partition replications (`0.090/0.076` speedup, `CP1/C 99.93%` imbalance, `28.77M` rollbacks), 14-variant time-transfer cavity failure (`0/14` passing, `L8706-L8720`), and `26.64%` modal phase-state ROM failure (`L8698`).

---

## 5. Compiled PDFs & Publication Gate Audit

- `docs/ARGESIM_Band_III_Anwendungen.pdf` (172 pages) and `docs/ARGESIM_SOLVER_STUDY.pdf` (464 pages) visually confirm the source defects logged above (exact PDF pages cited in `m7_pass1_E.csv`).
- **`M7-E-013` (P1) -- Gate 5 `publication` FAIL**: `docs/quality/grand_revision/gates/publication_report.json` reports `exit_code=1` because `canonical_book_build` timed out after 300s and `pdf_visual_text_check_ARGESIM_SOLVER_STUDY` timed out after 240s, leaving the Gesamtausgabe PDF visual/text verification incomplete.

---

## 6. Pass 1 Verdict

**NO-GO (HOLD FOR M7 REMEDIATION)**: Resolve all **5 P0** and **8 P1** findings (plus **4 P2** editorial/cross-ref items), re-sync `migration_matrix.csv` and `m4_sciml_mpc.csv`, rebuild all PDFs, and achieve a clean Gate 5 `publication` PASS before Pass 2 re-verification.
