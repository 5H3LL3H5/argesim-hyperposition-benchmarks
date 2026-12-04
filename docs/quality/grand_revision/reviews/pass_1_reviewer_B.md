# Independent M7 Review -- Pass 1: Reviewer B (Didactic Reviewer)

- **Reviewer Role**: Reviewer B (Didaktischer Gutachter)
- **Pass**: Pass 1 (Cold-Start Audit against `ORIGINAL_REQUEST.md`, `SPEC.md`, and `/home/lstenzel/AGENTS.md`)
- **Scope Audited**:
  - `book/canonical/preamble.tex`, `book/masters/{band1_grundlagen,band2_solvertechnik,band3_anwendungen,gesamtausgabe}.tex`
  - All 3 band frontmatters (`book/canonical/band{1,2,3}/00_frontmatter.tex`)
  - All 34 canonical chapters (`band1/ch01..ch10`, `band2/ch11..ch22`, `band3/ch23..ch34`)
  - Appendix E solutions (`book/canonical/appendices/appE_*.tex`, all 7 files; 135 exercises/solutions) and cross-referenced `appB`, `appC`, `appD`
  - `docs/quality/grand_revision/didactic_graph.json` (and `.md`), `docs/quality/grand_revision/migration_matrix.csv` (and `.md`), `book/figures/figure_registry.csv`
- **Overall Pass 1 Outcome**: **CHANGES REQUESTED** (8 P1, 3 P2, 2 P3 new findings logged in `docs/quality/grand_revision/findings/m7_pass1_B.csv`, plus open `M6-BOOK-003`).

---

## 1. Executive Summary

Across Band I (`ch01..ch10`), Band II Part 1 (`ch11..ch20`), and Band III Part 2 (`ch29..ch34`), the didactic quality is remarkably strong: Papula-style step-by-step derivations without skipping algebra, explicit SI units in worked hand calculations (`rechenbeispiel`), clean geometric intuition paired with 34 multi-panel figures (`fig:I_01`..`fig:III_12`), executable Python/C++20 code (`laborbox`, `lstlisting`), and 135/135 exercises (`ex:*`) matched 1-to-1 with complete step-by-step solutions (`sol:*`) in Appendix E.

However, the audit uncovered **systematic structural and didactic divergence** in three specific regions that MUST be resolved before M7 release:
1. **Band III Frontmatter & Part 1 (`band3/00_frontmatter.tex`, `ch23..ch28`)**: Uses curly-brace titles `{Title}` instead of `[Title]` on 50 `tcolorbox` environments (causing LaTeX to render generic box titles and dump the intended title into body prose), omits `laborbox`, `Verstaendnisfragen`, dedicated Level C intuition sections, and the `Forschung` exercise tier across all 6 chapters `ch23..ch28`, contains a factually outdated `band3/00_frontmatter.tex` (wrong book title, claims Band III is Co-Simulation/FMI/20 case studies, redefines A-H inconsistently), and mistranslates "Lid-Driven Cavity" as `"Kavitation"` in `ch27`.
2. **Band II Part 2 (`ch21`, `ch22`) and `ch02` (`M6-BOOK-003`)**: `ch02` still lacks a `merksatz` box and `ch22` still lacks a `fehlerquelle` box (`M6-BOOK-003`, still `open`). Additionally, both `ch21` and `ch22` omit `Verstaendnisfragen`, `Zusammenfassung`, a dedicated Level F code section, and a `Forschung`-tier exercise; `ch21:366` also has an inverted/truncated equation `(U_phys/H)/(U_L/L) \cdot \dots` in `bsp:II_11_scaling`, and `ch22:301` misattributes the C++20 `cavity_d2q9` AoS/SoA run to Python/NumPy.
3. **Revision-Control Artifacts (`didactic_graph.json`, `migration_matrix.csv`)**: `didactic_graph.json` is stale from M1 (27/34 `canonical_file` paths do not exist, all 34x8 `levels_A_to_H_status` still read `"planned"`, all 34 `linked_exercises` use placeholder `EX-*` IDs instead of `ex:*`, and `labs/core_bachelor` is missing). `migration_matrix.csv` lists 100 non-existent per-figure Python paths (`book/figures/bandX/<name>.py`) instead of `generate_band{1,2,3}_figures.py` and cites non-existent `labs/beispiele`.

---

## 2. Pillar 1: 8-Level A-H Completeness Audit (All 34 Chapters + Appendix E)

### 2.1 Band I (`ch01`..`ch10`)
- **`ch01, ch03..ch10`**: All 9 chapters contain every Level A-H element (`leitfrage`, step-by-step math with `definitionbox`/`satzbox`, multi-panel figure `fig:I_01..I_10`, `rechenbeispiel`, `algorithmus`, `lstlisting`, `laborbox`, `merksatz`, `fehlerquelle`, `Verstaendnisfragen` [3-4 items], `Zusammenfassung`, `uebungsblock` with 4 exercises including `Basis/Transfer/Forschung` + Appendix E solutions).
- **`ch02_phaenomene_zu_modellen.tex`**: Missing explicit `\begin{merksatz}` box (already tracked as `M6-BOOK-003`, `status=open`).
- **Exercise tier ordering (`M7-B-013`)**: `ch01` (`[Basis, Transfer, Forschung, Basis]`), `ch02`, `ch03`, `ch05` (`[Basis, Transfer, Forschung, Transfer]`) place a migrated 4th exercise *after* `[Forschung]`, breaking ascending difficulty.

### 2.2 Band II (`ch11`..`ch22`)
- **`ch11..ch20`**: All 10 chapters are 100% structurally complete across Levels A-H (`leitfrage`, math derivations, `bookfigure`, `rechenbeispiel`, `algorithmus`, `lstlisting`, `laborbox`, `merksatz`, `fehlerquelle`, `Verstaendnisfragen` [3-4 items], `Zusammenfassung`, 4 tiered exercises `Basis/Transfer/Forschung` + Appendix E solutions).
- **`ch21_pde_lbm_solver.tex` (`M7-B-002`, `M7-B-008`)**:
  - Missing `\subsection*{Verst\"andnisfragen}` and `\subsection*{Zusammenfassung}`.
  - Comments invert Level B/C/D/E/F/G labels and skip a dedicated Level F code walkthrough section (goes from Algorithmus + Rechenbeispiel directly to `Empirische Verifikation`).
  - Exercise tiers use `[Basis, Analyse, Herleitung, Synthese]` (missing `[Forschung]`).
  - Algebraic defect in `bsp:II_11_scaling` (line 366): `T / \Delta t = (U_{\mathrm{phys}}/H) / (U_L/L) \cdot \dots = L / U_L = 2000`.
- **`ch22_speicher_parallel_performance.tex` (`M6-BOOK-003`, `M7-B-002`, `M7-B-010`, `M7-B-011`)**:
  - Missing `\begin{fehlerquelle}` (open `M6-BOOK-003`), missing `\subsection*{Verst\"andnisfragen}`, missing `\subsection*{Zusammenfassung}`, no dedicated Level F code walkthrough, and tiers `[Basis, Analyse, Transfer, Synthese]` (missing `[Forschung]`).
  - Line 301 mislabels the C++20 `cavity_d2q9` AoS/SoA benchmark (`20.221 MLUPS`) as `"Python/NumPy-LBM-Kernel"`.
  - Line 330 uses `\kapref{sec:II_12_speicher}` (prints `Kap. 12.2` instead of `Abschn. 12.2`).

### 2.3 Band III (`ch23`..`ch34`) & `band3/00_frontmatter.tex`
- **`band3/00_frontmatter.tex` (`M7-B-001`, `M7-B-004`)**:
  - Line 10 gives wrong book title (`Numerische Simulation und Ereignisdiskrete Modellierung` instead of `Numerische Simulation dynamischer Systeme`).
  - Lines 21-22 and 73 describe outdated Co-Simulation/FMI/20-case-studies outline (calling `ch:III_8` and `ch:III_9` `"Co-Simulationskapitel"`).
  - Lines 38-47 redefine Levels C, E, F, G, H inconsistently with `SPEC.md`, `didactic_graph.json`, Band I, Band II, and `ch29..ch34`.
  - Uses numbered `\section` (lines 15, 34, 50, 67, 78) instead of `\section*`, and curly-brace `\begin{merksatz}{...}` (line 83).
- **`ch23..ch28` (`M7-B-001`, `M7-B-003`, `M7-B-007`, `M7-B-010`, `M7-B-011`)**:
  - **49 curly-brace `tcolorbox` titles** (`{Title}` instead of `[Title]`) across `ch23` (12), `ch24` (7), `ch25` (8), `ch26` (8), `ch27` (7), `ch28` (7).
  - **Zero `laborbox` environments** across all 6 chapters (`ch23..ch28`).
  - **Zero `Verstaendnisfragen`** across all 6 chapters (`ch23..ch28`).
  - **No dedicated Level C section** (figures placed inside `Numerische Experimente`).
  - **Non-standard exercise tiers** `[Basis, Analyse, Implementierung, Transfer]` (missing `[Forschung]`).
  - **`ch27` terminology & code mismatch**: Uses `"Kavitation"` (cavitation) instead of `"Kavit\"at"` (`ch27:14,67,90,225,267`), and listing `ch27:169-195` implements simplified on-boundary bounce-back while prose/algorithm/docstring specify Half-Way Bounce-Back.
  - **`ch28:74` metric error**: Calls EPYC OpenMP Speedup `2,542` an `"Effizienz"`.
  - **Double-prefix `\kapref`**: `Kapitel~\kapref{...}` in `ch23:150`, `ch24:311`, `ch26:280`.
- **`ch29..ch34`**: All 6 chapters adhere strictly to the canonical 8-Level A-H contract (`leitfrage`, full proofs, dedicated Niveau C figure section, Niveau D hand calculation with units, Niveau E-F algorithm + Python code, Niveau G `laborbox` + negative results, Niveau H `fehlerquelle`, `merksatz`, `Verstaendnisfragen`, `Zusammenfassung`, and `Basis/Transfer/Forschung` exercises). Minor stale cross-refs (`ch29:258-263` citing `Anhang C (tab-ac-02)` instead of Anhang D; `ch31:249` citing `Kap. 9`) are logged in `M7-B-009`.

### 2.4 Appendix E Solutions Audit (`appE_*.tex`)
- All **135 exercises** across the 34 chapters (`33 x 4 + 1 x 3` in `ch34`) have verified, 1-to-1 matching `\label{sol:...}` sections in `appE_band{1,2,3}_loesungen.tex` and `appE_band{1,2,3}_p1_loesungen.tex`, with zero orphan solutions and substantive intermediate steps/units.
- Minor defects logged: `appE_band2_p1_loesungen.tex:127` cites legacy `Anhang B.3.1` (now `Anhang C`, `M7-B-009`); `appE_band2_loesungen.tex:4-6` lacks the `\IfFileExists{appE_band2_p1_loesungen.tex}` fallback (`M7-B-013`).

---

## 3. Pillar 2: Papula-Style Flow, Handwaving, and Escalation

- **Zero `"wie man leicht sieht"` handwaving**: Scan across all 34 chapters found zero instances of `"wie man leicht sieht"` in proofs or derivations (`band1/00_frontmatter.tex:22` only quotes it as an anti-pattern). Only 4 minor shortcut phrases remain (`ch03:70`, `ch04:10`, `ch32:205`, `ch33:110`; logged in `M7-B-012`).
- **Forward dependencies**: All forward `\kapref` pointers in Band I (`ch01..ch09`), Band II (`ch11..ch21`), and Band III (`ch23..ch33`) function cleanly as motivational previews ("wird in Kap. ... hergeleitet") rather than unintroduced prerequisites.
- **Cross-volume/Appendix pointers (`M7-B-009`, `M7-B-011`)**: Legacy v9.22 section numbers (`Anhang B.1.1/B.2.1/B.3/B.3.1/B.4.2` in `ch11, ch12, ch14, ch15, appE_band2_p1`; `Anhang C.5` in `ch29, appD`; `Kap. 9` in `ch31`) need updating to `Anhang C`, `Anhang D`, and `ch:III_7..ch:III_9`.
- **Bachelor-to-Research escalation**: Band I builds gently from dimensional scaling and cooling ODEs (`ch01`) through balances (`ch02`), numerical linear algebra & Taylor/Fubini (`ch03`), phase portraits (`ch04`), explicit/adaptive/implicit ODEs (`ch05..ch07`), DAEs/RATTLE (`ch08`), hybrid/Zeno (`ch09`), and MOL (`ch10`) into Band II solver engineering and Band III benchmark/SciML/MPC frontiers (`ch29..ch34`). Fixing `ch21..ch28` will make this escalation seamless across all 34 chapters.

---

## 4. Pillar 3: `didactic_graph.json` and `migration_matrix.csv` Alignment

- **`didactic_graph.json` (`M7-B-005`)**:
  - Topological order (`topological_order`) is acyclic and has 0 prerequisite violations.
  - However, **27 of 34 `canonical_file` paths** do not match actual filenames on disk, **34/34 `levels_A_to_H_status`** are still `"planned"`, **34/34 `linked_exercises`** use placeholder `EX-*` IDs instead of actual `ex:*` labels, and **`linked_labs`** omits `labs/core_bachelor` while listing unlinked labs in `ch23..ch28`.
- **`migration_matrix.csv` (`M7-B-006`)**:
  - All 574 rows exist (`status`: 565 `migrated`, 9 `merged`), all 34 `\label{fig:*}` and 374 subsection labels resolve in `book/canonical/`.
  - However, all **100 `figure` rows (`FIG-G.1`..`FIG-9.8`)** list non-existent per-figure scripts (`book/figures/band1/g_fuehleruhr.py`, etc.) instead of `generate_band{1,2,3}_figures.py` and the 34 multi-panel figures in `book/figures/figure_registry.csv`. Also, `LAB-beispiele` points to non-existent `labs/beispiele` instead of `labs/core_bachelor/experiments/beispiele/`.

---

## 5. Pass 1 Findings Summary (`findings/m7_pass1_B.csv`)

| ID | Sev | Dimension | Summary |
|---|---|---|---|
| `M7-B-001` | P1 | `dim_07_didactic_order` | 50 `{Title}` curly-brace `tcolorbox` titles instead of `[Title]` in `band3/00_frontmatter.tex` & `ch23..ch28` |
| `M7-B-002` | P1 | `dim_05_completeness` | `ch21` & `ch22` missing `Verstaendnisfragen`, `Zusammenfassung`, Level F code section, `Forschung` tier (+ open `M6-BOOK-003`) |
| `M7-B-003` | P1 | `dim_05_completeness` | `ch23..ch28` missing `laborbox`, `Verstaendnisfragen`, Level C section, and `Forschung` tier |
| `M7-B-004` | P1 | `dim_07_didactic_order` | `band3/00_frontmatter.tex` wrong title, outdated Co-Simulation/FMI scope, conflicting A-H mapping, numbered `\section` |
| `M7-B-005` | P1 | `dim_13_crossrefs` | `didactic_graph.json` out of sync (27/34 file paths, `planned` statuses, placeholder `EX-*`, lab mismatch) |
| `M7-B-006` | P1 | `dim_13_crossrefs` | `migration_matrix.csv` cites 100 missing per-figure scripts & missing `labs/beispiele` |
| `M7-B-007` | P1 | `dim_09_language` | `ch27` mistranslates Cavity as `Kavitation` and has Half-Way vs on-boundary Bounce-Back prose/code mismatch |
| `M7-B-008` | P1 | `dim_01_math` | `ch21:366` (`bsp:II_11_scaling`) inverted ratio + unfinished `\cdot \dots` in step-count calculation |
| `M7-B-009` | P2 | `dim_13_crossrefs` | Stale legacy `Anhang B.x` / `Anhang C.5` / `Kap. 9` references in `ch11, ch12, ch14, ch15, ch29, ch31, appD, appE` |
| `M7-B-010` | P2 | `dim_02_phys` | `ch22:301` mislabels C++20 AoS/SoA run as Python/NumPy; `ch28:74` mislabels Speedup `2.542` as Effizienz |
| `M7-B-011` | P2 | `dim_13_crossrefs` | Double-prefix `Kapitel~\kapref` (`ch23, ch24, ch26`) and `\kapref{sec:...}` (`ch17, ch19, ch22`) |
| `M7-B-012` | P3 | `dim_06_clarity` | Four residual `"offensichtlich"` / `"folgt unmittelbar"` phrases (`ch03, ch04, ch32, ch33`) |
| `M7-B-013` | P3 | `dim_07_didactic_order` | Non-monotonic exercise order in `ch01, ch02, ch03, ch05`; missing fallback `\IfFileExists` in `appE_band2_loesungen.tex` |
