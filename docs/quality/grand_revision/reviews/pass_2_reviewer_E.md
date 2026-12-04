# Pass 2 Independent Scientific Verification Review -- Reviewer E

- **Repository**: `/home/lstenzel/argesim-hyperposition-benchmarks` (branch `rev/m7-reviews-and-release`)
- **Reviewer Role**: Reviewer E (Scientific Reviewer & Semantic Old-to-New Completeness Auditor)
- **Verification Scope**:
  - All 17 Pass-1 findings (`M7-E-001`..`M7-E-017`) in `docs/quality/grand_revision/findings/m7_pass1_E.csv`
  - Modified/regenerated sources: `docs/quality/grand_revision/migration_matrix.csv`, `docs/quality/grand_revision/findings/m4_sciml_mpc.csv`, `docs/quality/grand_revision/traceability/data/m3_perf_scaling_study.json`, `m4_sciml_operator_study.json`, `argesim_benchmarks/models/c18_nonlinear_identification.py`, `argesim_benchmarks/experiments/sciml_operator_study.py`, `book/figures/band3/generate_band3_figures.py`, `book/figures/band3/fig_III_07_sciml_c18_ident.pdf`, `scripts/run_quality_gates.py`
  - Band III & Appendices: `ch23`, `ch24`, `ch26`, `ch27`, `ch28`, `ch29`, `ch30`, `ch31`, `ch33`, `appB`, `appD`, `appE_band3_p1_loesungen.tex`
  - Rebuilt PDFs (`pdfinfo` + `pdftotext`): `docs/ARGESIM_Band_I_Grundlagen.pdf` (164p), `docs/ARGESIM_Band_II_Solvertechnik.pdf` (172p), `docs/ARGESIM_Band_III_Anwendungen.pdf` (185p), `docs/ARGESIM_SOLVER_STUDY.pdf` (481p)
  - Read-only checks: `verify_traceability.py --check-files --json`, `merge_revision_state.py --check --json`, `check_ascii.py`
- **Deliverables**:
  - This Pass-2 report: `docs/quality/grand_revision/reviews/pass_2_reviewer_E.md`
  - Pass-2 open/residual findings fragment: `docs/quality/grand_revision/findings/m7_pass2_E.csv`

---

## 1. Pass 2 Verdict

**HOLD FOR FINAL 2-ITEM CLOSURE (15/17 Pass-1 findings verified fixed; 2 P1 residuals open in `m7_pass2_E.csv`)**

Substantively, every P0 mathematical, physical, and migration defect (`M7-E-001`..`M7-E-005`) and 6 of 8 P1 findings plus all 4 P2 findings were cleanly resolved across code, `migration_matrix.csv`, figures, Band III chapters, Appendices, and rebuilt PDFs. However, two P1 items logged as `verified` in `m7_pass1_E.csv` remain open upon direct inspection:
1. **`M7-E2-001` (P1, unfixed `M7-E-009`)**: `book/canonical/band3/ch33_mpc_kranregelung_c13.tex:283` STILL contains `$2{,}146\,\unit{rad}$`, and both rebuilt PDFs still print `2,146 rad` (`Band III` p.121, `SOLVER_STUDY` p.380), contradicting `m4_mpc_crane_study.json:51` (`2.162921437 rad`) and `ch33:143,262` (`2,163` / `2,1629 rad`).
2. **`M7-E2-002` (P1, unpersisted Gate 5 artifact `M7-E-013`)**: `scripts/run_quality_gates.py:708-757` fixed the staging `--output-dir` and timeout budget (`900s`/`600s`) and all 4 PDFs were rebuilt, yet `docs/quality/grand_revision/gates/publication_report.json` on disk was NOT refreshed (`status=FAIL`, `exit_code=1`, `2026-12-04T02:31:58Z`, `f4139bb533e8`). Additionally, `scripts/merge_revision_state.py --check` currently fails on sibling `m7_pass2_D.csv:2` (`malformed CSV row`) and stale `findings_db.{csv,json}` / `coverage_summary.json`.

---

## 2. Per-Finding Verification Table (`M7-E-001` .. `M7-E-017`)

| Pass-1 ID | Sev. | Pass-2 Status | Verification Evidence |
| --- | --- | --- | --- |
| `M7-E-001` | P0 | **VERIFIED_FIXED** | `migration_matrix.csv` (574 rows): all 232 `H2-143..301` (`legacy_subsection`) rows now map to `Band III` (133), `Appendices` (80), `Band III + Appendices` (16), `Band II + III` (3), with `0` mapped to `Band I`; all 574 rows carry explicit `action` rationales and `preserved_evidence_ref`. |
| `M7-E-002` | P0 | **VERIFIED_FIXED** | `ch24:30-35` and `appB:132-139` (`Band III` p.26, p.143) match `c01_lithium_cluster.py:60-75` (`3r+2m+f` invariant verified in `appE_band3_p1_loesungen.tex:178-185`); `ch24:51-57` and `appB:158` match `c05_two_state.py` (`y_1' = a(y_2+c_2-y_1)`, `y_2' = b(c_4-y_2)`, `(4.2, 0.3)`). |
| `M7-E-003` | P0 | **VERIFIED_FIXED** | `ch24:120-123` (`Band III` p.27, `SOLVER_STUDY` p.294) states `b_turn = z_* - U_T + R_2 I_S approx 0.280158 V` and `0 < b < b_turn`, consistent with `ch24:211-213` (`SOLVER_STUDY` p.297) and `appE_band3_p1_loesungen.tex:171` (`0.228167 V` for `ex:III_2_4`). |
| `M7-E-004` | P0 | **VERIFIED_FIXED** | `ch27:14,87-109,143-154,169-195,312,319,349` cleanly describes PR #96/#97 cubic Hermite coarse-fine field blending `u(n) = (1-w)u_fein + w u_Hankel` (`3.31e-10 U_0` vs `0.00739746 U_0`; `5.05x/4.73x/2.74x` online speedup), with zero lid-velocity ramp claims in PDFs. |
| `M7-E-005` | P0 | **VERIFIED_FIXED** | `ch23:156-189,260-273,349-356,385-415` (`SOLVER_STUDY` p.283-288) restores legacy Kap. 17 (`subsec:III_1_messplanung`, `C(A,k)`, undecidable pairs `C01 3.370 vs 3.579`, dual witness `r<=1`, Hoeffding `n=738`, full 28-task `tab:III_1_messplanung` with `352` scenarios `538/535/528/1014` and C19R `5101` rates `9.48 vs 11.65`) and separates day-4.75 `13.26%->8.51%` from `G/F/A=14/13/13` plan counts. |
| `M7-E-006` | P1 | **VERIFIED_FIXED** | `ch24:280,292,294-296` (`Band III` p.31-32, `SOLVER_STUDY` p.298-299) now report `4/57` (C03), `26/57` (C07), `49/57` (C11), `51/57` (C12); `appB` (`Band III` p.144-145) retains legacy references strictly as historical baseline corrections. |
| `M7-E-007` | P1 | **VERIFIED_FIXED** | `c18_nonlinear_identification.py:265-269` emits `{sampling_hz} Hz subsampled from 100 Hz PDF vector traces`; `m4_sciml_operator_study.json` stores `sampling_hz=5.0` with updated provenance; `generate_band3_figures.py:680` & `fig_III_07_sciml_c18_ident.pdf` label `"Digitalisiert (5 Hz, 100-Hz-Raster)"`; `ch29:142,148,265-267,276` & `appD:226` (`Band III` p.81, p.162; `SOLVER_STUDY` p.340, p.343, p.421) match. |
| `M7-E-008` | P1 | **VERIFIED_FIXED** | `ch31:72` (`Band III` p.96, `SOLVER_STUDY` p.356) now explicitly cites `Kalibrierungssplit conformal_cal mit 17 Trajektorien, strikt getrennt vom Modellauswahl-Split select_val`. |
| `M7-E-009` | P1 | **STILL_OPEN** | `ch33:283` (`Band III` p.121, `SOLVER_STUDY` p.380) STILL prints `2,146 rad Pendeln`, contradicting `m4_mpc_crane_study.json:51` (`2.162921437 rad`) and `ch33:143,262` (`2,163`/`2,1629`). Re-logged as `M7-E2-001`. |
| `M7-E-010` | P1 | **VERIFIED_FIXED** | `m4_sciml_mpc.csv:4` (`M4-SCI-003`) updated to `0.294-0.801 ms`, `0.199 ms`, `1.65-2.86`, `0.04084`. |
| `M7-E-011` | P1 | **VERIFIED_FIXED** | Legacy Kap. 9 empirical & negative studies restored across `ch29:280-286` (`9.6-9.7` wave law `1.62874/0.11403/1.72070`, PINN curvature `3.3120%->0.2589%`, Physics-Layer, damped string `beta 62.1529% vs 0.1778%`), `ch30:282-286` (`9.44` D2Q5/param-varying `65.413% vs 0.335%`, `17x17` cavity `2.41 vs 57.87 ms, 23.98x`), and `ch31:259-266` (`9.29-9.32` Chebyshev/GMP 481 & 432 evals `1.985 vs 0.567 ms` & `121/162`, `9.34-9.36` 7-kernel `352+5101` & `4410->4172`, `9.38` CP1/B `6.68025 vs 6.35586`, `S=3.244`). |
| `M7-E-012` | P1 | **VERIFIED_FIXED** | Legacy Kap. 16 negative/PDES studies restored in `ch27:274-303` (`0/14` time-transfer cavity failure, `26.64%` 1-mode phase-state ROM) and `ch28:76` (`0.090/0.076` partition speedup, `CP1/C 99.93%` imbalance, `28.77M` rollbacks). |
| `M7-E-013` | P1 | **PARTIAL_STALE_REPORT** | `scripts/run_quality_gates.py:708-757` implemented staging `--output-dir` and `900s`/`600s` timeouts, and all 4 PDFs rebuilt cleanly; however `docs/quality/grand_revision/gates/publication_report.json` on disk was not re-run and still reports `FAIL` (`exit_code=1`, `2026-12-04T02:31:58Z`). Re-logged as `M7-E2-002`. |
| `M7-E-014` | P2 | **VERIFIED_FIXED** | `ch24:40` and `appB:148` both write `(i_{L1}, u_{C2}, i_{L3}, u_{C4})^T`. |
| `M7-E-015` | P2 | **VERIFIED_FIXED** | `ch24:133` and `ch24:179-182` clean up the garbled `radau` prose and incomplete `\sin` draft formula. |
| `M7-E-016` | P2 | **VERIFIED_FIXED** | `ch23:153` targets `\volref[Kap.~II.8]{II}{ch:II_8}`; `ch24:325` and `ch26:291` remove duplicate `Kapitel`; `appD:123` uses three separate `\volref` calls; `pdftotext` confirms zero `"Kapitel Kap."` or `"??"` in `Band III` and `SOLVER_STUDY`. |
| `M7-E-017` | P2 | **VERIFIED_FIXED** | `ch31:253` and `appD:207` explain why `HybridCorrectedSolver` gains no fallback advantage under `OOD Param` (`0.65920` vs `FNO2d 0.68000`): input fields remain in the smooth low-frequency subspace, so the input spectral OOD gate does not fire. |

---

## 3. Additional Pass-2 Cross-Checks (`m3_perf_scaling_study.json` & Rebuilt PDFs)

- **Zero-contention `m3_perf_scaling_study.json` coherence**: Directly cross-checked `m3_perf_scaling_study.json` against `ch28` (`tab:III_6_summary`, `bsp:III_6_karp_flatt`, text lines 58-66): CP1-B threading (`0.03119 -> 0.51750 s`, `S_2 = 0.0603`, `f_e = 32.18`), CP2 strong processes (`0.02974 -> 0.02504 [S_2=1.188] -> 0.02386 [S_4=1.246]`), CP2 weak processes (`0.01565 -> 0.02780 [E_w=56.3%] -> 0.05040 [E_w=31.1%]`), 1D diffusion QSS vs RK45 (`rk45 0.821 ms / 19 RHS`, `qss3 2.35 ms / 20 RHS / 0 accepted_steps`), PDES 8-LP (`7.562 / 8.987 / 10.335 / 10.820 s`), and LBM C++20 AoS/SoA (`18.10 / 18.42 MLUPS`, `mass_rel_err = 3.524e-4`) all match to reported precision.
- **Traceability & ASCII**: `python3 scripts/verify_traceability.py --check-files --json` passes (`files_checked=6`, `records_checked=38`, `error_count=0`). `pass_2_reviewer_E.md` and `m7_pass2_E.csv` pass `scripts/check_ascii.py` with 0 non-ASCII bytes.
- **Note on `scripts/merge_revision_state.py --check`**: Currently fails due to sibling `docs/quality/grand_revision/findings/m7_pass2_D.csv:2` (`malformed CSV row (column count mismatch)`) and stale merged outputs (`findings_db.csv`, `findings_db.json`, `coverage_summary.json`). `m7_pass1_E.csv` and `m7_pass2_E.csv` both parse cleanly under strict CSV validation.

---

## 4. Before-vs-After Quality Scores (1--10)

| Dimension | Pass 1 (Before) | Pass 2 (After) | Justification with Evidence |
| --- | :---: | :---: | --- |
| **Scientific Rigor** | 5 / 10 | **9 / 10** | Pass-1 P0 equation/physics fabrications (`ch24` C01/C05 ODEs, `ch24:124` `b > b_turn` inversion, `ch27` lid-velocity ramp vs PR #96/#97 Hankel blending) and C18 `5 Hz` vs `100 Hz` provenance mismatch are fixed across `.tex`, `.py`, figures, and PDFs; negative results (`19.69x` rollout blowup, CPU `0.199 vs 0.294-0.801 ms`, `OOD Param` spectral-gate limitation) are honestly explained. Deducted 1 point solely for the unfixed `2,146 rad` vs `2,163 rad` inconsistency at `ch33:283` (`M7-E2-001`). |
| **Traceability** | 6 / 10 | **9 / 10** | `verify_traceability.py --check-files` passes (`6` files, `38` records, `0` errors); zero-contention `m3_perf_scaling_study.json`, PR #102 `m4_sciml_operator_study.json`, `m4_sciml_mpc.csv` (`M4-SCI-003`), `fig_III_07`, and `ch24` (`4/57, 26/57, 49/57, 51/57`) align. Deducted 1 point because `gates/publication_report.json` on disk still records pre-fix `FAIL` (`M7-E2-002`) and `findings_db` merge check has stale outputs / sibling `m7_pass2_D.csv` syntax error. |
| **Legacy-to-New Completeness** | 4 / 10 | **9 / 10** | `migration_matrix.csv` was completely overhauled (`232` `H2-143..301` rows properly mapped to `Band III` / `Appendices` / `Band II+III`, `0` left in `Band I`, full per-row rationales); legacy Kap. 17 (`subsec:III_1_messplanung`, `C(A,k)`, `r<=1`, 28-task `tab:III_1_messplanung`, `352`/`5101`/`738`, `14/13/13` vs day-4.75 fix), Kap. 9 (`9.6-9.7`, `9.29-9.36`, `9.38`, `9.44`), and Kap. 16 (`0/14` time-transfer cavity, `26.64%` modal ROM, `0.090/0.076` PDES, `99.93%` imbalance) are genuinely migrated and rendered in the 185p/481p PDFs. |
