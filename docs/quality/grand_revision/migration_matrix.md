# Alt-Neu Migration Matrix (`migration_matrix.md`)

Machine-readable source of truth: `docs/quality/grand_revision/migration_matrix.csv`.

## Coverage Summary (100% Legacy Artifact & H2 Subsection Inventory)

| Legacy Kind | Count | Target Destination | Status |
|---|---:|---|---|
| `gesamtausgabe_chapter` | 23 | `book/canonical/band{1,2,3}/` & `appendices/` | migrated |
| `studienbuch_chapter` | 20 | Consolidated into canonical `book/canonical/` | migrated |
| `legacy_lehrbuch_md` | 13 | Superseded / merged into `book/canonical/`, `README.md`, & `bib_*.bib` | migrated |
| `figure` | 100 | Audited & regenerated via `book/figures/band{1,2,3}/generate_band{1,2,3}_figures.py` (`style.py`) | migrated |
| `argesim_benchmark` | 24 | Verified `argesim_benchmarks/models/` + Band III + App. B | migrated |
| `rechenlabor` | 20 | Unpacked 11-part `labs/<lab_id>/` (incl. `labs/core_bachelor/experiments/beispiele/`) + `field_loader.py` | migrated |
| `legacy_subsection` | 374 | All 374 H2 subsections (`L<start>-L<end>`) mapped 1:1 to verified `\label{...}` with per-row rationale | migrated / merged |
| **Total Rows** | **574** | Full 100% artifact + subsection migration coverage | **complete** |

## Status Breakdown

- `migrated`: 565
- `merged`: 9
- `superseded_with_notice`: 0

## H2 Subsection Distribution Across Canonical Targets (`H2-001`..`H2-374`)

| Target Band / Scope | H2 Count | Canonical Destinations |
|---|---:|---|
| `Appendices` | 81 | `appB` (ARGESIM catalog), `appC` (456 matrix, proofs), `appD` (NO tables), `appE` (solutions), `appF` (compute/bib) |
| `Band I` | 24 | `ch01`..`ch10`, Band I frontmatter |
| `Band I + II` | 43 | `ch04..ch10` paired with `ch11..ch21` |
| `Band II` | 27 | `ch16`..`ch21` (DES, QSS, LIQSS, calendars, PDES, LBM) |
| `Band II + III` | 3 | `ch18`, `ch19`, `ch22` paired with `ch27` (CP2 QSS/calendar) & `ch28` (HPC scaling) |
| `Band III` | 180 | `ch23`..`ch34` (Methodology, C01-C22/CP1/CP2, SciML/NO/UQ, ROM/Kalman, MPC, Synthesis) |
| `Band III + Appendices` | 16 | `ch23..ch34` paired with `appC`, `appD`, `appE` |

## Key Structural Consolidations & M7 Audits

1. **Eliminate 3-way book split**: Unified `lehrbuch_numerische_simulation.md` (12,218 lines, 374 H2 subsections), `gesamtausgabe/kapitel/*.md`, `studienbuch/kapitel/*.tex`, and `docs/lehrbuch/*.md` into one pure-ASCII LaTeX canonical tree (`book/canonical/`).
2. **Exact Chapter 10-18 H2 Remediation (`M7-E-001`)**: Remapped all 159 `H2-143..H2-301` subsections (`Kapitel 10..18`, `L5829-L9900`) from placeholder Band I entries to their genuine Band II (`ch18, ch19, ch22`), Band III (`ch23..ch34`), and Appendix (`appC, appD, appE`) labels with explicit per-row semantic migration rationales in `action`.
3. **Consolidated Figure & Lab Traceability (`M7-B-006`, `M7-G-006`)**: Mapped all 100 legacy `FIG-*` rows 1:1 to `book/figures/band{1,2,3}/generate_band{1,2,3}_figures.py` and the 34 verified `fig_I_01..fig_III_12.{svg,pdf}` assets in `figure_registry_band{1,2,3}.csv`; fixed `LEG-README` -> `README.md` and `LAB-beispiele` -> `labs/core_bachelor/experiments/beispiele/`.
4. **Preserve historical evidence**: Retained `docs/evidence/*`, `daten/*`, and `Feldpakete.json` SHA-256 provenance; every `target_id` in `migration_matrix.csv` is mechanically verified against `\label{...}` in `book/canonical/` or existing `labs/` directories on disk.
