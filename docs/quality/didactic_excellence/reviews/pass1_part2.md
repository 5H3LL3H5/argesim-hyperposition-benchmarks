# M13 Pass 1 Cold-Start Review Report (Part 2: Reviewers G, H, I, J, K, L)

- **Work Package:** `WP-M13-01-B`
- **Branch & Commit:** `rev/m10-math-didactics` at `09a61cd18425a4c8e3a1f7a72b7472fc561db85c`
- **Workspace Discipline:** Read-only toward all product `.tex`, `.py`, `.bib`, `labs/`, and `findings_db_v11.json` / `progress.json` files. Zero full-book PDF compiles (`max_heavy_tasks=0`) and zero GitHub Actions dispatched.
- **Deliverables Written:**
  - `docs/quality/didactic_excellence/reviews/pass1_part2.json`
  - `docs/quality/didactic_excellence/reviews/pass1_part2.md`
  - `docs/quality/didactic_excellence/findings/m13_pass1_part2_findings.json`

---

## 1. Executive Summary & Disposition Totals

| Metric | Count | Notes |
| :--- | ---: | :--- |
| Total `awaiting_verification` findings audited (Reviewers G..L) | **91** | Across all 10 G..L categories (`55` in the 6 explicitly named prompt categories + `36` in `layout_visual`, `didactic_structure`, `leitbeispiel_continuity`, `reconstruction_gap`) |
| `recommended_verified_local` | **27** | 100% verified locally without full-book PDF compilation |
| `recommended_verified_open_pdf_gate` | **63** | Source/automated checks pass; requires rebuilt 4-book PDF / `W08` inspection |
| `reopen_defect` | **1** | `M8-B3A-013` (broken `\glref{eq:III_3_pdevs_des}` introduced at `ch25:126` by `025fe69`/`f7cef6e`) |
| New Pass 1 findings (`P0`-`P3`) | **3** | `M13-P1-K-001` (`P1`), `M13-P1-J-001` (`P1`), `M13-P1-L-001` (`P2`) |

### Category Breakdown

| Category | Reviewer | Total | Local Verified | Open PDF Gate | Reopen |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `cross_volume_coherence` | Reviewer I/G/K | 2 | 0 | 2 | 0 |
| `didactic_structure` | Reviewer I/G/K | 1 | 0 | 1 | 0 |
| `laboratory_contract` | Reviewer L/C | 3 | 3 | 0 | 0 |
| `language_editorial` | Reviewer K | 14 | 2 | 12 | 0 |
| `layout_visual` | Reviewer G | 2 | 0 | 2 | 0 |
| `leitbeispiel_continuity` | Reviewer I | 23 | 7 | 16 | 0 |
| `literature_integrity` | Reviewer J | 2 | 0 | 2 | 0 |
| `reconstruction_gap` | Reviewer H | 10 | 10 | 0 | 0 |
| `reproducibility_traceability` | Reviewer L | 6 | 5 | 1 | 0 |
| `visual_engineering` | Reviewer G | 28 | 0 | 27 | 1 |

---

## 2. Automated Workflows, Gates, and Test Results

| Check | Command / Scope | Result |
| :--- | :--- | :--- |
| `W01` Full Chapter Audit | `python3 tools/review_workflows/w01_full_chapter_audit.py` | **PASS** (`34` chapters, `3` frontmatter, `12` appendices = `49` units; `142/142` `appE` aligned; `113/113` BibTeX keys) |
| `W02` Leitbeispiel Continuity | `python3 tools/review_workflows/w02_leitbeispiel_continuity.py --require-specs` | **PASS** (`9/9` `LB-01..09` complete, `0` spec errors, `0` gap findings) |
| `W04` Algorithm Reconstruction | `python3 tools/review_workflows/w04_algorithm_reconstruction.py` + `34/34` `reconstruction_result.json` | **PASS** (`34` chapters, `40` algorithm blocks, `34/34` pass `python3 -I -B`, `0` leaks) |
| `W05` Figure Audit | `python3 tools/review_workflows/w05_figure_audit.py --require-v11-registry` | **PASS** (`114/114` legacy SVGs mapped, `0` unmapped; `95/95` valid `figure_registry_v11.json` entries) |
| `W06` Laboratory Audit | `python3 tools/review_workflows/w06_laboratory_audit.py --require-mini-experiments` | **PASS** (`20/20` standard labs + `18/18` mini-experiments `me01..me18`, `errors: []`) |
| Traceability Manifests | `python3 scripts/verify_traceability.py --check-files` | **PASS** (`99` records across `8` files, `0` errors) |
| Strict 7-bit ASCII | `python3 scripts/check_ascii.py` | **PASS** (`2647` files checked, `317` legacy allowlisted) |
| Ruff Lint | `ruff check --no-fix .` | **PASS** (`All checks passed!`) |
| `tests/test_grand_revision_infra.py` | `python3 -m pytest -q tests/test_grand_revision_infra.py` | **PASS** (`29 passed, 83 subtests passed`, `5.74s`) |
| `tests/test_labs_contract.py` | `python3 -m pytest -q tests/test_labs_contract.py` | **PASS** (`10 passed, 56 subtests passed`, `27.95s`) |
| `tests/test_studienbuch_befunde.py` | `python3 -m pytest -q tests/test_studienbuch_befunde.py` | **PASS** (`13 passed, 10 subtests passed`, `0.16s`) |
| `tests/test_v11_workflows_and_state.py` | `python3 -m pytest -q tests/test_v11_workflows_and_state.py` | **PASS** (`18 passed`, `8.69s`) |
| **Combined Pytest Totals** | All 4 assigned suites | **PASS** (`70 passed, 149 subtests passed`) |

---

## 3. Independent Specialist Reviews (Reviewers G..L)

### Reviewer G - Visual Engineering (`PASS_LOCAL_OPEN_W08_WITH_ONE_REOPEN`)
- **Categories:** `visual_engineering`, `layout_visual`
- **Findings Audited:** `30` (Local: `0`, Open PDF Gate: `29`, Reopen: `1`)
- **Assessment:** Audited all 28 visual_engineering and 2 layout_visual findings alongside W05, figure_registry_v11.json (95/95), legacy_svg_audit.json (114/114), all 51 *_v11.svg files, preamble.tex dark-box link styling, and gesamtausgabe.tex. All 95 registered figures (9 map + 35 v10 + 51 v11) exist as PDFs on disk and are embedded in book/canonical/** with 0 duplicate fig: labels. All 51 *_v11.svg files use #1D3240 ink (0 #000000 occurrences), 0 duplicate XML IDs, and >=16px <text> elements (earlier 11.2px regex hits are inside <defs> mathtext glyph subpaths, not <text> nodes). All 7 dark-header tcolorbox environments (leitfrage, argedefinitionboxinner, argesatzboxinner, fehlerquelle, argerechenbeispielinner, laborbox, uebungsblock) scope white linkcolor/citecolor/urlcolor in preamble.tex, and gesamtausgabe.tex places \cleardoublepage before all 4 \part dividers. Defect found: M8-B3A-013 is reopened because 025fe69/f7cef6e integrated fig_III_03_des_microsteps_waitfor_v11.pdf at ch25:126 with an undefined equation reference \glref{eq:III_3_pdevs_des} (logged as M13-P1-K-001). All remaining 29 findings await W08 4-book PDF rebuild and reading-size visual inspection (G-DID-08).

### Reviewer H - Bachelor Student Reconstruction (`PASS_LOCAL`)
- **Categories:** `reconstruction_gap`
- **Findings Audited:** `10` (Local: `10`, Open PDF Gate: `0`, Reopen: `0`)
- **Assessment:** Audited all 10 reconstruction_gap findings, W04 (34/34 chapters, 40 algorithmus blocks), all 34 blind reconstruction directories under docs/quality/didactic_excellence/algorithm_reconstruction/I_1..III_12, and all 18 mini-experiments me01..me18. All 34 reconstruction modules include algorithm_spec.md, prerequisites.md, bundle_manifest.json, reconstructed_impl.py, test_reconstruction.py, and reconstruction_result.json with status='pass', execution.status='pass' in python3 -I -B, and isolation_violations=[]. Verified commit 36be20a closed the 5 documented textbook specification gaps in ch04:314 (Hessenberg-QR for d>2), ch15:84 (symbolic ZOH observer/controller matrices), ch22:212 (HostTopology/ScalingMetrics), ch27:104 (external 24-mode POD-Hankel weights), and ch31:116-119 (k_cut parameterization). Spot-checked me01_euler_energy_growth and me18_mpc_receding_horizon contracts: mathematical models, exact rational oracles, typical errors, and German solution guidance are self-contained and Bachelor-accessible.

### Reviewer I - Leitbeispiel Continuity (`PASS_LOCAL_OPEN_W08`)
- **Categories:** `leitbeispiel_continuity`, `cross_volume_coherence`, `didactic_structure`
- **Findings Audited:** `26` (Local: `7`, Open PDF Gate: `19`, Reopen: `0`)
- **Assessment:** Audited all 23 leitbeispiel_continuity, 2 cross_volume_coherence (M8-GESA-001, M8-GESA-004), and 1 didactic_structure (M8-GESA-005) findings alongside W02 (--require-specs) and the 9 canonical LB-01..LB-09 JSON specifications. W02 passes 9/9 threads across Band I-III with 0 spec_errors and 0 gap_findings. LB-05 (C13 Crane) is substantively anchored across ch02, ch04, ch08, ch09, ch11, ch14, ch15, ch17, ch32 (with Steuerbarkeit + PBH), and ch33; ch19:132 fixes the floor((1-1)/2) parent-index formula; all 34/34 chapters place \begin{leitfrage} before \section. All 9 LB-01..LB-09 JSON files (19-20 fields) and 9 fig_LB_*_map.pdf learning maps exist and are embedded. Seven non-GESA findings whose acceptance depends solely on W02/W01/W03 source checks are recommended_verified_local; the 19 findings requiring rebuilt PDF inspection (M8-GESA-001, M8-GESA-004, M8-GESA-005, M8-GESA-008..019, and M8-B1B-001/002, M8-B2A-001/002) remain recommended_verified_open_pdf_gate.

### Reviewer J - Literature and Research Integrity (`PASS_PRIOR_FIXES_ONE_NEW_P1_FOUND`)
- **Categories:** `literature_integrity`
- **Findings Audited:** `2` (Local: `0`, Open PDF Gate: `2`, Reopen: `0`)
- **Assessment:** Audited M8-B3B-008 (P0) and M8-B3B-009 (P1), all 3 bibliography files (bib_core.bib, bib_band2.bib, bib_band3.bib), and appF_literatur_und_rechenstand.tex. Verified 113/113 unique BibTeX keys are defined and cited (0 missing, 0 unused, 0 duplicates), and 0 occurrences of 'KDD 2027' remain anywhere in the repository. Confirmed all 11 sub-items of M8-B3B-008 and M8-B3B-009 are accurately fixed in bib_band3.bib, bib_core.bib, ch29:124 (kovachki2023neuralop), ch31:136 (solver-defined affine feasible sets / retraction), and appF:96-106 (preprint vs peer-reviewed separation). Both M8-B3B-008 and M8-B3B-009 remain recommended_verified_open_pdf_gate pending rebuilt BibTeX output in PDFs. Independent primary-DOI audit of bib_band2.bib uncovered a new P1 defect (M13-P1-J-001): jammer2022cp2 (bib_band2.bib:140-148), jammer2023cp2mpi (bib_band2.bib:150-157), and jammer2022cp2rope (bib_band3.bib:42-50) misstate authors ('Tim'/'Dominik Jammer', 'Thorsten Pawletta' instead of 'David Jammer', 'Sven Pawletta') and alter titles/pages relative to primary SNE DOIs 10.11128/sne.32.bncp2.10625 and 10.11128/sne.33.bncp2.10646.

### Reviewer K - Language and Editorial Quality (`PASS_MOST_LOCAL_CHECKS_ONE_NEW_P1_FOUND`)
- **Categories:** `language_editorial`
- **Findings Audited:** `14` (Local: `2`, Open PDF Gate: `12`, Reopen: `0`)
- **Assessment:** Audited all 14 language_editorial findings, all 6 appE_band{1,2,3}*.tex files (142/142 exercises & solutions, 34 \kapitelbez headings), book/masters/*.tex (incl. appF inclusion in band3_anwendungen.tex), preamble.tex, and all canonical .tex sources. Confirmed 0 straight double quotes inside \texttt{...} across all canonical and master .tex files, 0 internal ticket IDs outside TeX comments, 0 ASCII umlaut transliterations in listing captions, 0 remaining ch06/ch10 lexical errors (M8-B1B-017), clean ch18 short running title (M8-B2B-008), clean ch28/ch30 prose (M8-B3A-019, V11-CLOUD-007), and complete appA symbol table (M8-B1B-018). M8-B1B-018 and V11-CLOUD-007 are recommended_verified_local; the 12 PDF-rendering findings await W08 visual/pdftotext verification. Independent macro-aware cross-reference scan across all 1,565 canonical labels uncovered 1 unresolved target (logged as P1 M13-P1-K-001): ch25:126 calls \glref{eq:III_3_pdevs_des} in the caption of fig:III_03_des_v11, which is undefined in book/canonical/**.

### Reviewer L - Reproducibility and Traceability (`PASS_LOCAL_OPEN_M8_B3A_022_AND_NEW_P2_FOUND`)
- **Categories:** `laboratory_contract`, `reproducibility_traceability`
- **Findings Audited:** `9` (Local: `8`, Open PDF Gate: `1`, Reopen: `0`)
- **Assessment:** Audited all 3 laboratory_contract and 6 reproducibility_traceability findings alongside W06 (20/20 standard labs + 18/18 mini-experiments), labs/_shared/field_loader.py, labs/_shared/lab_runtime.py, scripts/run_quality_gates.py, verify_traceability.py (99/99 across 8 files), check_ascii.py (2647 files, 317 allowlisted), ruff check --no-fix ., and 4 pytest suites (70 passed, 149 subtests). Confirmed all repo-relative file paths cited in book/canonical/** exist on disk (0 missing), all 18/18 mini-experiments are cross-linked in canonical chapters, ch30:453 and appD:86,224 reconcile break-even counts (334, 4180) and RNO accuracy gate against m4_sciml_operator_study.json, and appE_loesungen.tex enforces \PackageError on missing solution files (142/142 paired). Eight of nine findings are recommended_verified_local; M8-B3A-022 remains recommended_verified_open_pdf_gate pending W08 inspection of appB page 142 in Band III and Gesamtausgabe PDFs. Logged new P2 finding M13-P1-L-001: 8 related_equation entries in figure_registry_v11.json reference non-existent LaTeX equation labels.

---

## 4. New Pass 1 Findings (`m13_pass1_part2_findings.json`)

| Finding ID | Severity | Category | Location | Summary |
| :--- | :--- | :--- | :--- | :--- |
| `M13-P1-K-001` | `P1` | `language_editorial` | `book/canonical/band3/ch25_argesim_hybride_des_systeme.tex:126` | Unresolved `\glref{eq:III_3_pdevs_des}` inside `fig:III_03_des_v11` caption (`Gl. (??)` on compile). |
| `M13-P1-J-001` | `P1` | `literature_integrity` | `book/canonical/bib_band2.bib:140-157`, `bib_band3.bib:42-50` | `jammer2022cp2`, `jammer2022cp2rope`, `jammer2023cp2mpi` misstate authors (`David Jammer`, `Sven Pawletta`) and alter SNE titles/pages vs primary DOIs `10.11128/sne.32.bncp2.10625` & `10.11128/sne.33.bncp2.10646`. |
| `M13-P1-L-001` | `P2` | `reproducibility_traceability` | `docs/quality/didactic_excellence/figure_audit/figure_registry_v11.json` | 8 `related_equation` targets (`eq:I_7_stab_funktion`, `eq:II_3_newton`, `eq:II_7_hysteresis`, `eq:II_9_heap_complexity`, `eq:III_3_pdevs_des`, `eq:III_6_karp_flatt`, `eq:III_7_sindy`, `eq:III_10_kalman_joseph`) do not exist in `book/canonical/**`. |

---

## 5. Finding Classification Lists (91 Audited IDs)

### `recommended_verified_local` (27)
`M8-B1A-002`, `M8-B1A-004`, `M8-B1A-008`, `M8-B1A-012`, `M8-B1B-010`, `M8-B1B-013`, `M8-B1B-018`, `M8-B2A-004`, `M8-B2A-005`, `M8-B2A-007`, `M8-B2A-015`, `M8-B2B-002`, `M8-B2B-009`, `M8-B2B-013`, `M8-B3A-002`, `M8-B3B-003`, `M8-B3B-005`, `V11-CLOUD-004`, `V11-CLOUD-007`, `V11-CLOUD-008`, `V11-CLOUD-013`, `V11-CLOUD-019`, `V11-CLOUD-021`, `V11-CLOUD-022`, `V11-CLOUD-023`, `V11-CLOUD-025`, `V11-CLOUD-027`

### `recommended_verified_open_pdf_gate` (63)
`M8-B1A-003`, `M8-B1A-005`, `M8-B1A-006`, `M8-B1A-010`, `M8-B1A-013`, `M8-B1A-015`, `M8-B1B-001`, `M8-B1B-002`, `M8-B1B-003`, `M8-B1B-004`, `M8-B1B-005`, `M8-B1B-006`, `M8-B1B-007`, `M8-B1B-015`, `M8-B1B-016`, `M8-B1B-017`, `M8-B2A-001`, `M8-B2A-002`, `M8-B2A-008`, `M8-B2A-009`, `M8-B2A-010`, `M8-B2A-011`, `M8-B2A-012`, `M8-B2A-016`, `M8-B2B-003`, `M8-B2B-006`, `M8-B2B-008`, `M8-B2B-010`, `M8-B2B-011`, `M8-B2B-014`, `M8-B2B-016`, `M8-B2B-019`, `M8-B3A-001`, `M8-B3A-003`, `M8-B3A-006`, `M8-B3A-009`, `M8-B3A-019`, `M8-B3A-021`, `M8-B3A-022`, `M8-B3B-008`, `M8-B3B-009`, `M8-B3B-010`, `M8-B3B-011`, `M8-B3B-014`, `M8-GESA-001`, `M8-GESA-002`, `M8-GESA-003`, `M8-GESA-004`, `M8-GESA-005`, `M8-GESA-006`, `M8-GESA-007`, `M8-GESA-008`, `M8-GESA-009`, `M8-GESA-010`, `M8-GESA-011`, `M8-GESA-012`, `M8-GESA-013`, `M8-GESA-014`, `M8-GESA-015`, `M8-GESA-016`, `M8-GESA-017`, `M8-GESA-018`, `M8-GESA-019`

### `reopen_defect` (1)
`M8-B3A-013`

