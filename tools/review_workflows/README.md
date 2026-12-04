# ARGESIM v11.0 Persistent Review Workflows (`W01`-`W10`) & Didactic Gates

Pure 7-bit ASCII, zero-extra-dependency (Python `>=3.10`) workflow engine for
the ARGESIM `v11.0` Didactic Excellence, Scientific Depth, and Visual Engineering
Revision (`M8`-`M14`).

## Modules

- `common.py`: 23-field finding schema + `fixed != verified` transition validator
  + evidence-preserving deduplication; 10-field coverage + 15-criterion
  sufficiency validator; 12-field figure registry validator; 15-field
  Leitbeispiel spec validator; `fcntl` serialized heavy lock & single-thread
  env (`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`);
  optional `agy -p --agent ... --sandbox --mode plan --json-schema ...`
  dispatcher.
- `w01_full_chapter_audit.py`: Dynamic discovery of all 34 canonical chapters, 3
  frontmatter files, and 12 appendices; Reviewer `A`/`B`/`C`/`D`/`E`/`G`/`J`/`K`
  unit assignment; exercise-to-`appE_*` alignment and BibTeX citation checks.
- `w02_leitbeispiel_continuity.py`: `LB-01`..`LB-09` canonical spec discovery &
  Band I/II/III chapter-prose continuity matrix (rejecting frontmatter-only
  promises).
- `w03_mathematical_reconstruction.py`: Proof/derivation reconstruction harness
  and `/boost` escalation ledger.
- `w04_algorithm_reconstruction.py`: Blind textbook algorithm bundle extractor
  (strictly excluding `argesim_benchmarks/solvers/**` and `labs/**/impl.*`) +
  isolated `python3 -I -B` test runner.
- `w05_figure_audit.py`: Audits `book/figures/**` and all `114` legacy `.svg`
  files under `docs/lehrbuch/` against `figure_registry.csv`,
  `figure_registry_v11.json`, `migration_matrix.csv`, and traceability manifests.
- `w06_laboratory_audit.py`: Audits all `20` 11-part `labs/*` and
  `labs/_mini_experiments/*` (10-element contracts + `SHA256SUMS` + isolated
  `env -u PYTHONPATH -u PYTHONHOME python3 -I -B` execution).
- `w07_review_fix_reverify.py`: Enforces disjoint file ownership, `git worktree`
  isolation plans, affected test mapping, and independent re-verification.
- `w08_pdf_page_audit.py`: Serialized PDF rendering & page-batch manifest
  generator across Band I, Band II, Band III, and Gesamtausgabe.
- `w09_incremental_main_review.py`: Commit-diff (`git diff --name-status`) impact
  analyzer over `didactic_graph.json`, figures, solvers, labs, and regression
  findings.
- `w10_final_release_acceptance.py`: Orchestrates Gates 1-5, `G-DID-01..08`,
  `ARGESIM_Buchstand.json` SHA-256 verification, findings closure, and
  adversarial signoffs into `release_verdict.json`.
- `run_didactic_gates.py`: Evaluates `G-DID-01`..`G-DID-08` (writes reports
  only when `--write-reports` is specified).

## Quick CLI Examples

```bash
python3 tools/review_workflows/w01_full_chapter_audit.py --dry-run --json
python3 tools/review_workflows/w02_leitbeispiel_continuity.py --dry-run --json
python3 tools/review_workflows/w05_figure_audit.py --dry-run --json
python3 tools/review_workflows/w06_laboratory_audit.py --dry-run --json
python3 tools/review_workflows/w09_incremental_main_review.py --base 97a2016 --head 92256ae --json
python3 tools/review_workflows/run_didactic_gates.py --gate all --dry-run
```
