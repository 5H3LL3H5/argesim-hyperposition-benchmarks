# Reviewer F (Software Architect) -- Pass 2 Independent Verification Review

- **Reviewer Role**: Reviewer F (Software Architect)
- **Review Pass**: Pass 2 (Independent Post-Fix Verification & Regression Audit)
- **Branch / Base Commit**: `rev/m7-reviews-and-release` (`0abdc309b45c080a44cc3f17f577c035aadeddff` + uncommitted M7 Pass-1 repairs)
- **Outputs**:
  - `docs/quality/grand_revision/reviews/pass_2_reviewer_F.md`
  - `docs/quality/grand_revision/findings/m7_pass2_F.csv` (`1` residual P2 finding: `M7-REVF-014`)
- **Pass-2 Verdict**: **CONDITIONAL PASS (Pending Final Commit, `merge_revision_state.py` Re-merge, and 2 Residual `.tex` Path Fixes)**

---

## 1. Executive Summary

All 13 Pass-1 findings raised by Reviewer F (`M7-REVF-001` through `M7-REVF-013`) were independently inspected in source and verified against read-only Python checks:
- **12/13 Pass-1 findings are fully resolved** (`M7-REVF-001`..`M7-REVF-006`, `M7-REVF-008`..`M7-REVF-013`).
- **1/13 Pass-1 finding (`M7-REVF-007`) is resolved in all 5 originally cited chapters** (`ch08`, `ch14`, `ch15`, `ch16`, `ch21`), **but** two residual nonexistent repo paths remain elsewhere in `book/canonical/` (`ch22:379` `tests/test_parallel_scaling.py` flagged by Reviewers C/D as `M7-C-009`/`M7-D-P2-002`, and `ch34:128` `labs/transferatlas/atlas.py`), because the automated `.tex` path-existence guard requested in `M7-REVF-007` (and `didactic_graph` disk-path assertion in `M7-REVF-005`) was not yet added to `tests/test_grand_revision_infra.py`. These residual gaps are captured cleanly in `m7_pass2_F.csv` as `M7-REVF-014` (`P2`).

Read-only verification summary:
- `python3 scripts/build_studienbuch.py --check` -> **PASS**
- `python3 scripts/verify_traceability.py --check-files` -> **PASS** (`38` records across `6` files)
- `python3 scripts/check_ascii.py` -> **PASS** (exit `0`)
- `pruefe_studienbuch_befunde.finding_checks + grand_revision_checks` (via in-memory `PdfReader`, bypassing `checkout_commit` dirty-tree guard) -> **7/7 PASS** (`R90-K-01`, `R90-PDF-01`, `R91-LAB-01`, `V10-FINDINGS-P0`, `V10-FINDINGS-ALL`, `V10-COVERAGE-01`, `V10-LABS-01`)
- `unittest` (`test_studienbuch`, `test_studienbuch_befunde`, `test_print_lab_brent`, `test_labs_contract`, `test_grand_revision_infra`) -> **49/50 PASS** (`test_repo_revision_state_check_passes` failed solely because concurrent `m7_pass2_D.csv:2` has a malformed CSV row and `merge_revision_state.py` has not yet been re-run after Pass-2 fragments arrived)
- `python3 scripts/pruefe_studienbuch_befunde.py --strict` CLI -> exits `2` solely because M7 Pass-1 repairs are still uncommitted in the working tree (`checkout_commit` dirty check)

---

## 2. Per-Finding Verification Table (`M7-REVF-001` .. `M7-REVF-013`)

| Finding ID | Sev | Pass-2 Status | Verification Evidence |
|---|---|---|---|
| `M7-REVF-001` | P0 | **Verified Fixed** | `scripts/run_quality_gates.py:671-759` now runs `--verify-pdf --volume all`, compiles `book/build/build_books.py` into `tempfile.TemporaryDirectory()` (`--output-dir`), and uses `timeout_s=900` (build) / `600` (visual check); `scripts/render_pdf_pages.py:97-190` adds optional `numpy` vectorization for PNG filter 2 and border checks; `build_studienbuch.py --check` confirms `docs/ARGESIM_SOLVER_STUDY.pdf` attachments remain intact. |
| `M7-REVF-002` | P0 | **Verified Fixed** | `labs/core_bachelor/experiments/beispiele/ereignis.py:4,56-65` ports exact `Fraction(xtol)` / `Fraction(mid)` ULP guard; `tests/test_print_lab_brent.py:74-101` (`test_r90_k_01_asymmetric_sub_ulp_brackets`) passes on both unpacked `ereignis.py` and `Laborquellen.zip`; `pruefe_studienbuch_befunde.py` `R90-K-01` passes (`Beide exakten Gegenproben sind erfuellt`). Inspected `labs/core_bachelor/experiments/pruefen.py` (`_resolve_lab_script` handles both unpacked and ZIP paths). |
| `M7-REVF-003` | P0 | **Verified Fixed** | `docs/lehrbuch/gesamtausgabe/rechenlabor/codano/{saite_tfno_messung,messung,messung_kapazitaet}.json` and `labs/codano/experiments/` now carry valid `source_commit=4eaff370e10b...` and `source_script_sha256` (`ffd82fc7ad6d...`, `18675203cf17...`); `scripts/pruefe_studienbuch_befunde.py:255-284` supports both `CODANO` and `CODANO_LAB` with `git_blob` fallback (`test_measurement_sources_supports_codano_lab_fallback` passes); `R91-LAB-01` passes. |
| `M7-REVF-004` | P0 | **Verified Fixed (for Pass-1)** | All 27 P0s and all Pass-1 findings (`m0..m7_pass1`: `213 verified, 1 blocked` `M6-BOOK-004`) are closed; `V10-FINDINGS-P0` and `V10-FINDINGS-ALL` pass against current `findings_db.json`. Re-run of `merge_revision_state.py` required after concurrent Pass-2 CSV fragments (`m7_pass2_{A,C,D,F}.csv`) are finalized. |
| `M7-REVF-005` | P1 | **Verified Fixed (Test Guard Residual)** | `docs/quality/grand_revision/didactic_graph.json` now reports `272/272` `"verified"` across 34 chapters, `34/34` existing `canonical_file` paths, `20/20` existing `linked_labs`, and `142` `linked_exercises`. Residual item: `TestDidacticGraph` in `tests/test_grand_revision_infra.py:389-460` still omits `(ROOT / ch["canonical_file"]).is_file()` disk assertion (tracked in `M7-REVF-014`). |
| `M7-REVF-006` | P1 | **Verified Fixed** | Scan of `book/canonical/band2/*.tex` and `appE_band2_p1_loesungen.tex` confirms `0` remaining `Anhang~B` / `Anhang B` cross-references; `ch11`, `ch12`, `ch14`, `ch15`, and `appE_band2_p1_loesungen.tex` now use `\volref[Anhang~C]{III}{...}`. |
| `M7-REVF-007` | P1 | **Partially Fixed -> Residual `M7-REVF-014`** | All 5 originally listed chapters (`ch08`, `ch14`, `ch15`, `ch16`, `ch21`) were updated to real test/lab paths. However, automated full-tree scan of `book/canonical/` still finds 2 nonexistent paths: `book/canonical/band2/ch22_speicher_parallel_performance.tex:379` (`tests/test_parallel_scaling.py`, also logged in `M7-C-009` / `M7-D-P2-002`) and `book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex:128` (`labs/transferatlas/atlas.py`), because no automated path-existence test was added. |
| `M7-REVF-008` | P1 | **Verified Fixed** | `.github/workflows/studienbuch.yml:107-156` now builds into `$RUNNER_TEMP/studienbuch`, verifies `--verify-pdf --volume all --output-dir /out` inside Docker and `--check --output-dir "$RUNNER_TEMP/studienbuch"` on host, and uploads `${{ runner.temp }}/studienbuch/*` artifacts. |
| `M7-REVF-009` | P2 | **Verified Fixed** | `scripts/pruefe_studienbuch_befunde.py` excludes `docs/quality/grand_revision/gates` from `INPUTS` (`line 54`), validates Band I-III standalone PDFs in `check_volume_pdfs` (`lines 230-252`), and enforces `{"verified", "blocked"}` on `V10-FINDINGS-P0`/`ALL` (`lines 376-407`). New tests in `tests/test_studienbuch_befunde.py` (`test_check_volume_pdfs_verifies_band_pdfs`, `test_checkout_ignores_ephemeral_gate_reports_but_flags_findings`, `test_grand_revision_checks_requires_verified_or_blocked`) pass. |
| `M7-REVF-010` | P2 | **Verified Fixed** | `scripts/run_quality_gates.py:504-541` (`lab_sha256sums_verify`) and `tests/test_labs_contract.py:84-109` verify all `results/SHA256SUMS` digests across all 20 labs at runtime. |
| `M7-REVF-011` | P2 | **Verified Fixed** | `ch11_softwarearchitektur.tex:25` updated to `rattle_circle_step, solve_rattle_pendulum`; `ch13_implizit_jacobi_linear.tex:90` qualified to `labs/core_bachelor/experiments/beispiele/newton.py`; `appC_beweise_vertraege.tex:385-410` aligned with `rhs_vertrag.cpp` (`std::span<const double>`, `AllocGuard`, `linear_decay_rhs`, `check_const_invariance_and_zero_alloc`). |
| `M7-REVF-012` | P2 | **Verified Fixed** | `scripts/build_solver_study.py:3-4` and `docs/lehrbuch/gesamtausgabe/druck/setzen.py:1` carry explicit `[DEPRECATED legacy v9.22 ...]` notices, and `scripts/build_studienbuch.py:444-461,566-592` sources `labs/` first before supplementing non-overlapping historical files. |
| `M7-REVF-013` | P3 | **Verified Fixed** | `pyproject.toml:12` now specifies `dae = ["casadi>=3.6.7,<4", "numpy>=1.26,<3"]`. |

---

## 3. Regression & Release-Readiness Observations

1. **Residual `.tex` Repo Paths & Missing Guard (`M7-REVF-014`, P2)**:
   - `book/canonical/band2/ch22_speicher_parallel_performance.tex:379` cites `tests/test_parallel_scaling.py` (nonexistent; already logged in `M7-C-009` / `M7-D-P2-002`).
   - `book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex:128` cites `python3 labs/transferatlas/atlas.py` (nonexistent; `labs/transferatlas/` has `evaluate.py` and `experiments/{katalog,spektral,...}.py`).
   - `tests/test_grand_revision_infra.py` should assert `canonical_file` existence in `TestDidacticGraph` and validate explicit repo file/dir paths in `book/canonical/**/*.tex`.
2. **Concurrent Pass-2 State & Commit Readiness**:
   - `docs/quality/grand_revision/findings/m7_pass2_D.csv:2` currently fails CSV parsing in `merge_revision_state.py --check --require-synced` (`malformed CSV row`), causing `TestMergeRevisionState.test_repo_revision_state_check_passes` to fail.
   - Before final tag/release, all Pass-2 findings (`M7-A-008`, `M7-C-009`, `M7-D-P2-002`, `M7-REVF-014`) must be fixed, `m7_pass2_D.csv` CSV quoting fixed, `scripts/merge_revision_state.py` executed, all changes committed, and `scripts/pruefe_studienbuch_befunde.py --strict` + Gate 1/5 re-run on the clean commit.

---

## 4. Before-vs-After Quality Assessment (1-10 Scale with Evidence)

| Dimension | Baseline (`f9b70c0`) | Post-Overhaul (Pass 2) | Evidence |
|---|---:|---:|---|
| **Software Architecture** (`dim` 9) | 5 / 10 | **9 / 10** | Clean separation across `models/`, zero-dep core `solvers/` + PEP 562 lazy `sciml`/`control`, 4 `-Wall -Wextra -Werror` C++20 `kernels/`, `nsa_devs/` (7 calendars + conservative/Time Warp PDES), 20 standardized 11-part `labs/`, 5 accepted ADRs (`ADR-001..005`). (-1 pending 2 residual `.tex` path fixes & automated path guard in `M7-REVF-014`.) |
| **Reproducibility** (`dim` 12) | 4 / 10 | **9 / 10** | Deterministic `SOURCE_DATE_EPOCH` XeLaTeX builds (`book/build/build_books.py`), SHA-256-locked `ARGESIM_Buchstand.json`, `Feldpakete.json` (`field_loader.py --verify`), 20x `SHA256SUMS` runtime checks, `38` validated `TraceabilityManifest` records, `R90-K-01`/`R90-PDF-01`/`R91-LAB-01`/`V10-*` checks passing. (-1 pending final commit + re-merge of Pass-2 CSVs + clean Gate 5 report timestamp.) |
| **Gate & CI Readiness** | 4 / 10 | **9 / 10** | 6 hardware-aware gates (`fast`, `numerical`, `laboratory`, `scientific`, `publication`, `extended_research`) with explicit exit codes (`0/1/2/3`), `TemporaryDirectory` staging in Gate 5 avoiding attachment stripping, `studienbuch.yml` building/verifying/uploading `$RUNNER_TEMP/studienbuch`, `reference-suite.yml` green across Python 3.10-3.13. (-1 pending re-merge after `m7_pass2_D.csv` fix and final clean-commit `--strict` run.) |
