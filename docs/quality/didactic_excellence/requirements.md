# ARGESIM v11.0 Requirement-by-Requirement Traceability Matrix (`requirements.md`)

- **Source Provenance**:
  - `INITIAL_SECTIONS_0_20.md` (SHA-256 `97b7408736ba7776cadc00e9bec5b3ad6ac02410523023d2dd0adc10741cc285`)
  - `ORIGINAL_REQUEST.md` (SHA-256 `31d0bda00ab4959e42d4d0ff008923f2f48f8dea1abe3494a0cdfadf41448330`)
  - **Source Completeness Audit**: 100% of original Sections 0 through 21 and condensed requirements R1 through R8 were recovered from `INITIAL_SECTIONS_0_20.md` and `ORIGINAL_REQUEST.md` with zero omitted sections. No external private requirements or unverified source claims are invented. Only the historical `M6-BOOK-004` external upstream data gap (C18 original 100 Hz recordings) remains unavailable and is recorded as a documented external blocker.

---

## 1. Master Traceability Matrix (Sections 0-21 & R1-R8)

| Req ID | Source Section(s) | Requirement Summary | Owning Milestone(s) | Persistent Artifact(s) | Verification Gate / Authority |
|---|---|---|---|---|---|
| `REQ-00` | Sec 0, R1 | End-to-end v11.0 implementation, verification, integration, publication; preserve 3-volume separation; change macrostructure only if demonstrably better; preserve M0-M7 contracts | M8-M14 | `mission.md`, `requirements.md`, `book/canonical/**` | `test_grand_revision_infra.py`, `Success Auditor` |
| `REQ-01` | Sec 0, R1 | Synchronize & verify actual `main` HEAD (`97a2016`), counts, PDFs, labs, SVGs, `M6-BOOK-004`, PR `#106` (`92256ae`); recover requirements honestly | M8 (WP-M8-01, WP-M8-03) | `baseline.json`, `decisions/pr106_reconciliation.md`, `requirements.md` | `Auditor`, `W09` |
| `REQ-02` | Sec 1 (1.1-1.3), R2 | Native Antigravity multi-agent orchestration (`/teamwork`, `/boost`, `/swarm`, `/run-workflow`, `/goal`, `/plan`, `/browser`), CLI probe & custom agents in `.agents/agents/*.md`, model allocation, honest `Integrity mode: development` + compensating controls | M8 (WP-M8-01) | `.agents/agents/*.md`, `agent_registry.json`, `decisions/integrity_mode.md` | CLI probe (`agy --add-dir ... --agent ...`), `Auditor` |
| `REQ-03` | Sec 2 (2.1) | Strict separation among 6 production/integration teams (Author I-III, Visual, Lab, Integration) and reviewers; Orchestrator never suppresses findings | M8-M14 | `file_ownership.json`, `execution_plan.yaml`, `.agents/agents/*.md` | `Auditor`, `Critic` |
| `REQ-04` | Sec 3 | 12 persistent read-only Specialist Reviewers (`A`-`L`) producing structured findings rather than silent edits (`Reviewer I` mandatory) | M8-M14 | `.agents/agents/reviewer_{a..l}_*.md`, `reviews/` | `W01`, `W02`, `W05`-`W08`, `Auditor` |
| `REQ-05` | Sec 4 | Native Teamwork adversarial roles (`Sentinel`, `Project Orchestrator`, `Explorers`, `Workers`, `Critic`, `Challenger`, `Auditor`, `Success Auditor`) | M8-M14 | `.agents/agents/{critic,challenger,auditor,success_auditor}.md`, `gates/` | `Pass 3+`, `Success Auditor` |
| `REQ-06` | Sec 5 | Verify `v10.0` claims on actual HEAD; do NOT reuse `9.68/10`; investigate `DID-001`..`DID-006`; keep `DID-006` completion boundaries explicit | M8-M14 | `baseline.json`, `findings/`, `figure_audit/`, `release_report.md` | `W01`, `W05`, `G-DID-01`..`08`, `Auditor` |
| `REQ-07` | Sec 6 (6.1-6.2), R3 | Full M8 audit: read 100% of Band I-III, Appendices, Gesamtausgabe (source + rendered PDF) page-by-page; score 15 Didactic Sufficiency criteria; 10-field persistent coverage | M8 (WP-M8-04) | `coverage/m8_*.json`, `coverage_index.json`, `findings/m8_*.json`, `reviews/m8_*.md` | `W01`, `W08`, `Critic`, `Auditor` |
| `REQ-08` | Sec 7 (7.1-7.2), R4 | Complete 14-stage substantive continuity for `LB-01`..`LB-09` (`LB-09` family traceability); 15-field canonical specs; 9 consistent visual learning maps | M9 (WP-M9-01..04) | `leitbeispiele/LB-01..LB-09.json`, `book/figures/*/generate_map_figures.py`, `book/canonical/**` | `W02` (`Reviewer I`), `G-DID-04`, `Challenger` |
| `REQ-09` | Sec 7.3, R4 | Full `LB-05` (Crane / `C13`) thread across Band I (sketch, FBD, Lagrange, ODE/DAE, linearization, equilibria), Band II (model fn, solvers, QSS, events, ZOH, verification), Band III (observability, Kalman, LQR, MPC, offset-free, NO surrogate + fallback) | M9 (WP-M9-02..04) | `leitbeispiele/LB-05.json`, `ch02/04/08/09`, `ch11/14/15/17`, `ch32/33/34` | `W02` (`Reviewer I`), `Reviewer A/B/C`, `G-DID-04` |
| `REQ-10` | Sec 8 (8.1-8.5), R5 | Papula-inspired natural German voice (no copying); genesis of math ideas; non-mechanical 8-level `A`-`H`; all 46 priority topics + `/boost` escalations; RK & QSS1-4/LIQSS (coupled hand example + event calendar) narratives | M10 (WP-M10-01..04) | `book/canonical/band{1,2,3}/*.tex`, `appE*.tex`, `mathematical_reconstruction/*.json` | `W01`, `W03`, `G-DID-01`, `G-DID-02`, `G-DID-07` |
| `REQ-11` | Sec 8.6, R5 | Neural Operators (`DID-004`): progressive bridge + FNO integral operator + tensor walkthroughs + individual explanations & diagrams for all 10 families (`FNO`..`Physics-structured`) + published vs local prototype distinction across 10 axes | M10 (WP-M10-03), M11 (WP-M11-04) | `book/canonical/band3/ch30_neural_operators.tex`, `ch29/ch31`, `book/figures/band3/` | `W01`, `W05`, `Reviewer A/E/G/J/K` |
| `REQ-12` | Sec 9 (9.1-9.6), R6 | Extensive visual engineering: 15 figure categories; 53 priority figure concepts (sequential where multi-step); vector-preferred Okabe-Ito print-legible style; `DID-001` audit of all 114 legacy SVGs; 12-field registry; PDF reading-size inspection | M11 (WP-M11-01..05) | `figure_audit/legacy_svg_audit.json`, `figure_audit/figure_registry_v11.json`, `book/figures/**` | `W05` (`Reviewer G` + `L`), `W08`, `G-DID-05`, `G-DID-08` |
| `REQ-13` | Sec 10 | No page cap (650/900+ OK); orientation ranges (`150`-`250` figs, `100`-`150` examples, `180`-`250` exercises, `9` threads) NOT quotas; no telegraphic prose or AI filler | M10-M12 | `book/canonical/**` | `Reviewer B`, `Reviewer K`, `G-DID-07` |
| `REQ-14` | Sec 11 (11.1-11.2), R7 | Audit all 20 labs (read full code, isolated execution, math contracts, learning objectives); build 18+ 10-element mini-experiments (`labs/_mini_experiments/`); execute blind `W03` proof & `W04` algorithm reconstruction (without solver source access) | M12 (WP-M12-01..03) | `laboratory_audit/*.json`, `labs/_mini_experiments/**`, `mathematical_reconstruction/`, `algorithm_reconstruction/` | `W03`, `W04`, `W06`, `G-DID-02`, `G-DID-03`, `G-DID-06`, Gate 3 |
| `REQ-15` | Sec 12 | Persistent executable workflows `W01`-`W10` in `tools/review_workflows/` with JSON Schema outputs, parallel/sequential stages, worktree isolation | M8 (WP-M8-02), M8-M14 | `tools/review_workflows/w01..w10_*.py`, `tests/test_v11_workflows_and_state.py` | `test_v11_workflows_and_state.py`, `Auditor` |
| `REQ-16` | Sec 13 | Structured 23-field finding JSON Schema (`findings/schema.json`), `P0`-`P3` severities, 9 lifecycle states (`discovered`..`blocked`), `fixed != verified`, isolation from `grand_revision/findings_db.json` until closure | M8 (WP-M8-01), M8-M14 | `findings/schema.json`, `findings/*.json`, `findings_db_v11.json` | `W07`, `pruefe_studienbuch_befunde.py`, `Auditor` |
| `REQ-17` | Sec 14 | 8-field work packages in `execution_plan.yaml`; disjoint file ownership; git worktrees; single integration authority; fresh reviewer contexts | M8-M14 | `execution_plan.yaml`, `file_ownership.json`, `progress.json` | `Project Orchestrator`, `Auditor` |
| `REQ-18` | Sec 15 (15.1), R8 | Independent Pass 1, Pass 2, Pass 3+ (extra passes while findings remain), `/boost` disputes, `Critic`, `Challenger`, `Auditor`, `Success Auditor`; gates `G-DID-01`..`G-DID-08` | M13 (WP-M13-01..03) | `reviews/`, `gates/G-DID-01..08.json`, `tools/review_workflows/run_didactic_gates.py` | `Pass 1-3+`, `G-DID-01`..`08`, `Success Auditor` |
| `REQ-19` | Sec 16 | Zero regressions in Gates 1-5; recalculate examples; re-run affected studies; preserve negative results; hardware-aware serialized compute (`2` physical cores, `7.62` GiB RAM, `OMP_NUM_THREADS=1`) | M8-M14 | `scripts/run_quality_gates.py`, `evidence/`, `decisions/integrity_mode.md` | Gates 1-5 PASS, `Reviewer D/E/L` |
| `REQ-20` | Sec 17, R8 | Atomic branches/PRs; PR `#106` & Codex P2 resolved; GitHub sync respecting permissions; all 12 deliverable classes published from single verified release commit + `release_report.md` | M14 (WP-M14-01..02) | `docs/ARGESIM_*.pdf`, `docs/*.zip`, `docs/ARGESIM_Buchstand.json`, `scripts/build_studienbuch.py`, `release_report.md` | `W10`, `pruefe_studienbuch_befunde.py --strict`, `Success Auditor` |
| `REQ-21` | Sec 18-21 | Persistent state tree under `docs/quality/didactic_excellence/`; M8-M14 completion gated by DoD; verbatim Sections 20 & 21 enforced | M8-M14 | `docs/quality/didactic_excellence/**` | `test_v11_workflows_and_state.py`, `Success Auditor` |

---

## 2. Sub-Matrix: Known Findings (`DID-001`..`006`), Workflows (`W01`-`W10`), and Gates (`G-DID-01`..`08`)

### 2.1 Known Priority Findings (`DID-001`..`DID-006`)
- `DID-001` -> `WP-M8-04` (audit), `WP-M11-01..05` (114 SVGs & redesign) -> `W05`, `G-DID-05`
- `DID-002` -> `WP-M8-04` (spot-check confirmed on `97a2016`), `WP-M9-01..04` (`LB-01`..`09` + full `LB-05`) -> `W02`, `G-DID-04`
- `DID-003` -> `WP-M8-04` (15-criterion audit), `WP-M10-01..04` (46 topics + narratives) -> `W01`, `W03`, `G-DID-01`, `G-DID-02`
- `DID-004` -> `WP-M8-04` (confirmed `ch30:78-102`), `WP-M10-03` & `WP-M11-04` (10 NO families) -> `W01`, `W05`, `G-DID-01`, `G-DID-05`
- `DID-005` -> `WP-M8-01` (`baseline.json`), `WP-M12-03` (`W03`/`W04`), `WP-M13-01..03` (Pass 1-3+) -> `G-DID-02`, `G-DID-03`, `Auditor`
- `DID-006` -> `WP-M8-01` (`baseline.json`), `WP-M10-03` / `WP-M14-01` (`release_report.md`) -> `Reviewer E`, `Reviewer L`, `Auditor`

### 2.2 Persistent Workflows (`W01`-`W10`) & Didactic Gates (`G-DID-01`..`G-DID-08`)
- `W01` (`w01_full_chapter_audit.py`) -> `M8`, `M10`, `M13` -> `G-DID-01`, `G-DID-07`
- `W02` (`w02_leitbeispiel_continuity.py`) -> `M8`, `M9`, `M13` -> `G-DID-04`
- `W03` (`w03_mathematical_reconstruction.py`) -> `M10`, `M12`, `M13` -> `G-DID-02`
- `W04` (`w04_algorithm_reconstruction.py`) -> `M12`, `M13` -> `G-DID-03`
- `W05` (`w05_figure_audit.py`) -> `M8`, `M11`, `M13` -> `G-DID-05`
- `W06` (`w06_laboratory_audit.py`) -> `M12`, `M13` -> `G-DID-06`
- `W07` (`w07_review_fix_reverify.py`) -> `M8`-`M13` -> All finding closures (`P0`-`P3`)
- `W08` (`w08_pdf_page_audit.py`) -> `M8`, `M11`, `M13`, `M14` -> `G-DID-08`
- `W09` (`w09_incremental_main_review.py`) -> `M8` (PR `#106`), `M9`-`M14` PR diffs -> Regression control
- `W10` (`w10_final_release_acceptance.py`) -> `M14` -> Final `release_verdict.json` & Section 20 DoD
