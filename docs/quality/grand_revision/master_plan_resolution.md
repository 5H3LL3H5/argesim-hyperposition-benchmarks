# ARGESIM Grand Revision: Master Plan and Deliverable Resolution

- **Project**: "Numerische Simulation dynamischer Systeme" (Christian Stenzel)
- **Repository**: `https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks`
- **Baseline Commit**: `f9b70c0ec7e8f3ba08205fbd101b3764c58caaab` (`f9b70c0`, branch `main`)
- **Normative Inputs**: `ORIGINAL_REQUEST.md` (R1-R6, 28 normative sections, Phases 0-14, 22 deliverables), `SPEC.md` (disjoint milestones M0-M7, schemas, toolchain contracts), `/home/lstenzel/AGENTS.md` (local execution, 100% 7-bit ASCII in all new/rewritten files).

---

## 1. Resolution of Normative Requirements (R1-R6)

| Requirement | Summary Scope | Phases | Owning Milestones | Primary Target Artifacts & Verification |
|---|---|---|---|---|
| **R1** | 3-volume canonical macrostructure (`Band I` I.1-I.10, `Band II` II.1-II.12, `Band III` III.1-III.12, Appendices A-F), unified Leitbeispiele, notation, glossary, bibliography, figure & cross-ref system, Alt-Neu migration matrix | 2, 3, 6, 10, 11 | M0, M1, M5, M6 | `book/canonical/**`, `book/masters/*.tex`, `docs/ARGESIM_Band_{I,II,III}_*.pdf`, `docs/ARGESIM_SOLVER_STUDY.pdf`, `docs/quality/grand_revision/migration_matrix.{csv,md}` |
| **R2** | Phase 0 sync/backup/inventory; Phase 1 full 543-page + baseline source review across 17 dimensions (no fabricated scores); Phase 2 8-level didactic graph (A-H); Phase 3/10 Papula-style narrative prose, Merksaetze, pitfalls, comprehension checks, tiered exercises + full Appendix E solutions; Phase 11 unified book design & visual inspection | 0, 1, 2, 3, 10, 11 | M0, M1, M5, M6 | `docs/quality/grand_revision/baseline/*`, `coverage/baseline_{pdf,sources}.csv`, `coverage/revised_canonical.csv`, `didactic_graph.{json,md}`, `book/**`, Gate 5 (`publication`) |
| **R3** | Figure audit & new multi-panel colorblind-safe vector figures (`style.py`, code+data reproducible); example hierarchy across all chapters; full source audit & execution of all Rechenlabore; standardized 11-part lab structure (`labs/*`) unpacked from `Laborquellen.zip` with Python + C/C++20 kernels | 4, 5 | M3, M5, M6 | `book/figures/**`, `labs/**`, `labs/_shared/field_loader.py`, `argesim_benchmarks/kernels/**`, Gate 3 (`laboratory`) |
| **R4** | Clean SoC repository refactoring preserving public imports & `pde.py`; ADRs; independent solver verification (analytical, MMS, order, differential, property-based, root-bracketing) + full bug-propagation chain; hardware-aware performance/scaling (physical cores 1-2 vs SMT 4, negative speedups); scientifically neutral SciML/Neural Operator & ROM/MPC studies (leakage-free, negative results, compute cost, closed-loop constraints) | 6, 7, 8, 9 | M2, M3, M4 | `argesim_benchmarks/**`, `nsa_devs/**`, `docs/adr/*`, `tests/test_{verif,mms,differential,labs,sciml,mpc}_*.py`, Gate 2 (`numerical`), Gate 4 (`scientific`) |
| **R5** | End-to-end machine-readable `TraceabilityManifest`; 6 automated Quality Gates (`fast`, `numerical`, `laboratory`, `scientific`, `publication`, `extended_research`); 2-pass reviews by all 8 roles (A-H); persistent P0-P3 finding closure; 13D before/after scorecard (`>= 9/10` evidence-backed); autonomous execution, blocker register, atomic GitHub branches/PRs/releases | 12, 13, 14 (Secs 22-28) | M0, M1, M7 | `docs/quality/grand_revision/traceability/**`, `scripts/run_quality_gates.py`, `reviews/**`, `findings/**`, `scorecard_13d.*`, `blockers_and_open_research.md`, `final_report.md`, `gh` PRs & release |
| **R6** | Complete delivery of all 22 mandatory deliverables (D01-D22) with acceptance criteria verified | All (0-14) | M0..M7 | Section 7 below (1-to-1 Deliverable Matrix) |

---

## 2. Deterministic Resolution of the 28 Normative Master-Prompt Sections

`ORIGINAL_REQUEST.md` specifies that the 28-section master structure is normative while `SPEC.md` Section 5.1.1 prohibits fabricating nonexistent external section headings. Accordingly, all 28 normative sections are mapped deterministically onto the concrete provisions present in `ORIGINAL_REQUEST.md` and `SPEC.md`:

| Master Sec | Normative Topic Cluster | Source Basis (`ORIGINAL_REQUEST.md` / `SPEC.md`) | Owning Milestone(s) | Concrete Persistent Artifact / Gate |
|---|---|---|---|---|
| **Sec 01** | Mission, Engineering/Bachelor Target Audience & Secondary Audiences | `ORIGINAL_REQUEST.md` Intro, R1-R2 | M0, M5, M6 | `master_plan_resolution.md`, `book/canonical/band1..3/**` |
| **Sec 02** | Didactic Leitbild (Papula) & Scientific References (without copying protected text/figures) | `ORIGINAL_REQUEST.md` Reference Material, R2 | M1, M5, M6 | `didactic_graph.{json,md}`, `book/canonical/bib_*.bib` |
| **Sec 03** | Integrity Mode, Zero Fabricated Evidence & Local Hardware/ASCII Contracts | `ORIGINAL_REQUEST.md` Integrity mode; `SPEC.md` Secs. 1.3, 2, 7; `AGENTS.md` | M0, M1..M7 | `scripts/check_ascii.py`, `traceability/schema.json`, `blockers_and_open_research.md` |
| **Sec 04** | Band I Macrostructure (`I.1`-`I.10`: Grundlagen) | `ORIGINAL_REQUEST.md` R1; `SPEC.md` Sec. 3.2 | M5 | `book/canonical/band1/ch01..ch10.tex`, `book/masters/band1_grundlagen.tex` |
| **Sec 05** | Band II Macrostructure (`II.1`-`II.12`: Solvertechnik & HPC) | `ORIGINAL_REQUEST.md` R1; `SPEC.md` Sec. 3.2 | M6 | `book/canonical/band2/ch11..ch22.tex`, `book/masters/band2_solvertechnik.tex` |
| **Sec 06** | Band III Macrostructure (`III.1`-`III.12`: Anwendungen, SciML & MPC) & Appendices A-F | `ORIGINAL_REQUEST.md` R1; `SPEC.md` Secs. 3.1-3.2 | M6 | `book/canonical/band3/ch23..ch34.tex`, `book/canonical/appendices/app[A-F]_*.tex`, `book/masters/gesamtausgabe.tex` |
| **Sec 07** | Phase 0: Git Sync, Worktree Backups (`wt-pdes-r88`, `work-c10`) & Complete Baseline Inventory | `ORIGINAL_REQUEST.md` R2; `SPEC.md` Secs. 1.1-1.2 | M0 | `baseline/git_inventory.json`, `baseline/backup_*.patch`, `baseline/artifact_inventory.json` |
| **Sec 08** | Phase 1: Full 543-Page PDF & Baseline Source Review across 17 Dimensions | `ORIGINAL_REQUEST.md` R2; `SPEC.md` Sec. 5.1.2 | M0 | `coverage/baseline_pdf.csv`, `coverage/baseline_sources.csv`, `findings/m0_*.csv` |
| **Sec 09** | Phase 2: 8-Level Didactic Dependency Graph (Levels A-H) & Leitbeispiele Threading | `ORIGINAL_REQUEST.md` R1, R2; `SPEC.md` Secs. 3.3-3.4 | M1 | `didactic_graph.json`, `didactic_graph.md` |
| **Sec 10** | Phase 3 & Phase 10: Papula-Style Text Overhaul, Merksaetze, Pitfalls, Tiered Exercises & Appendix E Solutions | `ORIGINAL_REQUEST.md` R2; `SPEC.md` Secs. 3.1, 3.3 | M5, M6 | `book/canonical/band{1,2,3}/**`, `book/canonical/appendices/appE_*.tex` |
| **Sec 11** | Phase 4: Figure Audit, Unified Colorblind-Safe Vector Pipeline & Example Hierarchy | `ORIGINAL_REQUEST.md` R3; `SPEC.md` Sec. 3.4 | M5, M6 | `book/figures/style.py`, `book/figures/band{1,2,3}/**`, `book/figures/figure_registry.csv` |
| **Sec 12** | Phase 5: Complete Source Audit & Execution of Rechenlabore + 11-Part `labs/` Standard + Python/C++20 | `ORIGINAL_REQUEST.md` R3; `SPEC.md` Sec. 4.1 | M3 | `labs/**`, `labs/_shared/field_loader.py`, Gate 3 (`laboratory`) |
| **Sec 13** | Phase 6: Clean SoC Repository Refactoring, Backward Compatibility & ADRs | `ORIGINAL_REQUEST.md` R4; `SPEC.md` Secs. 4.1-4.2 | M2 | `argesim_benchmarks/**`, `nsa_devs/**`, `docs/adr/ADR-*.md` |
| **Sec 14** | Phase 7: Independent Solver Verification (MMS, Order, Differential, Property, Root/Zeno) & Bug Propagation | `ORIGINAL_REQUEST.md` R4; `SPEC.md` Sec. 7.5 | M2 | `argesim_benchmarks/solvers/**`, `argesim_benchmarks/kernels/**`, `tests/test_{verif,mms,differential}_*.py`, Gate 2 |
| **Sec 15** | Phase 8: Profiling & Hardware-Aware Scaling Studies (Physical Cores vs SMT, Negative Speedups) | `ORIGINAL_REQUEST.md` R4; `SPEC.md` Secs. 1.3, 7.2 | M3 | `argesim_benchmarks/performance.py`, `parallel.py`, `experiments/perf_*.py`, `benchmarks/*` |
| **Sec 16** | Phase 9: Scientifically Neutral SciML / Neural Operators (`FNO`..`CoDA-NO`) & ROM / Kalman / MPC Studies | `ORIGINAL_REQUEST.md` R1, R4; `SPEC.md` Sec. 1.3 | M4 | `argesim_benchmarks/solvers/{sciml,control}/**`, `experiments/{sciml,mpc,cp2}_*.py`, Gate 4 |
| **Sec 17** | Phase 11: Unified Book Design, ASCII-LaTeX -> NFC German PDF Build & Page-by-Page Visual Inspection | `ORIGINAL_REQUEST.md` R2; `SPEC.md` Sec. 2.2 | M1, M5, M6 | `docker/book-toolchain.Dockerfile`, `book/canonical/preamble.tex`, `scripts/render_pdf_pages.py`, Gate 5 |
| **Sec 18** | Phase 12 (Part A): Machine-Readable Scientific Traceability (`TraceabilityManifest` & Data SHA-256) | `ORIGINAL_REQUEST.md` R5; `SPEC.md` Sec. 5.1.6 | M1, M3, M4, M5, M6 | `traceability/schema.json`, `traceability/manifests/*.json`, `scripts/verify_traceability.py` |
| **Sec 19** | Phase 13 (Part A): Six Automated Quality Gates (`fast`, `numerical`, `laboratory`, `scientific`, `publication`, `extended_research`) | `ORIGINAL_REQUEST.md` R5; `SPEC.md` Sec. 5.1.7 | M1, M7 | `scripts/run_quality_gates.py`, `gates/*` |
| **Sec 20** | Compatibility & Transition Contract (Legacy `build_studienbuch.py --check`, `reference-suite.yml`, Historical Evidence Preservation) | `ORIGINAL_REQUEST.md` R4; `SPEC.md` Sec. 4.2 | M1..M6 | `scripts/sync_legacy_lab_manifest.py`, `scripts/build_studienbuch.py`, `docs/ARGESIM_Buchstand.json` |
| **Sec 21** | Alt-Neu Migration Matrix (100% Coverage of Legacy Chapters, Figures, Labs, Benchmarks) | `ORIGINAL_REQUEST.md` R1, R6; `SPEC.md` Sec. 5.1.5 | M0, M6 | `migration_matrix.csv`, `migration_matrix.md`, Appendix B |
| **Sec 22** | Multi-Pass Reviews across All 8 Reviewer Roles (A-H) & Post-Fix Re-Review | `ORIGINAL_REQUEST.md` R5 (Abschnitte 22-28); `SPEC.md` Sec. 5.1.8 | M7 | `reviews/pass_{1,2}_reviewer_{A..H}.md`, `reviews/review_summary.json` |
| **Sec 23** | Persistent Finding Database (`P0`-`P3`) & Mandatory Closure through `P3` | `ORIGINAL_REQUEST.md` R5; `SPEC.md` Sec. 5.1.3 | M0..M7 | `findings/m*.csv`, `findings_db.{csv,json}`, `scripts/merge_revision_state.py` |
| **Sec 24** | 13-Dimension Before/After Quality Scorecard (`>= 9/10` Objective Evidence Rubric) | `ORIGINAL_REQUEST.md` R5; `SPEC.md` Sec. 5.1.9 | M7 | `scorecard_13d.json`, `scorecard_13d.md` |
| **Sec 25** | Concrete Resolution of Shortened References & All 28 Normative Sections | `ORIGINAL_REQUEST.md` R5 | M0 | `docs/quality/grand_revision/master_plan_resolution.md` |
| **Sec 26** | Autonomous Execution & Transparent Blocker / Open-Research Register | `ORIGINAL_REQUEST.md` R5; `SPEC.md` Sec. 5.1.10 | M7 (logged M0..M7) | `blockers_and_open_research.md` |
| **Sec 27** | Atomic Commits, Feature Branches (`rev/m0`..`rev/m7`), Evidence-Gated GitHub PRs & Releases | `ORIGINAL_REQUEST.md` R5; `SPEC.md` Sec. 5.2 | M0..M7 | `gh` PRs, `.github/workflows/{reference-suite,studienbuch,cp2-qss-langlauf}.yml` |
| **Sec 28** | Mandatory 22 Deliverables & Final Acceptance Verification | `ORIGINAL_REQUEST.md` R6 & Acceptance Criteria | M7 | `final_report.md` & Section 7 Deliverable Matrix below |

---

## 3. Phases 0-14 to Disjoint Milestones (M0-M7) Mapping

| Phase | Phase Name | Milestone | Key Outputs & Exit Gate |
|---|---|---|---|
| **Phase 0** | Git/Project Sync, Worktree Backup & Full Artifact Inventory | **M0** | `baseline/git_inventory.json`, `baseline/backup_*.patch`, `baseline/artifact_inventory.json`, `master_plan_resolution.md`, `migration_matrix.{csv,md}` |
| **Phase 1** | Complete Page-by-Page Review (543 PDF Pages + Print Sources, 17 Dims) | **M0** | `coverage/baseline_pdf.csv`, `coverage/baseline_sources.csv`, `findings/m0_{page_review,sources}.csv` |
| **Phase 2** | 8-Level Didactic Dependency Graph (Levels A-H) | **M1** | `didactic_graph.json`, `didactic_graph.md` |
| **Phase 3** | Canonical 3-Volume Book Authoring & Papula-Style Text Overhaul | **M5, M6** | `book/canonical/band{1,2,3}/**`, `book/canonical/appendices/**` |
| **Phase 4** | Unified Figure Pipeline & Example Hierarchy | **M5, M6** | `book/figures/style.py`, `book/figures/band{1,2,3}/**`, `book/figures/figure_registry*.csv` |
| **Phase 5** | Rechenlabor Source Audit, Unpacking & Execution | **M3** | `labs/**`, `labs/_shared/field_loader.py`, Gate 3 (`laboratory`) |
| **Phase 6** | Repository Restructuring (SoC, ADRs, Compatibility) | **M2** | `argesim_benchmarks/**`, `nsa_devs/**`, `docs/adr/*`, Gate 1 (`fast`) |
| **Phase 7** | Independent Solver Verification & Bug Propagation | **M2** | `argesim_benchmarks/kernels/**`, `tests/test_{verif,mms,differential}_*.py`, Gate 2 (`numerical`) |
| **Phase 8** | Hardware-Aware Performance Engineering & Scaling | **M3** | `argesim_benchmarks/{performance,parallel}.py`, `experiments/perf_*.py`, `benchmarks/*` |
| **Phase 9** | Neutral SciML / Neural Operator & ROM / MPC Studies | **M4** | `argesim_benchmarks/solvers/{sciml,control}/**`, `experiments/{sciml,mpc,cp2}_*.py`, Gate 4 (`scientific`) |
| **Phase 10** | Tiered Exercises, Solutions & Verified Bibliography | **M5, M6** | `book/canonical/appendices/appE_*.tex`, `book/canonical/bib_*.bib` |
| **Phase 11** | Book Design, Multi-Volume PDF Build & Visual Page Inspection | **M1, M5, M6** | `docker/book-toolchain.Dockerfile`, `book/build/**`, `docs/ARGESIM_*.pdf`, Gate 5 (`publication`) |
| **Phase 12** | End-to-End Traceability & Engineering Harness | **M1, M3, M4, M5, M6** | `traceability/**`, `scripts/{check_ascii,merge_revision_state,verify_traceability}.py` |
| **Phase 13** | Automated 6-Gate Execution & Multi-Pass Reviews (A-H) | **M1, M7** | `scripts/run_quality_gates.py`, `reviews/pass_{1,2}_reviewer_{A..H}.md`, `findings/m7_reviews.csv` |
| **Phase 14** | Finding Closure, 13D Scorecard, Final Report & GitHub PRs/Release | **M7** | `scorecard_13d.*`, `final_report.md`, `blockers_and_open_research.md`, `.github/workflows/cp2-qss-langlauf.yml`, GitHub PRs & Release |

---

## 4. Seventeen Review Dimensions (`coverage/*.csv`)

| Column | Dimension Name | Audit Criterion |
|---|---|---|
| `dim_01_math` | Mathematical correctness | Formulas, theorems, proofs, signs, boundary assumptions, error bounds |
| `dim_02_phys` | Physical correctness | Balance laws, units, signs, conservation invariants, boundary conditions |
| `dim_03_algo` | Algorithmic correctness | Pseudocode termination, step rejection, root bracketing, time resolution |
| `dim_04_sci_rigor` | Scientific rigor | Clear assumptions, fair baselines, negative results, zero fabricated numbers |
| `dim_05_completeness` | Completeness | All parameters, initial conditions, derivations, edge cases present |
| `dim_06_clarity` | Clarity & comprehensibility | Self-contained explanations, no unexplained leaps or jargon |
| `dim_07_didactic_order` | Didactic order | Concrete -> abstract progression; prerequisites introduced before use |
| `dim_08_motivation` | Motivation | Physical/engineering phenomenon and guiding question ("Leitfrage") |
| `dim_09_language` | Linguistic quality | Precise, fluent German technical prose (or ASCII-clean docs/code) |
| `dim_10_notation` | Notation consistency | Unified symbols, indices, units, vector/matrix conventions across bands |
| `dim_11_examples` | Example quality | Worked-out hand calculations and engineering Leitbeispiele |
| `dim_12_figures` | Figure quality | Clear multi-panel diagrams, legible labels, colorblind-safe, zero clipping |
| `dim_13_crossrefs` | Cross-reference quality | Valid internal links, figure/table numbers, `\volref` links |
| `dim_14_impl_link` | Implementation link | Direct correspondence between book equations/algorithms and repo code |
| `dim_15_repro` | Reproducibility | Traceable to executable script, seed, config, and SHA-256 verified data |
| `dim_16_bachelor_fit` | Suitability for Bachelor students | Accessible Papula-style pacing, worked steps, exercises + full solutions |
| `dim_17_reference_fit` | Suitability as scientific reference | Precise contracts, caveats, limits, literature & benchmark rigor |

---

## 5. Eight Reviewer Roles (A-H) and 13-Dimension Scorecard Rubric

### 5.1 Eight Reviewer Roles (2-Pass Protocol in M7)
- **Reviewer A -- Mathematical Reviewer**: Proofs, derivations, DAE index, stability regions, error bounds, no handwaving.
- **Reviewer B -- Didactic Reviewer**: 8-level didactic graph (A-H), Papula pacing, Leitfragen, Merksaetze, Pitfalls, tiered exercises + Appendix E solutions.
- **Reviewer C -- Numerical Software Engineer**: Solver implementations, Gate 2 verification, C++20 contracts, floating-point/root edge cases (`R89-K-01`).
- **Reviewer D -- HPC & Performance Engineer**: Memory layout (AoS/SoA), physical cores (1-2) vs SMT (4), Karp-Flatt, negative speedups, PDES/LBM/calendar benchmarks.
- **Reviewer E -- Scientific Reviewer**: Neutrality of benchmark & SciML/Neural Operator/MPC studies, leakage-free splits, negative results, honest blockers.
- **Reviewer F -- Software Architect**: Clean SoC (`models`/`solvers`/`kernels`/`experiments`/`labs`/`book`), ADRs, backwards compatibility, CI workflows.
- **Reviewer G -- Technical Editor & Illustrator**: Typographic consistency, ASCII->XeLaTeX NFC German orthography, `figure_registry.csv`, visual page audit (`pdftoppm`).
- **Reviewer H -- Bachelor Student Reviewer**: End-to-end readability check, hand calculation reproducibility, clarity of exercises and lab instructions.

### 5.2 13-Dimension Before/After Scorecard Rubric (Target >= 9.0 / 10 per Dimension)

| # | Dimension | Baseline (`f9b70c0`) Evidence Hook | Target >= 9/10 Objective Gate Criterion |
|---|---|---|---|
| 1 | Mathematical quality | `findings/m0_*.csv`, `R89-K-01`, `04.md` terse DAE derivations | `0` open P0/P1 math findings; Gate 2 + Reviewer A Pass 2 sign-off |
| 2 | Didactic quality | Monolith `09.md`/`16.md`, terse `02.md`/`04.md`, missing A-H structure | 100% chapters pass Levels A-H in `didactic_graph.json` + Reviewer B/H Pass 2 |
| 3 | Linguistic quality | Pandoc/Markdown/LaTeX 3-way split, positional `setzen.py` patches | `0` open P0-P3 language findings; Gate 5 NFC text-layer check + Reviewer G/H |
| 4 | Figure quality | Legacy 100 SVGs + separate `studienbuch` PDFs + 3 `docs/figures` | 100% figures in `figure_registry.csv`, Okabe-Ito `style.py`, 0 Gate 5 visual defects |
| 5 | Example quality | Uneven hand calculations across chapters; `11.md` lacks worked numerical example | 100% chapters include Levels D+G worked numerical examples + threaded Leitbeispiele |
| 6 | Exercise quality | Fragmented exercises/solutions across `Grundlagen.md`, `studienbuch`, `docs/lehrbuch` | 100% chapters include Basic/Transfer/Research exercises + complete Appendix E solutions |
| 7 | 3-volume consistency | Single 543-page Pandoc PDF + drifted `kapitel/*.md` + obsolete `studienbuch` | Single canonical TeX source builds Band I, II, III, Gesamtausgabe; 0 broken `\volref` |
| 8 | Solver quality | `roots.py` lacks `EventBracket` resolution guard; several catalog benchmarks not `VALIDATED` | Gate 2 (`numerical`) exit 0; 0 open P0/P1 solver findings; MMS/order/diff/property pass |
| 9 | Software architecture | `Laborquellen.zip` opaque; `setzen.py` hardcoded counts; mixed `c10`/worktree state | Clean SoC across repo, ADRs `ADR-001+`, `ruff` + `reference-suite.yml` green |
| 10 | Test quality | 68 test modules; no MMS/differential/property suite; lab tests trapped in ZIP | All legacy + new verification/lab/SciML/MPC/publication suites pass with skip guards |
| 11 | Performance | Historical cluster data mixed with local runs; no unified physical-core vs SMT harness | Gate 3/4 profiling & physical-core (1-2) vs SMT (4) scaling reports + manifests |
| 12 | Reproducibility | 10 multi-part field archives + `messregister.csv`, but no uniform `TraceabilityManifest` | 100% figures/tables/datasets linked in `traceability/manifest_index.json` + deterministic builds |
| 13 | Scientific rigor | Strong `kapitel/09.md` modal/physics-structured findings, scattered across monoliths | Neutral SciML/MPC/ROM evaluations, leakage-free splits, negative results, honest blocker log |

---

## 6. Six Automated Quality Gates (`scripts/run_quality_gates.py`)

Exit codes: `0` = PASS, `1` = FAIL, `2` = ENV_BLOCKER (missing required local tool/dependency), `3` = SKIPPED_EXTENDED (only valid for Gate 6).

| Gate | Name | Checks Executed | Required Environment | Target / Blocking |
|---|---|---|---|---|
| **Gate 1** | `fast` | `compileall`, `ruff check --no-fix .`, `scripts/check_ascii.py`, `argesim run-suite --profile smoke`, core unit tests, `build_studienbuch.py --check`, `merge_revision_state.py --check` | System `python3` + `ruff` | `< 60 s`; blocking |
| **Gate 2** | `numerical` | Analytical ODE/PDE convergence orders, MMS tests, DAE/Hamiltonian invariants, differential tests (SciPy vs custom solvers), property-based & `brentq`/Zeno root tests, C++20 kernel parity | `python3` + `numpy`/`scipy` + `g++` (optional `casadi` IDAS parity) | Blocking |
| **Gate 3** | `laboratory` | Unpacked `labs/*` source audit, `evaluate.py` + lab tests, `SHA256SUMS`, `Feldpakete.json` via `labs/_shared/field_loader.py`, C++20 compilation (`-std=c++20 -O2 -Wall -Wextra -Werror`), seeded replay | `python3` + `numpy`/`scipy` + `g++` | Blocking |
| **Gate 4** | `scientific` | C01-C22/CP1/CP2 observable validation, SciML/Neural Operator leakage-free & negative-result checks, MPC/Kalman closed-loop stability/constraint tests, physical-core (1-2) vs SMT (4) scaling parity, `verify_traceability.py` | SciML Python (`ARGESIM_SCIML_PYTHON` / `ops-venv312` with `torch` + `neuralop`) | Blocking (exit `2` if `torch` absent) |
| **Gate 5** | `publication` | Canonical XeLaTeX build of Band I, Band II, Band III, Gesamtausgabe; zero XeLaTeX warnings (`Missing character`, `undefined`, `multiply defined`); attachment & TOC verification; NFC German text-layer check; `pdftoppm` visual bounding/clipping/page audit | Docker `argesim-book-toolchain:trixie` (`texlive-xetex` + `PyMuPDF` + `poppler-utils`) or CI TeX stack | Blocking (exit `2` if toolchain absent) |
| **Gate 6** | `extended_research` | Full-grid QSS3/4, large-N PDES scaling, extended Neural Operator sweeps; records hardware/runtime ceilings (`timeout`, RAM) in `gates/extended_research_report.{json,md}` | Dedicated long-run / CI manual dispatch | Non-blocking (exit `3` allowed locally) |

---

## 7. Concrete Resolution of All 22 Mandatory Deliverables (R6)

| ID | Deliverable | Concrete Target Path(s) | Owner | Verification Command |
|---|---|---|---|---|
| **D01** | Revised Band I (Grundlagen) | `docs/ARGESIM_Band_I_Grundlagen.pdf` | M5 | `python3 scripts/run_quality_gates.py --gate publication --volume band1` |
| **D02** | Revised Band II (Solvertechnik) | `docs/ARGESIM_Band_II_Solvertechnik.pdf` | M6 | `python3 scripts/run_quality_gates.py --gate publication --volume band2` |
| **D03** | Revised Band III (Anwendungen) | `docs/ARGESIM_Band_III_Anwendungen.pdf` | M6 | `python3 scripts/run_quality_gates.py --gate publication --volume band3` |
| **D04** | Consistent Gesamtausgabe (3 Volumes + Appendices) | `docs/ARGESIM_SOLVER_STUDY.pdf` | M6 | `python3 scripts/run_quality_gates.py --gate publication` |
| **D05** | Versioned Canonical Book Sources | `book/canonical/**`, `book/masters/*.tex`, `book/build/**` | M5, M6 | `python3 scripts/check_ascii.py` + `python3 scripts/build_studienbuch.py --check` |
| **D06** | New & Improved Scientific Figures | `book/figures/style.py`, `book/figures/band{1,2,3}/**`, `book/figures/figure_registry.csv` | M5, M6 | `python3 scripts/verify_traceability.py --figures` |
| **D07** | Completely Worked-Out Examples | Embedded Level D+G sections in `book/canonical/band{1,2,3}/ch*.tex` + `labs/*/experiments/` | M5, M6 | `python3 scripts/run_quality_gates.py --gate publication` + Reviewer B/H |
| **D08** | Tiered Exercises and Full Solutions | Exercises in `book/canonical/band{1,2,3}/ch*.tex` + `book/canonical/appendices/appE_*.tex` | M5, M6 | `python3 scripts/run_quality_gates.py --gate publication` + Reviewer A/B/H |
| **D09** | Revised Executable Rechenlabore | `labs/**`, `labs/_shared/field_loader.py`, `docs/ARGESIM_Bachelor_Rechenlabor.zip` | M3, M6 | `python3 scripts/run_quality_gates.py --gate laboratory` |
| **D10** | Numerically Verified Solvers | `argesim_benchmarks/solvers/**`, `argesim_benchmarks/kernels/**`, `nsa_devs/**`, `tests/test_{verif,mms,differential}_*.py` | M2, M4 | `python3 scripts/run_quality_gates.py --gate numerical` |
| **D11** | Optimized Repository Architecture | `argesim_benchmarks/**`, `nsa_devs/**`, `labs/**`, `book/**`, `scripts/**`, `tests/**` | M2, M3 | `python3 scripts/run_quality_gates.py --gate fast` |
| **D12** | ADRs and Migration Documentation | `docs/adr/ADR-*.md`, `docs/quality/grand_revision/migration_matrix.md` | M0, M2 | `python3 scripts/check_ascii.py` + Reviewer F |
| **D13** | Alt-Neu Migration Matrix (100% Coverage) | `docs/quality/grand_revision/migration_matrix.{csv,md}`, `book/canonical/appendices/appB_*.tex` | M0, M6 | `python3 scripts/merge_revision_state.py --check` |
| **D14** | Reproducible Benchmark Results | `argesim_benchmarks/experiments/**`, `docs/quality/grand_revision/traceability/manifests/*.json` | M3, M4 | `python3 scripts/run_quality_gates.py --gate scientific` |
| **D15** | Sound Performance Studies | `argesim_benchmarks/{performance,parallel}.py`, `experiments/perf_*.py`, `benchmarks/*` | M3 | `python3 scripts/run_quality_gates.py --gate laboratory` + Gate 4 |
| **D16** | Complete Persistent Finding Database | `docs/quality/grand_revision/findings/m*.csv`, `findings_db.{csv,json}` | M0..M7 | `python3 scripts/merge_revision_state.py --check` (0 open P0-P3) |
| **D17** | Page-by-Page Review Coverage Matrix | `docs/quality/grand_revision/coverage/{baseline_pdf,baseline_sources,revised_canonical}.csv`, `coverage_matrix.csv` | M0, M6, M7 | `python3 scripts/merge_revision_state.py --check` (100% coverage) |
| **D18** | Scientific Traceability Manifests | `docs/quality/grand_revision/traceability/schema.json`, `manifest_index.json`, `manifests/*.json` | M1, M3..M6 | `python3 scripts/verify_traceability.py` |
| **D19** | Automated Quality Gates | `scripts/run_quality_gates.py`, `docs/quality/grand_revision/gates/*.{json,md}` | M1, M7 | `python3 scripts/run_quality_gates.py --all` |
| **D20** | Complete Scientific & Didactic Final Report + 13D Scorecard | `docs/quality/grand_revision/final_report.md`, `scorecard_13d.{json,md}` | M7 | `python3 scripts/merge_revision_state.py --check` + Reviewer A-H Pass 2 |
| **D21** | Open Research Questions & Real Blocker Register | `docs/quality/grand_revision/blockers_and_open_research.md` | M7 | Documented & cross-checked against `findings_db.csv` and Gate 6 |
| **D22** | GitHub Integration & Published Artifacts | Branches `rev/m0`..`rev/m7`, atomic PRs, CI workflows `.github/workflows/*.yml`, GitHub Release | M0..M7 | `gh pr list --state merged`, `gh release view` |
