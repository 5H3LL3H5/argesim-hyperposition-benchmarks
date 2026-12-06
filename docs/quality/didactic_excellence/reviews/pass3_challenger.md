# ARGESIM v11.0 Pass 3+ Independent Adversarial Challenger Report

- **Role:** `WP-M13-03-CHALLENGER` (cold-start Pass 3+ adversarial challenger & critic)
- **Repository / Branch / HEAD:** `/home/lstenzel/teamwork_projects/argesim_hyperposition_benchmarks` | `rev/m10-math-didactics` | `ca4af1f4eb02eddddeb008e437aa03d4a973a9b6`
- **PDF Compile Policy:** `max_heavy_tasks=0` (zero full-book PDF builds, zero GitHub Actions triggered)
- **Workspace Discipline:** Strictly read-only toward all product, test, lab, and state files; wrote only `pass3_challenger.md` and `pass3_challenger.json` in strict 7-bit ASCII.
- **Verdict:** **`PASS3_CHALLENGE_PASS_OPEN_PDF_GATE`** (`"status": "pass"`)

---

## 1. Executive Conclusion

Independent cold-start verification at HEAD `ca4af1f4` found **zero non-PDF defects** anywhere in the repository:
- All **16 non-PDF pytest suites** passed (`188 passed, 192 subtests passed, 0 failed`).
- All **7 source/didactic gates** (`G-DID-01..07`) passed, along with `project_control.py validate-dag` (`31` WPs, `57` edges, `0` errors), `project_control.py check-drift` (`clean`, `drift_count=0`), `check_ascii.py` (`2653` files), `verify_traceability.py` (`102` records across `8` files), `merge_revision_state.py --check`, and `ruff check --no-fix .`.
- All **cross-module invariants**, **negative checks**, **`98/98` figure PDFs/SVGs**, **`114/114` legacy SVGs**, **`34/34` blind `W04` reconstructions**, **`20/20` standard labs + `18/18` mini-experiments**, **`7/7` `W03` reconstructions**, and **`9/9` `W02` Leitbeispiele** passed live isolated checks.
- Adversarial falsification of `ch28` HPC numbers against `fig_III_06a/b/c`, `fig_III_06`, `m3_perf_scaling_study.json`, and `Skalierung_Messdaten.zip` found **zero arithmetic or data contradictions**.
- `findings_db_v11.json` has `167` total findings (`84` `verified`, `83` `awaiting_verification`, **`0` `confirmed`**, **`0` `discovered`**).

The **only remaining M13/M14 blockers** are:
1. Full 4-book Docker XeLaTeX PDF rebuild (`ARGESIM_Band_I_Grundlagen.pdf`, `ARGESIM_Band_II_Solvertechnik.pdf`, `ARGESIM_Band_III_Anwendungen.pdf`, `ARGESIM_SOLVER_STUDY.pdf` / `gesamtausgabe`),
2. `W08` reading-size PDF visual + `pdftotext` inspection (`G-DID-08`) and `W07` transition of the `83` PDF-dependent `awaiting_verification` findings, and
3. Offline lab ZIP packaging (`scripts/build_studienbuch.py` including `labs/_mini_experiments/` and `--check` lock) plus PR #106 remote branch sync/thread resolution (`V11-PR106-001`).

---

## 2. Cross-Module Invariants & Negative Checks

| Probe | Scope | Outcome | Evidence |
| :--- | :--- | :--- | :--- |
| Cross-references & `\texttt{"..."}` | `54` canonical + `4` master `.tex` (`1,573` labels) | **PASS (`0` errors)** | `0` unresolved targets across all `\glref`, `\abbref`, `\tabref`, `\kapref`, `\abschnref`, `\defref`, `\satzref`, `\bspref`, `\algref`, `\aufgref`, `\loesungsverweis`, `\anhangref`, `\ref`, `\eqref`, `\pageref`, `\autoref`; `0` straight double quotes inside `\texttt{...}`; `0` missing `\bookfigure` files. (`app:E` appears once per compiled volume PDF.) |
| Forbidden strings audit | `book/`, `findings/`, `figure_audit/` | **PASS (`0` defects)** | `0` occurrences of `KDD 2027` / `KDD~2027`, `Jammer, Tim`, or `Jammer, Dominik` in `book/` and `figure_audit/`. `Pawletta, Thorsten` in `bib_band2.bib:163` occurs solely in the authentic 2007 CP2 definition `@misc{breitenecker2007cp2}`, while `jammer2022cp2` (`10.11128/sne.32.bncp2.10625`) and `jammer2023cp2mpi` (`10.11128/sne.33.bncp2.10646`) credit `Jammer, David`, `Junglas, Peter`, `Pawletta, Sven` (`jammer2022cp2rope` removed). Historical mentions in `findings_db_v11.json` and `m13_pass1_part2_findings.json` belong strictly to `M8-B3B-008` and `M13-P1-J-001` evidence logs. |
| Figure registry & SVGs | `figure_registry_v11.json`, `book/figures/`, `legacy_svg_audit.json` | **PASS (`98/98`, `114/114`)** | `98/98` registered figures (`9` maps, `35` v10, `54` v11) have both `.pdf` and `.svg` on disk, are embedded in `book/canonical/**`, and resolve `100%` of `related_equation` and `book_location` targets (`0` errors). All `114/114` legacy SVGs mapped (`0` unmapped). All `54` `*_v11.svg` files pass hygiene (`0` `#000000`, `0` duplicate XML IDs, `0` `<text>` font sizes `< 16`). |
| `W01` Chapter & Citation Audit | `w01_full_chapter_audit.py --dry-run` | **PASS** | `49` units (`34` chapters, `3` frontmatter, `12` appendices); `142/142` exercises aligned in `appE`; `112/112` BibTeX keys defined and cited (`0` missing). |
| `W02` Leitbeispiel Continuity | `w02_leitbeispiel_continuity.py --require-specs` | **PASS (`9/9`)** | `9/9` complete threads (`LB-01..LB-09`), `0` spec errors. |
| `W03` Mathematical Reconstruction | `w03_mathematical_reconstruction.py` | **PASS (`7/7`)** | `7/7` reconstructions loaded (`PROOF-01..07`), `0` pending, `0` validation errors. |
| `W04` Blind Algorithm Isolation | `34/34` `algorithm_reconstruction/*` live | **PASS (`34/34`)** | `verify_blind_bundle_isolation` returned `0` leaks on all `34` directories; all `34/34` `test_reconstruction.py` executed live via `python3 -I -B` and passed (`0` failures). |
| `W06` Laboratories & Mini-Experiments | `w06_laboratory_audit.py --require-mini-experiments` | **PASS (`20/20` + `18/18`)** | All `20/20` standard labs and `18/18` mini-experiments (`labs/_mini_experiments/`) passed live isolated `python3 -I -B` execution and SHA256SUMS checks (`0` errors). |

---

## 3. Core Numerical, Scientific & Infrastructure Test Suites

### 3.1 Python 3.14.7 (`14` suites: `173 passed, 192 subtests passed in 61.29s`)
- `tests/test_pr106_codex_energy.py`
- `tests/test_argesim_c19.py`
- `tests/test_argesim_c07.py`
- `tests/test_argesim_c12.py`
- `tests/test_argesim_c21.py`
- `tests/test_qss_calendar_regressions.py`
- `tests/test_qss_pdes_calendar.py`
- `tests/test_labs_contract.py`
- `tests/test_grand_revision_infra.py`
- `tests/test_v11_workflows_and_state.py`
- `tests/test_project_control.py`
- `tests/test_resource_controller.py`
- `tests/test_agy_workflow_integration.py`
- `tests/test_studienbuch_befunde.py`

### 3.2 `ops-venv312` Python 3.12.12 (`2` suites: `15 passed in 8.59s`)
- `tests/test_sciml_operators.py` (`10` passed)
- `tests/test_cp2_operators.py` (`5` passed)

### 3.3 Gates & Project Control
- `tools/review_workflows/run_didactic_gates.py --gate all`: **`G-DID-01..07` PASS**; `G-DID-08` `FAIL` solely because no `*pdf*.json` `W08` inspection report exists yet (`w08.missing_pdfs=[]`).
- `tools/review_workflows/project_control.py validate-dag`: **PASS** (`31` WPs, `57` edges, `0` errors).
- `tools/review_workflows/project_control.py check-drift`: **PASS** (`status=clean`, `drift_count=0`).
- `scripts/check_ascii.py`: **PASS** (`2653` files checked, `317` legacy allowlisted).
- `scripts/verify_traceability.py --check-files`: **PASS** (`102` records across `8` files, `0` errors).
- `scripts/merge_revision_state.py --check`: **PASS** (`findings=22 coverage=5 traceability=8 figures=7`).
- `ruff check --no-fix .`: **PASS** (`All checks passed!`).
- `scripts/build_studienbuch.py --check`: exit `1` (`Textbook sources, PDFs or labs changed` -- expected until M13/M14 PDF rebuild & offline ZIP lock).

---

## 4. Adversarial `ch28` HPC Falsification & `findings_db_v11.json` Audit

### 4.1 `ch28` HPC Numbers vs `fig_III_06a/b/c`, `fig_III_06`, `m3_perf_scaling_study.json`, and `Skalierung_Messdaten.zip`
- **Local `m3_perf_scaling_study.json` parity (`ch28:58-63, 108-129, 218, 231-236` & `fig_III_06a`, `fig_III_06`):**
  - `CP1-B` Thread `p=2`: `T1 = 0.03119 s -> T2 = 0.51750 s`, `S2 = 0.0603`, `E2 = 3.01%`, `f_e(2) = 32.18` (exact match across `ch28`, `fig_III_06a`, and JSON).
  - `CP2` Strong Process: `T1 = 0.02974 s -> T2 = 0.02504 s` (`S2 = 1.188`, `E2 = 59.4%`, `f_e(2) = 0.684`) `-> T4 = 0.02386 s` (`S4 = 1.246`, `E4 = 31.2%`, `f_e(4) = 0.736`).
  - `CP2` Strong Thread: `T1 = 0.02978 s -> T2 = 0.05497 s` (`S2 = 0.542`, `f_e = 2.692`) `-> T4 = 0.04374 s` (`S4 = 0.681`, `f_e = 1.625`).
  - `CP2` Weak Process: `T1 = 0.01565 s -> T2 = 0.02780 s` (`Ew = 56.3%`, `Sw = 1.126`) `-> T4 = 0.05040 s` (`Ew = 31.1%`, `Sw = 1.242`).
  - 1D Diffusion (`N=20, t_end=0.25`): `rk45` (`3` steps, `19` RHS, `0.821 ms`, `2.30e-4`), `qss3` (`0` accepted steps, `20` RHS, `2.35 ms`, `2.19e-4`), `qss2` (`78` steps, `237` RHS, `14.69 ms`), `qss1` (`1,536` steps, `769` RHS, `28.03 ms`), `liqss1` (`62,896` RHS, `1,438.8 ms`), `liqss2` (`12,995` RHS, `470.3 ms`).
  - PDES 8-LP (`133,472` committed, checksum `520233620`): `seq = 7.562 s`, `CMB = 8.987 s` (`S = 0.841`, `640` null msgs), `TW-agg = 10.335 s` (`S = 0.732`), `TW-lazy = 10.820 s` (`S = 0.699`).
  - LBM D2Q9 (`65^2, 400` steps): AoS `18.10 MLUPS` (`0.09339 s`) vs SoA `18.42 MLUPS` (`0.09177 s`, `1.018x`, `mass_rel_err = 3.524e-4`).
- **Cluster D2Q9-MPI (`257^2, 350,000` ticks) & Rank-0 Poisson IPC (`ch28:71-74, 139-156` & `fig_III_06b`, `fig_III_06c`):**
  - Raw `Skalierung_Messdaten.zip` (`mpi/log-1.json` `kernel_s = 49.389259181 s`, `mpi/log-8.json` `kernel_s = 19.346224866 s`) yields `S8 = 2.55291 -> 2.553`, `E8 = 31.9%`, `f_e(8) = 30.48%` (`2x4` tiles, `6,140 Pop./Takt * 8 Byte * 350,000 = 17.192 GB`) vs `1x8` row strips (`10,766 Pop./Takt * 8 * 350,000 = 30.145 GB`, `+75%` halo / `-43%` tile reduction).
  - Rank-0 Poisson IPC: `16 * (65025 - 8160) * 55 = 50.04 MB` (QSS3) and `16 * (65025 - 8192) * 84 = 76.38 MB` (QSS4).
  - Two non-blocking editorial observations (no error): (a) `ch28:74` reports exact C19R Time Warp counts (`726,381 / 791,673 -> q_eff = 8.25%`), while `bsp:III_6_rollback` (`ch28:153`) and `fig_III_06c` use rounded didactic counts (`726,000 / 792,000 -> q_eff = 8.33%`) with matching `S8 = 0.052`; (b) `fig_III_06a/b/c` box headers cite Gesamtausgabe numbering (`Gl. 28.1, Bsp. 28.1..28.3`).

### 4.2 `findings_db_v11.json` Audit
- Total findings: **`167`** (`84` `verified`, `83` `awaiting_verification`, **`0` `confirmed`**, **`0` `discovered`**).
- All Pass 1 reopened/new source findings (`M8-B3A-013`, `M8-B3A-020`, `M13-P1-K-001`, `M13-P1-J-001`, `M13-P1-L-001`) have been resolved in source and now await only the M13 PDF rebuild / `W08` / `W07` verification cycle. Zero non-PDF defects remain.
