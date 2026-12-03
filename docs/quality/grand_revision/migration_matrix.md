# Alt-Neu Migration Matrix (`migration_matrix.md`)

Machine-readable source of truth: `docs/quality/grand_revision/migration_matrix.csv`.

## Coverage Summary (100% Legacy Inventory)

| Legacy Kind | Count | Target Destination | Status |
|---|---:|---|---|
| `gesamtausgabe_chapter` | 23 | `book/canonical/band{1,2,3}/` & `appendices/` | planned |
| `studienbuch_chapter` | 20 | Consolidated into canonical `book/canonical/` & retired | planned |
| `legacy_lehrbuch_md` | 13 | Superseded / merged into `book/canonical/` & `bib_*.bib` | planned |
| `figure` | 100 | Audited & regenerated via `book/figures/style.py` | planned |
| `argesim_benchmark` | 24 | Verified models in `argesim_benchmarks/models/` + Band III + App. B | planned |
| `rechenlabor` | 20 | Unpacked & standardized 11-part `labs/<lab_id>/` (19 lab dirs + `beispiele/`) | planned |
| **Total Rows** | **200** | Full 100% migration coverage | **planned** |

## Key Structural Consolidations

1. **Eliminate 3-way book split**: Unify `lehrbuch_numerische_simulation.md`, `gesamtausgabe/kapitel/*.md`, `studienbuch/kapitel/*.tex`, and `docs/lehrbuch/*.md` into one pure-ASCII LaTeX canonical tree (`book/canonical/`).
2. **Split monolith chapters `09.md` (1,676 lines) and `16.md` (1,346 lines)**: Separate foundational theory (Band I), solver/HPC engineering (Band II), and SciML/CP2 benchmark studies (Band III).
3. **Unpack `Laborquellen.zip` (933 entries)**: Migrate all 15 zipped sub-labs + 12 tree dirs (19 unique lab units) + 27 `beispiele/` scripts into inspectable, linted, tested 11-part `labs/<lab_id>/` directories backed by `labs/_shared/field_loader.py`.
4. **Preserve historical evidence**: Retain `docs/evidence/*`, `daten/*`, and `Feldpakete.json` SHA-256 provenance; tag any numbers changed by solver fixes with `superseded_by`.
