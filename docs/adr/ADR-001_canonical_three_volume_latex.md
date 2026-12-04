# ADR-001: Canonical Three-Volume LaTeX Book Architecture

- **Status**: Accepted
- **Date**: 2026-12-03
- **Milestone**: M2 (Architectures & Decisions) -> Enforced in M1, M5, M6
- **Related Findings**: `M0-SRC-001`, `M0-SRC-002`, `M0-SRC-004`, `M0-SRC-010`, `M0-SRC-013`

## Context

At baseline commit `f9b70c0`, the book manuscript suffered from a three-way split across:
1. `docs/lehrbuch/gesamtausgabe/lehrbuch_numerische_simulation.md` (12,218 lines compiled via Pandoc and positional patches in `druck/setzen.py`),
2. `docs/lehrbuch/gesamtausgabe/kapitel/*.md` (23 standalone chapter files out of sync with the monolithic manuscript),
3. `docs/lehrbuch/studienbuch/kapitel/*.tex` + `kurs.tex` (legacy 17-chapter LaTeX edition) and `docs/lehrbuch/*.md` (13 older stubs).

In addition, `druck/setzen.py` hardcoded positional table indices, exact figure counts, and regex HTML/math rewrites, while raw UTF-8 files conflicted with the repository's 7-bit ASCII rule (`/home/lstenzel/AGENTS.md`).

## Decision

Establish a **single canonical pure-LaTeX source tree** under `book/` that compiles directly via `xelatex` inside the versioned Docker toolchain (`docker/book-toolchain.Dockerfile`, image `argesim-book-toolchain:trixie`):

1. **Shared Core**: `book/canonical/preamble.tex`, `notation.tex` (`notation_core.tex`, `notation_band2.tex`, `notation_band3.tex`), and verified BibTeX databases (`bib_core.bib`, `bib_band2.bib`, `bib_band3.bib`, marking preprints explicitly).
2. **Three-Volume + Gesamtausgabe Masters** (`book/masters/`):
   - `band1_grundlagen.tex` -> `docs/ARGESIM_Band_I_Grundlagen.pdf` (`I.1`..`I.10`)
   - `band2_solvertechnik.tex` -> `docs/ARGESIM_Band_II_Solvertechnik.pdf` (`II.1`..`II.12`)
   - `band3_anwendungen.tex` -> `docs/ARGESIM_Band_III_Anwendungen.pdf` (`III.1`..`III.12`)
   - `gesamtausgabe.tex` -> `docs/ARGESIM_SOLVER_STUDY.pdf` (canonical full edition with Appendices A-F)
3. **ASCII-to-NFC German PDF Contract**:
   - All `.tex` and `.bib` files under `book/` are strictly 7-bit ASCII using standard TeX umlaut macros (`\"a`, `\"o`, `\"u`, `\"A`, `\"O`, `\"U`, `{\ss}`), never raw UTF-8 bytes and never inside code listings (`Verbatim`/`lstlisting`/`\texttt`).
   - Gate 5 (`publication`) verifies zero `Missing character` / undefined-reference XeLaTeX warnings, NFC-normalized German text extraction via `pymupdf`/`pdftotext`, zero leaked TeX escapes, and visual page rasterization (`pdftoppm`).
4. **Unified Figure Pipeline**: `book/figures/style.py` enforces an Okabe-Ito colorblind-safe palette, deterministic metadata, German decimal commas, explicit units, and `figure_registry*.csv` links.

## Consequences

- Eliminates all Markdown/Pandoc drift and positional `setzen.py` hacks at M5/M6 cutover.
- During M2-M4 before M6 cutover, legacy `scripts/build_studienbuch.py --check` remains green via `scripts/sync_legacy_lab_manifest.py` whenever shared QSS source files change.
- 100% of legacy chapters, figures, labs, and benchmarks are tracked in `docs/quality/grand_revision/migration_matrix.csv`.
