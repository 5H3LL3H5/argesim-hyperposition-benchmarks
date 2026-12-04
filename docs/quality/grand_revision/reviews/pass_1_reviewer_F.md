# Reviewer F (Software Architect) -- Pass 1 Independent Review

- **Reviewer Role**: Reviewer F (Software Architect)
- **Review Pass**: Pass 1 (Independent Cold-Start Architecture Audit)
- **Branch / Commit**: `rev/m7-reviews-and-release` (`0abdc309b45c080a44cc3f17f577c035aadeddff`)
- **Outputs**:
  - `docs/quality/grand_revision/reviews/pass_1_reviewer_F.md`
  - `docs/quality/grand_revision/findings/m7_pass1_F.csv`
- **Severity Summary**: `P0: 4`, `P1: 4`, `P2: 4`, `P3: 1` (Total: `13` new architectural/cutover findings)

---

## 1. Executive Summary

The repository architecture has achieved a strong foundational separation of concerns across `argesim_benchmarks/` (pure models, zero-dependency core solvers, optional `sciml`/`control` lazy subpackages, C++20 kernels), `nsa_devs/` (HyperTime, 7 event calendars, conservative/optimistic PDES), `labs/` (20 unpacked 11-part executable labs with `labs/_shared/field_loader.py`), `book/` (canonical 3-volume + Gesamtausgabe XeLaTeX tree), and `docs/adr/ADR-001..005`. Core `argesim_benchmarks` and `nsa_devs` maintain zero third-party top-level runtime imports, `pyproject.toml` console scripts (`argesim`, `argesim-cifasis-oracle`) remain intact, and the 7 PR #102 Codex-P2 fixes in `solvers/control/` and `solvers/sciml/` are verified present in source.

However, **release-blocking (P0) and serious (P1) architectural/cutover defects remain** that prevent M7 release sign-off until resolved:

1. **Gate 5 (`publication`) timeout and attachment-stripping hazard (`M7-REVF-001`, P0)**: `docs/quality/grand_revision/gates/publication_report.json` fails with timeouts on `canonical_book_build` (300.1s) and `pdf_visual_text_check_ARGESIM_SOLVER_STUDY` (240.1s). Crucially, `run_quality_gates.py` runs `build_studienbuch.py --verify-pdf` *before* calling `book/build/build_books.py` directly into `docs/` -- if `canonical_book_build` succeeded, it would overwrite `docs/ARGESIM_SOLVER_STUDY.pdf` without embedded lab attachments and invalidate `ARGESIM_Buchstand.json`.
2. **Release audit `scripts/pruefe_studienbuch_befunde.py` fails 3 blocking checks (`M7-REVF-002`, `M7-REVF-003`, `M7-REVF-004`, all P0)**:
   - `R90-K-01` fails (`Probe +1` and `Probe -1` exceed `xtol` by `1/2^55`) because `labs/core_bachelor/experiments/beispiele/ereignis.py` (and `Laborquellen.zip`) was not updated alongside `argesim_benchmarks/solvers/roots.py` (`M2-SOL-001`).
   - `R91-LAB-01` fails on all 3 codano measurement JSONs (`saite_tfno_messung.json` references commit `3aff602d...` lacking `saite_tfno.py` and has `source_script_sha256=None`; `messung.json` and `messung_kapazitaet.json` have `None` commit/hash), and `check_measurement_sources` hardcodes legacy `CODANO` in `git_blob`.
   - `V10-FINDINGS-P0` fails on 9 open P0 findings (`M0-P3-001..006`, `M0-SRC-001..003`); across `findings_db.json`, 84 of 117 findings remain `open` and 17 remain `fixed` rather than `verified`.
3. **`didactic_graph.json` synchronization breakdown (`M7-REVF-005`, P1)**: All 272 `levels_A_to_H_status` entries remain `"planned"` and 27 of 34 `canonical_file` paths do not match actual filenames in `book/canonical/`.
4. **Canonical Band I/II book cross-reference and test-path drift (`M7-REVF-006`, `M7-REVF-007`, P1; `M7-REVF-011`, P2)**: Seven Band II / Appendix E references still cite legacy `Anhang~B.*` instead of `Anhang~C`, and Band I/II chapters cite three nonexistent test paths (`tests/test_verif_dae_rattle.py`, `tests/test_verif_roots_hybrid.py`, `tests/test_nsa_devs.py`).
5. **CI workflow artifact mismatch (`M7-REVF-008`, P1)**: `.github/workflows/studienbuch.yml` runs `--verify-pdf` on pre-committed `docs/` PDFs before building `/tmp/studienbuch`, then uploads `docs/ARGESIM_*.pdf` instead of `/tmp/studienbuch/*.pdf`.

---

## 2. Detailed Architectural Audit by Focus Area

### 2.1 Solver Architecture, Zero-Dep Python >= 3.10 Compatibility, Packaging, and CLI Entrypoints
- **AST Dependency Audit (PASS)**: Scanning top-level imports across all `.py` files in `argesim_benchmarks/` and `nsa_devs/` confirms **zero top-level third-party imports** in core modules. Third-party imports (`numpy`, `scipy`, `torch`, `neuralop`) are isolated inside `argesim_benchmarks/experiments/`, `argesim_benchmarks/solvers/sciml/`, and `argesim_benchmarks/solvers/control/`.
- **Lazy Optional Subpackages (`argesim_benchmarks/solvers/__init__.py`) (PASS)**: PEP 562 `__getattr__` and `__dir__` guard `sciml` and `control` via `importlib.util.find_spec`. `estimators.py:_has_scipy_signal()` guards `scipy` parent existence cleanly before `scipy.signal`.
- **CLI Entrypoints (`pyproject.toml`, `argesim_benchmarks/cli.py`, `oracles/cifasis_adapter.py`) (PASS with P3)**: `argesim` (`list`, `describe`, `run`, `run-suite`, `run-performance`, `oracle`) and `argesim-cifasis-oracle` remain intact. Minor P3 gap (`M7-REVF-013`): `pyproject.toml` `[project.optional-dependencies].dae` omits explicit `"numpy>=1.26,<3"`, even though `solvers/dae.py:172` imports `numpy` alongside `casadi`.
- **PR #102 7 Codex-P2 Threads (VERIFIED IN SOURCE)**: Spot-checks confirm all 7 fixes (`estimators.py` parent-safe `scipy` check and SDA DARE with residual/Schur guards; `mpc.py` original-`u_seq` Dykstra init and `c_dist @ d_hat` output offset; `crane_c13.py` shadow observer `observe_only` with applied control; `sciml_operator_study.py` 4-way split with disjoint `conformal_cal`; `sciml/operators.py` hard `torch.where` fallback sanitizing `NaN/Inf`) are present in source and logged as `verified` in `findings/m4_sciml_mpc.csv`.

### 2.2 ADRs (`docs/adr/ADR-001..005`) and Modularity
- **ADR-001 (Three-Volume LaTeX)**: Canonical masters (`book/masters/{band1_grundlagen,band2_solvertechnik,band3_anwendungen,gesamtausgabe}.tex`) exist and compile to `docs/ARGESIM_{Band_I_Grundlagen,Band_II_Solvertechnik,Band_III_Anwendungen,SOLVER_STUDY}.pdf` (162, 166, 172, 464 pages respectively). Cutover of legacy `setzen.py` and `build_solver_study.py` remains incomplete (`M7-REVF-012`).
- **ADR-002 (Model/Solver/Kernel Separation)**: `argesim_benchmarks/{ivp,runtime,hybrid,pde}.py`, `models/`, `solvers/`, `kernels/{cavity_d2q9,gruppen_qss34,rhs_vertrag,calendar_bench}.cpp`, and `nsa_devs/{hypertime,scheduler,calendars,pdes,convergence}.py` cleanly match the target architecture.
- **ADR-003 (20 Executable Labs + Field Loader)**: All 20 labs under `labs/` satisfy the 11-part directory contract, `labs/_shared/field_loader.py --verify` checks the 10 multi-part archives in `Feldpakete.json` (~251 MB), and all 20 `results/SHA256SUMS` files match disk contents. However, `run_quality_gates.py --gate laboratory` does not verify `SHA256SUMS` digests at runtime (`M7-REVF-010`), and `build_studienbuch.py` still overlays files from `docs/lehrbuch/gesamtausgabe/rechenlabor/` (`M7-REVF-012`).
- **ADR-004 (SciML & MPC Rigor)**: `solvers/sciml/` and `solvers/control/` enforce leakage-free splits, classical baselines, and `TraceabilityManifest` emission (`38` records verified in `traceability/manifest_index.json`).
- **ADR-005 (6 Quality Gates)**: Gate 1 (`fast`, 15.7s), Gate 2 (`numerical`, 29.4s), Gate 3 (`laboratory`, 63.5s), Gate 4 (`scientific`, 28.6s), and Gate 6 (`extended_research`, exit 3) are properly separated for the 2-core / 4-thread host; Gate 5 (`publication`) fails (`M7-REVF-001`).

### 2.3 Quality Gates, Packaging, and Release Audit Risk Inspection
- **`scripts/run_quality_gates.py` Gate 5 (`publication`) (`M7-REVF-001`, P0)**:
  - `publication_report.json` records `status: FAIL` (`exit_code: 1`, `duration_s: 940.63`): `canonical_book_build` timed out at `300.1s` and `pdf_visual_text_check_ARGESIM_SOLVER_STUDY` timed out at `240.1s`.
  - Architectural interaction hazard: `run_publication_gate` verifies `docs/ARGESIM_SOLVER_STUDY.pdf` attachments via `build_studienbuch.py --verify-pdf` *before* running `book/build/build_books.py`, which writes raw un-packaged PDFs directly to `docs/`, overwriting `ARGESIM_SOLVER_STUDY.pdf` without embedded attachments and breaking `ARGESIM_Buchstand.json`.
- **`scripts/build_studienbuch.py` & `.github/workflows/studienbuch.yml` (`M7-REVF-008`, P1; `M7-REVF-012`, P2)**:
  - `build_studienbuch.py --check` currently passes (`0abdc309...`) only because `canonical_book_build` timed out before overwriting `docs/ARGESIM_SOLVER_STUDY.pdf`.
  - `studienbuch.yml:115-150` verifies pre-existing `docs/` PDFs before building `/tmp/studienbuch` and then uploads pre-existing `docs/` files rather than `/tmp/studienbuch`.
- **`scripts/pruefe_studienbuch_befunde.py` (`M7-REVF-002..004`, P0; `M7-REVF-009`, P2)**:
  - Read-only audit (`PdfReader`) returns `pass: 36, fail: 3, error: 0, manual: 120`, failing on `R90-K-01`, `R91-LAB-01`, and `V10-FINDINGS-P0`.
  - `INPUTS` includes `docs/quality/grand_revision`, causing `checkout_commit()` to reject any tree with newly generated `gates/*_report.*` files.
  - `R90-PDF-01` checks only `ARGESIM_SOLVER_STUDY.pdf`, omitting Band I-III standalone PDFs.
- **`scripts/check_ascii.py` & `scripts/merge_revision_state.py` (PASS)**:
  - `fast_report.json` confirms `check_ascii.py` passes (2,209 files checked, 317 legacy allowlisted) and `merge_revision_state.py --check` passes (8 finding fragments, 5 coverage fragments, 6 traceability fragments, 3 figure registries).

### 2.4 `didactic_graph.json` Synchronization (`M7-REVF-005`, P1)
- All 34 chapters x 8 levels (`272` entries) in `docs/quality/grand_revision/didactic_graph.json` remain `"planned"`.
- `27` of `34` `canonical_file` paths in `didactic_graph.json` do not match the actual files on disk under `book/canonical/band{1,2,3}/` (for example, `ch12_ode_implementierung.tex` vs actual `ch12_ode_solver_adaptiv.tex`). Note also that `TestDidacticGraph` in `tests/test_grand_revision_infra.py` validates DAG symmetry and acyclicity but does not assert `canonical_file` existence on disk.

### 2.5 Band II Book-to-Code Alignment (`ch11`..`ch22`, `appC`) vs Python/C++20 Codebase
- **Note on actual filenames**: The canonical Band II architecture and interface chapters are `book/canonical/band2/ch11_softwarearchitektur.tex` and `ch12_ode_solver_adaptiv.tex` (not `ch11_architektur_solver_software.tex` / `ch12_modell_solver_schnittstellen.tex`), and C++20 kernels reside in `argesim_benchmarks/kernels/`.
- **Verified aligned**: `ch11_softwarearchitektur.tex` accurately documents `InitialValueProblem` (`__post_init__`, `evaluate`, `_record_step`, `_stop_after_step`), `IntegrationResult`, `SolverStats`, `solve_ivp`, `normalise_solver_name`, `_configured_options`, `merge_integration_results`, `HybridMode`/`StateEvent`/`HybridReset`/`HybridEventRecord`, and `rhs_vertrag.cpp` (`std::span<const double>`, `AllocGuard`). `ch12`..`ch22` accurately reflect `explicit.py`, `embedded23.py`, `_jacobian.py`, `dae.py`, `roots.py`, `qss.py`, `advanced_qss.py`, `backward_qss.py`, `mixed_qss.py`, `nsa_devs/{hypertime,scheduler,calendars,pdes}.py`, `parallel.py`, and `kernels/{cavity_d2q9,gruppen_qss34,calendar_bench}.cpp`.
- **Detected drifts**:
  - `M7-REVF-006` (P1): Stale `Anhang~B.*` cross-references in `ch11` (lines 77, 189), `ch12` (lines 127, 340), `ch14` (line 56), `ch15` (lines 37, 40), and `appE_band2_p1_loesungen.tex` (line 127) point to `Anhang~B` instead of `Anhang~C` (`appC_beweise_vertraege.tex`).
  - `M7-REVF-007` (P1): `ch08`, `ch14`, `ch15`, `ch16`, and `ch21` cite nonexistent test files (`tests/test_verif_dae_rattle.py`, `tests/test_verif_roots_hybrid.py`, `tests/test_nsa_devs.py`) and glob shorthand `labs/kavitaet_*`.
  - `M7-REVF-011` (P2): `ch11:25` cites `rattle` (actual symbols: `rattle_circle_step`, `solve_rattle_pendulum`); `ch13:90` cites unqualified `newton.py`; `appC:342-357` shows an outdated `std::span<const double, 1>` `rhs_vertrag.cpp` listing.

### 2.6 Legacy Manuscript (`Kapitel 16`, `Anhaenge`) and `migration_matrix.csv`
- `docs/quality/grand_revision/migration_matrix.csv` contains 574 rows (`374` `legacy_subsection` rows from `lehrbuch_numerische_simulation.md`, `100` figures, `24` benchmarks, `23` `gesamtausgabe/kapitel/*.md`, `20` `studienbuch/kapitel/*.tex`, `20` `rechenlabor` units, `13` `docs/lehrbuch/*.md`), all marked `migrated` (`565`) or `merged` (`9`).
- Cross-checking `Kapitel 16` (`L8516-L9080`) and `Anhaenge A-D` + `Quellen und Rechenstand` (`L9901-L12143`) confirms structural migration into `book/canonical/band2/ch22`, `band3/ch27..ch30`, and `appendices/appB..appF` (`appB` 24 benchmark sheets, `appC` 456-matrix + proofs + Gronwall + contracts, `appD` operator tables, `appF` hardware/toolchain/preprint register), with remaining content closure tracked in open `m0_*` findings (`M7-REVF-004`).

---

## 3. Verification Commands Executed (Read-Only)

- `python3 scripts/build_studienbuch.py --check` -> PASS (`exit 0`, HEAD `0abdc309b45c080a44cc3f17f577c035aadeddff`).
- `scripts/pruefe_studienbuch_befunde.py:run_audit` (via read-only Python probe with `pypdf`) -> `pass: 36, fail: 3, error: 0, manual: 120` (`R90-K-01`, `R91-LAB-01`, `V10-FINDINGS-P0` FAIL).
- `ast` top-level import scan on `argesim_benchmarks/` and `nsa_devs/` -> 0 third-party imports in core packages.
- `labs/*/results/SHA256SUMS` digest verification across all 20 labs -> 20/20 clean on disk (`bad_sums=[]`), but unverified by Gate 3 runtime.
- `didactic_graph.json` path & status audit -> 272/272 `"planned"`, 27/34 `canonical_file` paths missing on disk.
- Canonical `.tex` path & `\bookfigure` audit across Band I, II, III, and Appendices -> 6/6 `\bookfigure` targets present; 3 nonexistent test paths + 1 glob shorthand + 7 stale `Anhang~B` cross-refs found.
