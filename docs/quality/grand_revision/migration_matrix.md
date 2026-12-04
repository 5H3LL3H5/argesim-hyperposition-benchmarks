# Alt-Neu Migration Matrix (`migration_matrix.md`)

Machine-readable source of truth: `docs/quality/grand_revision/migration_matrix.csv`.

## Coverage Summary (100% Legacy Artifact & H2 Subsection Inventory)

| Legacy Kind | Count | Target Destination | Status |
|---|---:|---|---|
| `gesamtausgabe_chapter` | 23 | `book/canonical/band{1,2,3}/` & `appendices/` | migrated |
| `studienbuch_chapter` | 20 | Consolidated into canonical `book/canonical/` | migrated |
| `legacy_lehrbuch_md` | 13 | Superseded / merged into `book/canonical/` & `bib_*.bib` | migrated |
| `figure` | 100 | Audited & regenerated via `book/figures/style.py` | migrated |
| `argesim_benchmark` | 24 | Verified `argesim_benchmarks/models/` + Band III + App. B | migrated |
| `rechenlabor` | 20 | Unpacked 11-part `labs/<lab_id>/` + `field_loader.py` | migrated |
| `legacy_subsection` | 374 | All 374 H2 subsections (`L<start>-L<end>`) mapped to verified `\label{...}` | migrated / merged / superseded_with_notice |
| **Total Rows** | **574** | Full 100% artifact + subsection migration coverage | **complete** |

## Status Breakdown

- `migrated`: 565
- `merged`: 9
- `superseded_with_notice`: 0

## Key Structural Consolidations & Superseded Notices

1. **Eliminate 3-way book split**: Unified `lehrbuch_numerische_simulation.md` (12,218 lines, 374 H2 subsections), `gesamtausgabe/kapitel/*.md`, `studienbuch/kapitel/*.tex`, and `docs/lehrbuch/*.md` into one pure-ASCII LaTeX canonical tree (`book/canonical/`).
2. **Split monolith chapters `09.md` (1,676 lines, 47 H2s) and `16.md` (1,346 lines, 45 H2s)**: Separated foundational theory (Band I), solver/HPC engineering (Band II), and SciML/CP2 benchmark studies (Band III).
3. **Correct historical defects (`superseded_with_notice`)**: Replaced misplaced heating-rod exercise in Ch. 16 (`M0-P3-007`) with domain CP2 exercises; added explicit `O(N^3)` fix notice for historical `mLIQSS` timeouts (`M0-P3-002`, `M2-SOL-002`); resolved stale pass counts in Appendix B (`M0-P3-004`).
4. **Preserve historical evidence**: Retained `docs/evidence/*`, `daten/*`, and `Feldpakete.json` SHA-256 provenance; every `target_id` in `migration_matrix.csv` is mechanically verified against `\label{...}` in `book/canonical/`.
