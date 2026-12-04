# Pass 1 Independent Review -- Reviewer G (Technical Editor & Illustrator)

- **Repository**: `/home/lstenzel/argesim-hyperposition-benchmarks`
- **Branch**: `rev/m7-reviews-and-release`
- **Scope Audited**:
  - Canonical LaTeX sources (`book/canonical/preamble.tex`, `notation*.tex`, `bib_*.bib`, `band1/*`, `band2/*`, `band3/*`, `appendices/app[A-F]_*.tex`) and 4 masters (`book/masters/*.tex`)
  - Pure-ASCII compliance (`scripts/check_ascii.py`), build & verification tooling (`book/build/build_books.py`, `scripts/build_studienbuch.py`, `scripts/render_pdf_pages.py`)
  - Figure pipeline (`book/figures/style.py`, `generate_band{1,2,3}_figures.py`, `figure_registry*.csv`, all 34 compiled `.pdf`/`.svg` figures)
  - All 4 compiled PDFs (`docs/ARGESIM_Band_I_Grundlagen.pdf`, `docs/ARGESIM_Band_II_Solvertechnik.pdf`, `docs/ARGESIM_Band_III_Anwendungen.pdf`, `docs/ARGESIM_SOLVER_STUDY.pdf`) inspected via PyMuPDF (`argesim-book-toolchain:trixie`) and rasterized PNG visual inspection (`pdftoppm`)
  - Migration completeness (`docs/quality/grand_revision/migration_matrix.csv` vs `lehrbuch_numerische_simulation.md` and `abbildungsverzeichnis.csv`) and top-level docs (`README.md`, `ARGESIM_COVERAGE.md`, `METHODOLOGY.md`, `docs/ARGESIM_Buchstand.json`)
- **Finding Summary (`docs/quality/grand_revision/findings/m7_pass1_G.csv`)**:
  - **Total**: 12 findings (`0 P0`, `6 P1`, `5 P2`, `1 P3`)

---

## 1. Executive Assessment

The canonical single-source LaTeX architecture (`book/canonical/`, `book/masters/`) is a major structural improvement over the legacy split manuscripts:
- `scripts/check_ascii.py` passes cleanly across `2,209` checked files (`317` legacy allowlisted).
- All 4 compiled PDFs pass NFC normalization (`0` replacement characters `U+FFFD`, `0` literal `\"a`/`{\ss}` leaks in prose, `0` garbled TOC bookmarks, `0` broken `\ref`/`\volref`/`\cite` keys across `1,356` labels and `135/135` exercise-to-solution pairs).
- All 20 embedded attachments in `ARGESIM_SOLVER_STUDY.pdf` match `expected_attachments()` and `docs/ARGESIM_Buchstand.json` matches `build_studienbuch.py --check`.

However, deep editorial, typographic, and visual PDF/figure inspection uncovered **6 P1**, **5 P2**, and **1 P3** issues that must be resolved before Pass 2 sign-off and publication release.

---

## 2. Detailed Audit Findings

### 2.1 Typography, Page Layout & Margin Overflows (`M7-G-001`, P1)
`book/canonical/preamble.tex` sets A4 (`595.28 pt` wide) with `21 mm` (`59.53 pt`) left/right margins, leaving a text area right boundary at **`535.75 pt`**. Because `scripts/render_pdf_pages.py` only checks `rect.x1 + 2.0` (`597.28 pt`), significant `Overfull \hbox` overflows went undetected:
- **Physical clipping in Band I Appendix E**: `appE_band1_loesungen.tex:164` (`sol:I_8_1` b, Band I p. 158, Gesamtausgabe p. 420) extends to `x1 = 594.0 pt`, physically clipping `= 0,46153846 V` off the right page edge (verified visually in rendered PNG). Additional Appendix E overflows occur at Band I pp. 156, 159, 160 (`x1` up to `589.9 pt`) and `ch07` p. 96 (`x1 = 551.7 pt`).
- **Band II (`24` overflowing text/math/table blocks)**: `ch13_implizit_jacobi_linear.tex` display equation on p. 38 overflows outside the `rechenbeispiel` frame to `x1 = 592.5 pt`; `tab:II_2_experiment` (`ch12`, p. 29) overflows to `x1 = 587.5 pt`; prose/tables/code in `band2/00_frontmatter.tex` (p. 15), `ch11` (p. 20), `ch12` (pp. 23, 30), `ch15` (p. 51), `ch16` (p. 67), `ch18` (p. 89 `_Liqss2State`), `ch20` (p. 108), `ch21` (p. 124), and `appE_band2` (p. 151, `x1 = 589.4 pt`) exceed `542 pt`.
- **Band III (`24` overflowing blocks) & Gesamtausgabe (`appF` + TOC)**: `tab:III_4_grid_convergence` (`ch26`, p. 48, `x1 = 585.8 pt`), `ch28` (pp. 63-64, `x1 = 586.0 pt`), `ch27` (p. 56), `appB` (p. 139, `x1 = 567.9 pt`), `appD` (`tab:appD_m4_diffusion`, `tab:appD_negative_results`, pp. 152-153), `appF` (`x1 = 584.8 pt` and `tab:appF_toolchains` `x1 = 571.3 pt`), and `gesamtausgabe` TOC p. 2 (`x1 = 548.2 pt`).

### 2.2 Didactic `tcolorbox` Syntax Error in Band III (`M7-G-002`, P1)
Across `book/canonical/band3/00_frontmatter.tex:83` and `ch23`..`ch28`, **49 `tcolorbox` environments** (`leitfrage`, `definitionbox`, `satzbox`, `merksatz`, `fehlerquelle`, `rechenbeispiel`, `algorithmus`) pass curly braces `{Title}` instead of optional square brackets `[Title]`. Because `preamble.tex` defines these environments with an optional title `[1][Default]`, the title bar falls back to the generic label (e.g., `Typische Fehlerquelle`) while the intended box title prints as unbolded body text (visually confirmed on Band III p. 48).

### 2.3 Figure Visual Quality, Overlaps & German Orthography (`M7-G-003`, `M7-G-004`, `M7-G-011`)
All 34 generated figures (`book/figures/band{1,2,3}/fig_*.pdf`) match the Okabe-Ito palette (`style.py`), and all 34 are backed by `traceability/manifest_index.json` (`verify_traceability.py --check-files` PASS). However, PyMuPDF bbox overlap checks and visual PNG inspection revealed:
- **Visual overlaps & clipping (`M7-G-003`, P1)**:
  - `fig_I_02_balance_leitbeispiele.pdf`: Panel label **`B`** touches `Kondensatorspannung uC [V]`; legend prints `R = 63, 2 Omega` with an unwanted mathtext comma space.
  - `fig_I_07_stiffness_stability.pdf`: Panel B legend `Exakt (lambda = -500)` overlaps y-tick `4`; Panel A legend overlaps the green `ESDIRK32` boundary; the unstable Euler curve clips at the bottom/top frame.
  - `fig_I_05` (Panel C) and `fig_I_06` (Panel A): Panel letters `C`/`A` sit within `<1 pt` of top y-tick `10^0`.
  - `fig_II_06_devs_hypertime.pdf`: Panel A event annotations collide directly with scatter markers and vertical dotted lines, and use raw `d_int`/`d_ext` underscores and spelled-out `epsilon`.
- **ASCII transliterations & raw caret notation in figures (`M7-G-004`, P1)**:
  - `book/figures/style.py:131` (`format_de_number`) emits literal `10^4` / `10^-8` carets (seen on `fig_III_04` y-ticks and `fig_II_05` annotation).
  - `generate_band2_figures.py` and `generate_band3_figures.py` omit `\u00e4`/`\u00f6`/`\u00fc`/`\u00df`/`\u00e9` escapes in 7 figures (`fig_II_05`, `fig_II_06`, `fig_III_01`, `fig_III_05`, `fig_III_07`, `fig_III_08`, `fig_III_10`, `fig_III_11`), producing visible `Waechterwert`, `Zaehler`, `Laeufen`, `Budget ueberschr.`, `Dolan-More`, `Kavitaet`, `Stationaerer`, `Identifikationsluecke`, `Aufloesungstransfer`, `Singulaerwerte`, `Zustandsschaetzung`, `Schaetzfehler`, `Stoergroessenkomp.`, `Stoerkraft`, and `Rueckf.` in the compiled PDFs, plus raw underscores (`x_c`, `x_ref`, `f_d`, `u_rms`).
  - `fig_I_03` and `fig_I_10` emit Private Use Area codepoint `U+E23B` for `\mathcal{O}` in the PDF text layer.
- **Registry width mismatch & schema drift (`M7-G-011`, P2)**:
  - All 34 registry rows record `print_width_pt = 476.22`, but `savefig.bbox='tight'` produces actual PDF widths from `463.55 pt` (`fig_II_03`) up to `509.24 pt` (`fig_III_12`), scaling embedded figure fonts unevenly (`0.90x` in `fig_III_12`).
  - `figure_registry_band1.csv` omits `legacy_migrated_ids` (for the 11 Band I legacy figures `G.1..G.5, 1.1..1.3, 3.4, 5.3, 5.4`), and merged `figure_registry.csv` drops `legacy_migrated_ids` and `superseded_note`.

### 2.4 Terminology, Notation, Bibliography & Cross-References (`M7-G-005`, `M7-G-007`, `M7-G-008`, `M7-G-010`, `M7-G-012`)
- **Terminology (`M7-G-005`, P1)**: `ch27_stroemung_kavitaet_cp2.tex` (6 locations) and `ch28_parallelisierungsstudien.tex:245` repeatedly render *Lid-Driven Cavity* as *Kavitation* (*D2Q9-Kavitationsloeser*, *Kavitation CP2*) instead of *Kavit\"at* / *Kavit\"atsstr\"omung*. (`ch01:21` also pairs `Kavitation` alongside `Kavit\"at`).
- **Notation conflicts (`M7-G-007`, P2)**: `notation_band2.tex:53` defines `\karpflatt` as `f_{\mathrm{e}}` (matching `appA` and `METHODOLOGY.md:88`), whereas `notation_band3.tex:10` defines `\karpflatt` as `f_p` (silently shadowed by `notation_band2.tex` via `notation.tex`). Meanwhile `ch22:317` hardcodes `f_p` inside `tab:II_12_legacy_hpc` under a `\karpflatt` header. `\overheadp` vs `\overhead` duplicate the same symbol, and `\Nworkers` (`p`) collides with `\qssorder` (`p`).
- **Bibliography (`M7-G-008`, P2)**: `bib_band2.bib:189` (`karp1990measuring`) and `bib_band3.bib:21` (`karp1990flatt`) duplicate Karp & Flatt (1990) in Band III and Gesamtausgabe. Twelve `.bib` entries (`amdahl1967law`, `gustafson1988reevaluating`, `papula2016band3`, `castro2024qsssurvey`, `kofman2003qssdae`, `leveque2007fdm`, `versteeg2007cfd`, `lopez2024reparam`, `knobloch2024convex`, `li2024pino`, `lan2026fluxnet`, `yin2021aphinity`) are never cited. `kossaifi2024tfno` and `cao2024lno` appear in `appF` `tab:appF_preprints` without `Preprint` in their `.bib` `note` field.
- **Cross-volume `\volref` (`M7-G-010`, P2)**: `preamble.tex:108-109` hardcodes `Band~#2, Abschn.~\ref{#3}` in Gesamtausgabe regardless of whether `#3` is a chapter (`ch:I_8`) or an appendix (`appB:84` `\volref[Anhang~A]{I}{app:A}` prints `Band I, Abschn. A`; `\loesungsverweis` prints `Band III, Abschn. E.1`). Also `band2_solvertechnik.tex:19-23` redundantly inputs `notation_band2.tex`.
- **Minor editorial (`M7-G-012`, P3)**: `README.md:90` breaks a 2-column Markdown table with 3 pipe cells; `hypersetup` metadata in `band1`/`band2`/`gesamtausgabe` uses ASCII `Loesungsverfahren`/`Loeser`/`Baende I-III`; `ch23:117,163` writes `Dolan-More` without `\'e`; 9 `.bib` entries use `and others`.

### 2.5 Migration Matrix & Level H Completeness (`M7-G-006`, `M7-G-009`)
- **Migration matrix (`M7-G-006`, P1)**: While `migration_matrix.csv` inventories all `574` legacy units (`100` figures, `23` chapters, `20` studienbuch `.tex`, `13` legacy `.md`, `24` benchmarks, `20` labs, `374` subsections), **102 target paths** do not exist on disk: all `100` `figure` rows point to placeholder script names (e.g. `book/figures/band1/g_fuehleruhr.py`), `LEG-README` points to nonexistent `book/README.md`, `LAB-beispiele` points to nonexistent `labs/beispiele/`, and 6 figure IDs (`FIG-5.5`, `FIG-10.1`, `FIG-17.2`, `FIG-18.1..18.3`) conflict with `figure_registry_band2/3.csv`. Note also that the `116` legacy Markdown tables in `lehrbuch_numerische_simulation.md` were condensed into `56` canonical LaTeX table environments (verification of individual table data preservation should be cross-checked with Reviewer B/E).
- **`M6-BOOK-003` & Level H boxes (`M7-G-009`, P2)**: Confirmed that `ch02_phaenomene_zu_modellen.tex` lacks an explicit `merksatz` box and `ch22_speicher_parallel_performance.tex` lacks an explicit `fehlerquelle` box (`M6-BOOK-003` still open). Additionally, `ch23`..`ch28` lack `laborbox` environments, and `ch34` contains `3` exercises instead of the `4` promised in `band3/00_frontmatter.tex:46`.

---

## 3. Pass 1 Exit Criteria for Technical Editing & Illustration

To pass Pass 2 review cleanly:
1. Resolve all `P1` margin overflows (`M7-G-001`), Band III `tcolorbox` `{...}` -> `[...]` titles (`M7-G-002`), figure overlaps/orthography/exponents (`M7-G-003`, `M7-G-004`), `Kavitation` -> `Kavit\"at` (`M7-G-005`), and `migration_matrix.csv` target paths (`M7-G-006`).
2. Close all `P2`/`P3` notation, BibTeX, `\volref`, `M6-BOOK-003` / `laborbox`, figure-registry, and `README.md` / metadata items (`M7-G-007`..`M7-G-012`), then rebuild all 4 PDFs via `scripts/build_studienbuch.py --volume all` and re-verify margin bounds (`x1 <= 540 pt`) and figures.
