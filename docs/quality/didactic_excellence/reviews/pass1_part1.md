# M13 Pass 1 Cold-Start Review Report -- Part 1 (Reviewers A-F)

- **Work Package:** `WP-M13-01-A`
- **Branch / Audited Commit:** `rev/m10-math-didactics` @ `09a61cd18425a4c8e3a1f7a72b7472fc561db85c`
- **Workspace Policy:** Strictly read-only toward `.tex`, `.py`, `.bib`, `labs/`, and state `.json` files (`WP-M13-01-B` handles the disjoint 90 findings in Part 2). `max_heavy_tasks=0` (no full-book PDF compile).

## 1. Classification Summary (74 / 164 Disjoint Part 1 Findings)

- **Audited Total:** `74` (`mathematical_rigor`: 33, `didactic_sufficiency`: 19, `didactic_structure`: 1, `numerical_correctness`: 10, `performance_hpc`: 2, `scientific_methodology`: 5, `neural_operator_depth`: 1, `software_architecture`: 3)
- **`recommended_verified_local`:** `57`
- **`recommended_verified_open_pdf_gate`:** `16` (all verified locally in source/code/tests; only W08 PDF visual/layout/TOC check or remote PR #106 sync remains)
- **`reopen_defect`:** `1` (`M8-B3A-020`)
- **`new_findings_count`:** `0` (recorded in `docs/quality/didactic_excellence/findings/m13_pass1_part1_findings.json`)

## 2. Reopened Defect (1)

- **`M8-B3A-020` (`P1`, `performance_hpc`, `book/canonical/band3/ch28_parallelisierungsstudien.tex`):**
  - **Fixed locally:** Karp-Flatt derivation from Amdahl's law (`ch28:30`), weak-scaling Gustafson speedup vs efficiency and `ProcessPoolExecutor` spawn/IPC separation (`ch28:37, 60`), explicit unpinned/`--oversubscribe` cluster separation in `tab:III_6_summary` (`ch28:232`), and `Schnittstellenband-Belegung` definitions (`R_j`, `E_p(h)`, `r_i` at `ch28:73`).
  - **Unmet acceptance criterion:** `"3+ HPC principle diagrams added"` (`GIL/SMT, MPI row-vs-tile halo, and CMB/Time-Warp timeline diagrams`). Chapter `ch28` still embeds only the legacy 2-panel empirical result plot `fig_III_06_parallel_studies.pdf`; neither `book/figures/band3/` nor `book/figures/band2/` contains a GIL/SMT architectural diagram or an MPI row-vs-tile halo diagram, and `ch28` embeds no CMB/Time-Warp diagram (`W08` blank p.74 layout check also remains open).

## 3. Automated Tests & Integrity Checks Executed

| Check | Command / Scope | Result |
| :--- | :--- | :--- |
| Core solver & ARGESIM tests | `pytest tests/test_pr106_codex_energy.py tests/test_argesim_c19.py tests/test_qss_calendar_regressions.py tests/test_qss_pdes_calendar.py tests/test_argesim_c07.py tests/test_argesim_c12.py tests/test_argesim_c21.py -v` | **77 passed, 43 subtests passed** (0 failed) |
| SciML & CP2 operator tests (`ops-venv312`) | `pytest tests/test_sciml_operators.py tests/test_cp2_operators.py -v` | **15 passed** (0 failed) |
| Labs & v11 workflow tests | `pytest tests/test_labs_contract.py tests/test_v11_workflows_and_state.py -v` | **28 passed, 56 subtests passed** (0 failed) |
| Didactic Gates (`G-DID-01..08`) | `python3 tools/review_workflows/run_didactic_gates.py` | **G-DID-01..07 PASS**; `G-DID-08 FAIL` (open W08 PDF review) |
| ASCII & Traceability & State | `check_ascii.py`, `verify_traceability.py`, `merge_revision_state.py --check --require-synced` | **ALL PASS** (`2647` files ASCII-clean; `99` traceability records, `0` errors) |

## 4. Per-Reviewer Cold-Start Summaries (Reviewers A-F)

### `reviewer_a_math` (`mathematical_rigor`)
- **Counts:** `27` `recommended_verified_local`, `6` `recommended_verified_open_pdf_gate`, `0` `reopen_defect`.
- **Summary:** Audited 33 mathematical_rigor findings across Band I (ch01-ch10), Band II (ch11-ch22), Band III (ch23-ch34), and Appendices A-C & E. Independently verified RK4/Stoermer-Verlet stability & energy bounds (ch05, ch08), Saltation matrix (ch09), Parallel DEVS closure & RATTLE unit scaling (ch14, ch16), Mid-Tread/Mid-Rise hysteresis bound 4/a and LIQSS order counterexamples (ch17, ch18), C07/C12/C19R/C21/C09 derivations (ch24-ch26, appB), SFNO trapezoidal quadrature vs Legendre orthogonality (ch30, operators.py), C13 KKT 2-step QP (+85/81 N in ch33:220; -35/162 N in appE_band3:230), and Gronwall/Sobolev trace proofs (appC). 27 verified locally; 6 await only W08 PDF rendering/PR sync (M8-B2A-003, M8-B2B-017, M8-B3A-007, M8-B3A-024, M8-B3B-004, V11-PR106-001); 0 new P0-P3 math defects.
- **Open PDF Gate IDs:** M8-B2A-003, M8-B2B-017, M8-B3A-007, M8-B3A-024, M8-B3B-004, V11-PR106-001
- **Reopened IDs:** none

### `reviewer_b_didactic` (`didactic_structure, didactic_sufficiency`)
- **Counts:** `14` `recommended_verified_local`, `6` `recommended_verified_open_pdf_gate`, `0` `reopen_defect`.
- **Summary:** Audited 19 didactic_sufficiency + 1 didactic_structure (M8-GESA-005) findings across Band I-III frontmatter/chapters, appE, and all 20 labs/*/exercises.md. Confirmed 0 '(Niveau ...)' template tags in band1/band2, uniform \chapter -> \begin{leitfrage} -> X.1 structure across all 34 chapters, coupled 2-state QSS1 hand calculation + event calendar parity against solvers.qss.qss1 (ch17), complete C03/C11/C15/C21/LQR/DARE derivations (ch24, ch33), Beta-Binomial/Holdout explanation for UQNO2d 69.57% simultaneous coverage (ch31), and accurate executable Tier 1-3 exercises across all 20 labs (V11-CLOUD-020). 14 verified locally; 6 await W08 PDF layout/TOC visual check (M8-B1A-001, M8-B1A-007, M8-B1A-018, M8-B2B-001, M8-GESA-005, V11-PREF-001); 0 new didactic defects.
- **Open PDF Gate IDs:** M8-B1A-001, M8-B1A-007, M8-B1A-018, M8-B2B-001, M8-GESA-005, V11-PREF-001
- **Reopened IDs:** none

### `reviewer_c_numerical` (`numerical_correctness`)
- **Counts:** `8` `recommended_verified_local`, `2` `recommended_verified_open_pdf_gate`, `0` `reopen_defect`.
- **Summary:** Audited 10 numerical_correctness findings and executed core numerical test suites (77 passed, 43 subtests in test_pr106_codex_energy, test_argesim_c19, test_qss_calendar_regressions, test_qss_pdes_calendar, test_argesim_c07, test_argesim_c12, test_argesim_c21; plus 15 passed in ops-venv312 test_sciml_operators/test_cp2_operators). Verified 125/768 ml calculation (ch03), 1001-step binary64 remainder step (ch05), QSS/CQSS1/LIQSS arithmetic and boundary intervals (ch17, ch18, appE_band2:131), Pareto tie-break Step 5 (ch23), TVD open outflow & Peaceman correction (ch26), non-periodic cavity slice L=N vs L=N-1 (ch27), and PBH vs SVD tolerance notes (ch32). 8 verified locally; 2 await W08 PDF inspection of fig:III_01 / appE_band2 cross-refs (M8-B2B-020, M8-B3A-005); 0 new numerical defects.
- **Open PDF Gate IDs:** M8-B2B-020, M8-B3A-005
- **Reopened IDs:** none

### `reviewer_d_performance` (`performance_hpc`)
- **Counts:** `1` `recommended_verified_local`, `0` `recommended_verified_open_pdf_gate`, `1` `reopen_defect`.
- **Summary:** Audited 2 performance_hpc findings (V11-CLOUD-017 in ch18 and M8-B3A-020 in ch28) plus spot-checked ch22/parallel.py and advanced_qss.py. V11-CLOUD-017 (O(|due|*N) complexity in ch18 matching advanced_qss.py) is verified locally. M8-B3A-020 is REOPENED (reopen_defect): while Karp-Flatt derivation (ch28:30), weak-scaling & ProcessPoolExecutor spawn separation (ch28:37,60), tab:III_6_summary cluster unpinned/--oversubscribe tags (ch28:232), and Schnittstellenband-Belegung (ch28:73) are fixed in source, its explicit acceptance criterion '3+ HPC principle diagrams added' (GIL/SMT, MPI row-vs-tile halo, CMB/Time-Warp timeline) remains UNMET in ch28 (ch28 embeds only legacy 2-panel result plot fig_III_06_parallel_studies.pdf, and neither band3 nor band2 contains GIL/SMT or MPI row-vs-tile halo diagrams; W08 p.74 blank check also remains open).
- **Open PDF Gate IDs:** none
- **Reopened IDs:** M8-B3A-020

### `reviewer_e_science` (`neural_operator_depth, scientific_methodology`)
- **Counts:** `4` `recommended_verified_local`, `2` `recommended_verified_open_pdf_gate`, `0` `reopen_defect`.
- **Summary:** Audited 5 scientific_methodology + 1 neural_operator_depth (M8-B3B-001) findings across ch26, ch29, ch30, appD, and ops-venv312 SciML tests (15/15 PASS). Verified all 10 Neural Operator families have individual subsections, tensor traces, and 10 v11 diagrams alongside tab:III_8_proto_vs_pub & tab:III_8_10axis (ch30); verified DPOT (ICML 2024) and PCM (arXiv:2611.19753) literature separation (ch30, ch31); verified 13x13->25x25 smooth-field resolution-transfer qualification (ch30:325); verified pointwise vs simultaneous conformal coverage & scoped negative results in appD:210-231; and verified 5 Hz vs 100 Hz separation in ch29. 4 verified locally; 2 await W08 PDF visual check (M8-B3A-014 for fig:III_04 Panel B, M8-B3B-013 for ch29 Fig. 7.1B/laborbox); 0 new scientific methodology defects.
- **Open PDF Gate IDs:** M8-B3A-014, M8-B3B-013
- **Reopened IDs:** none

### `reviewer_f_architecture` (`software_architecture`)
- **Counts:** `3` `recommended_verified_local`, `0` `recommended_verified_open_pdf_gate`, `0` `reopen_defect`.
- **Summary:** Audited 3 software_architecture findings (M8-B2B-018 in ch22, V11-CLOUD-024 in evaluate.py, V11-CLOUD-026 in lab_config.json) plus spot-checked solvers/explicit.py, qss.py, advanced_qss.py, control/crane_c13.py, and labs/_shared/lab_runtime.py. Verified exact parity between ch22 alg:II_12_scaling_metrics and argesim_benchmarks/parallel.py:132-187, read-only default + atomic --write/--output-dir in lab_runtime.py, and active enforcement of deterministic_seed, thread_env, and dependency checks across all 20 labs (28/28 tests, 56 subtests PASS in test_labs_contract.py + test_v11_workflows_and_state.py). All 3 findings verified locally; 0 new software architecture defects.
- **Open PDF Gate IDs:** none
- **Reopened IDs:** none

## 5. Complete Classification Lists (74 IDs)

- **`recommended_verified_local` (57):** M8-B1A-009, M8-B1A-011, M8-B1A-014, M8-B1A-016, M8-B1A-017, M8-B1B-008, M8-B1B-009, M8-B1B-011, M8-B1B-012, M8-B1B-014, M8-B1B-019, M8-B2A-006, M8-B2A-013, M8-B2A-014, M8-B2A-017, M8-B2B-004, M8-B2B-005, M8-B2B-007, M8-B2B-012, M8-B2B-015, M8-B2B-018, M8-B3A-004, M8-B3A-008, M8-B3A-010, M8-B3A-011, M8-B3A-012, M8-B3A-015, M8-B3A-016, M8-B3A-017, M8-B3A-018, M8-B3A-023, M8-B3B-001, M8-B3B-002, M8-B3B-006, M8-B3B-007, M8-B3B-012, V11-CLOUD-001, V11-CLOUD-002, V11-CLOUD-003, V11-CLOUD-005, V11-CLOUD-006, V11-CLOUD-009, V11-CLOUD-010, V11-CLOUD-011, V11-CLOUD-012, V11-CLOUD-014, V11-CLOUD-015, V11-CLOUD-016, V11-CLOUD-017, V11-CLOUD-018, V11-CLOUD-020, V11-CLOUD-024, V11-CLOUD-026, V11-CLOUD-028, V11-CLOUD-029, V11-CLOUD-030, V11-CLOUD-031
- **`recommended_verified_open_pdf_gate` (16):** M8-B1A-001, M8-B1A-007, M8-B1A-018, M8-B2A-003, M8-B2B-001, M8-B2B-017, M8-B2B-020, M8-B3A-005, M8-B3A-007, M8-B3A-014, M8-B3A-024, M8-B3B-004, M8-B3B-013, M8-GESA-005, V11-PR106-001, V11-PREF-001
- **`reopen_defect` (1):** M8-B3A-020
