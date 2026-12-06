# ARGESIM v11.0 Persistent Mission Specification (`mission.md`)

- **Project**: "Numerische Simulation dynamischer Systeme" (Christian Stenzel)
- **Repository**: `https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks`
- **Target Release**: `v11.0` Didactic Excellence, Scientific Depth and Visual Engineering Revision (Milestones `M8`-`M14`, continuing `v10.0` Grand Revision `M0`-`M7`)
- **Starting Point**: Verified GitHub `main` HEAD `97a2016bbbf13f758e0ccdfeb949046bf82ff0ab` (`book-v10.0`), plus mandatory reconciliation of open PR `#106` (`origin/docs/band1-entry-revision`, `92256aef15b7c61366984834970d7fbbd776f316`)
- **Source Provenance**:
  - `INITIAL_SECTIONS_0_20.md` (archived verbatim Sections 0-20 received `2026-12-04T10:57:09Z`): SHA-256 `97b7408736ba7776cadc00e9bec5b3ad6ac02410523023d2dd0adc10741cc285`
  - `ORIGINAL_REQUEST.md` (condensed R1-R8 index + verbatim Sections 20-21 + post-approval follow-up received `2026-12-04T17:12:18Z` / `17:12:30Z`): SHA-256 `31d0bda00ab4959e42d4d0ff008923f2f48f8dea1abe3494a0cdfadf41448330`
  - **Retention Audit**: 100% of Sections 0-21 are recovered with zero missing sections. Non-ASCII typography in source prompts (German umlauts/en-dashes) is represented in pure 7-bit ASCII per `scripts/check_ascii.py` and `/home/lstenzel/AGENTS.md`; in verbatim Sections 20 and 21 below, ONLY the single `U+2013` en-dash in `M8<U+2013>M14` (Section 21) is normalized to ASCII `--` (`M8--M14`).

---

## Section 0. Project Mission and Execution Contract

Transform the existing three-volume scientific textbook into an exceptionally well-written, mathematically rigorous, visually outstanding, and genuinely teachable undergraduate engineering textbook. This is an **end-to-end implementation, verification, integration, and publication mission**, NEVER a planning-only, review-only, or advisory task.

Architectural and continuity rules:
1. **Preserve Three-Volume Conceptual Separation**:
   - **Band I**: *Mathematische Modellierung und numerische Loesungsverfahren* (`book/canonical/band1/ch01`..`ch10`).
   - **Band II**: *Simulationsalgorithmen, Solverarchitekturen und Hochleistungsrechnen* (`book/canonical/band2/ch11`..`ch22`).
   - **Band III**: *Anwendungen, Vergleichsstudien und lernbasierte Simulationsverfahren* (`book/canonical/band3/ch23`..`ch34`).
   - **Combined Edition (Gesamtausgabe)**: `book/masters/gesamtausgabe.tex` (`docs/ARGESIM_SOLVER_STUDY.pdf`) integrating Bands I-III and shared Appendices `A`-`F`.
2. **Authorized Macrostructure Improvements Only When Demonstrably Better**: Macrostructure, chapter structure, section organization, didactic dependencies, and repository layout may be changed whenever demonstrably better for comprehension, never merely for refactoring's own sake.
3. **Continuity**: All previous `v10.0` scientific, numerical, software-engineering, reproducibility, and publication requirements remain applicable. Preserve PR `#106` valid work and reconcile before conflicting Band I edits.

---

## Section 1. Native Antigravity Multi-Agent Orchestration and Integrity Policy

Use actual native Antigravity multi-agent capabilities rather than simulating multiple roles inside one ordinary response. Delegate substantive work to separate agent sessions with independent contexts and maintain a persistent plan with explicit milestone dependencies, ownership, verification, and evidence.

### 1.1 Native Commands & Fallback Execution Mapping
- **`/teamwork`**: Project-level execution and coordination across `M8`-`M14`, preventing overlapping edits and preserving state across context resets. *Execution*: Active Teamwork run `b992c7f5-4a8b-4222-8eae-148b47762895` + `docs/quality/didactic_excellence/`.
- **`/boost`**: Adversarial deep reasoning for difficult mathematical, numerical, or algorithmic problems. **17 Mandatory Escalation Candidates**:
  1. Mathematical derivations with uncertain assumptions
  2. Convergence proofs
  3. Stability proofs
  4. QSS1-QSS4 correctness
  5. LIQSS and mLIQSS
  6. Quantization error bounds
  7. DAE index reduction
  8. RATTLE correctness
  9. Event localization and root isolation
  10. Conservative and optimistic PDES
  11. Time Warp causality
  12. Lattice-Boltzmann consistency
  13. Neural Operator mathematical formulations
  14. Physics-structured operators
  15. Observability and controllability
  16. Kalman-filter derivations
  17. MPC feasibility, stability, and disturbance rejection
  *(Rule: A difficult mathematical claim must not be accepted solely because the original authoring agent considers it correct. Where nested `/boost` is unsupported in subagents, execute dedicated adversarial deep-reasoning subagent loops and/or `agy --add-dir <repo> --effort xhigh` calls and log raw outputs.)*
- **`/swarm`**: Broad parallelizable tasks with disjoint ownership (chapter reviews, Leitbeispiel audits, figure inventory/reviews, literature verification, lab audits, cross-reference checks, exercise/solution verification, benchmark coverage). *Execution*: Parallel `invoke_subagent` / `agy -p` batches paired with independent verifiers.
- **`/run-workflow`**: Persistent executable multi-agent review workflows (`W01`-`W10`) in `tools/review_workflows/` using structured JSON Schema outputs, parallel independent stages, sequential dependent stages, and git worktree isolation for concurrent edits.
- **`/goal`**: Goal-driven execution for bounded milestones until DoD is verified or a genuine blocker is identified (never bypassing permissions, hardware constraints, or independent verification).
- **`/plan`**: Milestone planning, conceptual dependencies, restructuring, figure design, software migration (intermediate artifact only).
- **`/browser`**: Source/DOI verification and visual inspection of rendered textbook pages/figures (`render_pdf_pages.py` PNGs + `read_file`, plus `search_web` where appropriate).
- **Custom Subagents (`.agents/agents/`)**: Defined in verified Antigravity Markdown format (`name`, `description`, `subagent`, `mainAgent`, `tools`, `# System Prompt`) without inventing unsupported fields, empirically probed via `agy --add-dir <repo> --agent <name>`.

### 1.2 Command Availability & Provenance Rule
If nested slash-command invocation is unsupported inside a subagent runtime, fall back to native subagent delegation (`invoke_subagent`) or CLI (`agy --add-dir <repo> --agent ...`), produce ready-to-run commands for any external invocation, and NEVER claim a command or agent executed unless raw execution evidence exists.

### 1.3 Model Allocation & Integrity Mode
- **Strongest Reasoning Tier** (`claude-opus-5-5-high`, `gemini-4-neon-xhigh`, `gemini-4-hydrogen-xhigh`, `gemini-pro-orchestrator-neon`): mathematical proofs, scientific criticism, didactic evaluation, architecture decisions, complex numerical algorithms, and final independent acceptance.
- **Efficient Executor Tier** (`gemini-4-carbon-medium`, `claude-sonnet-5-5-medium`): file inventory, mechanical migrations, formatting, routine test execution, figure generation from verified specs, metadata processing, low-risk checks.
- **Cross-Model Preference**: Assign reviewer models distinct from the authoring model wherever supported; document any unavailability/substitution and compensate with additional independent verification.
- **Integrity Mode**: Recorded launch mode is `Integrity mode: development` (`decisions/integrity_mode.md`), documented honestly with strict compensating independent-verification controls (read-only tool restriction `tools: [read_file]`, CLI `--sandbox --mode plan`, blind `W03`/`W04`, adversarial `Critic`/`Challenger`/`Auditor`/`Success Auditor`).

---

## Section 2. Organizational Structure & Six Production/Integration Teams

Strict separation between authors, implementers, reviewers, and release authorities: an authoring agent MUST NOT be its own acceptance authority, and the Project Orchestrator MUST NOT suppress valid reviewer findings.

1. **Author Team I - Mathematical Foundations**: Band I, mathematical foundations, physical modeling, mathematical derivations, geometric interpretation, numerical analysis, fully worked examples, Bachelor-level accessibility.
2. **Author Team II - Solver Engineering**: Band II, solver algorithms, math-to-algorithm transformation, Python reference implementations, C/C++20 implementation details, data structures, scheduling, parallel simulation, numerical verification, performance engineering.
3. **Author Team III - Applications and Scientific Research**: Band III, ARGESIM benchmarks, comparison studies, Neural Operators, physics-structured models, model reduction, state estimation, MPC, disturbance rejection, scientific interpretation.
4. **Visual Engineering Team**: Physically correct system sketches, geometrical explanations, mathematical principle diagrams, step-by-step algorithm illustrations, software architecture diagrams, scientific result figures, consistent cross-volume visual language.
5. **Computational Laboratory Team**: Executable learning experiments, Rechenlabore, mathematical model consistency, reference solutions, numerical tests, performance measurements, student-facing instructions, reproducibility.
6. **Integration and Publication Team**: Single integration authority for Git integration, canonical sources, cross-volume references, PDF generation, versioning, publication artifacts, CI, and automated quality gates.

---

## Section 3. Twelve Independent Read-Only Specialist Reviewers

All 12 reviewers are persisted in `.agents/agents/reviewer_{a..l}_*.md`, operate initially in read-only mode (`tools: [read_file]`), and produce structured findings rather than silently modifying artifacts:

- **Reviewer A - Mathematical Rigor**: Evaluates mathematical definitions, assumptions, theorems, proofs, derivations, convergence, stability, existence/uniqueness, error estimates, mathematical consistency, units/dimensions. Independently reconstructs important proofs, escalates difficult/disputed results via `/boost`, and rejects unsupported generalizations.
- **Reviewer B - Didactic Excellence**: Experienced university lecturer and textbook reviewer; evaluates motivation, conceptual development, prerequisites, explanation depth, mathematical/geometric intuition, cognitive load, learning progression, examples, exercises, transitions, typical misunderstandings, Bachelor-level accessibility. Rejects mechanical A-H checkboxing.
- **Reviewer C - Numerical Software Correctness**: Evaluates mathematical method contracts, solver implementation, coefficients, indexing, floating-point behavior, event handling, error control, determinism, numerical robustness, independent reference tests, regression tests, convergence tests. Uses `/boost` for nontrivial solver defects.
- **Reviewer D - Performance and HPC**: Evaluates algorithmic complexity, actual runtime, profiling, memory usage, cache effects, parallel efficiency, partitioning, scheduling, communication, negative speedups, benchmark fairness. Distinguishes physical cores, logical CPUs, threads, and processes; never infers performance from complexity alone.
- **Reviewer E - Scientific Methodology**: Evaluates scientific hypotheses, experimental design, reference methods, comparison fairness, statistical evidence, generalization, data leakage, negative results, limits of scientific conclusions. Ensures conclusions follow from actual experimental evidence.
- **Reviewer F - Software Architecture**: Evaluates repository organization, module boundaries, dependencies, interfaces, contracts, maintainability, extensibility, testability, compatibility, architectural decisions; prevents unnecessary refactoring and overengineering.
- **Reviewer G - Visual Engineering**: Independently evaluates every figure for mathematical/physical correctness, didactic usefulness, visual hierarchy, legibility, appropriate abstraction, axis labels, units, legends, color consistency, print suitability, accessibility, figure-text relationship. Rejects pretty-but-ineffective figures; identifies missing illustrations.
- **Reviewer H - Bachelor Student Reconstruction**: Adopts strictly the perspective of a student with only documented prerequisites (no unexplained expert leaps); attempts to follow derivations, recalculate numerical examples, interpret figures, implement algorithms, execute laboratories, select methods, and explain conclusions; logs every knowledge gap; explicitly distinguishes simulated reconstruction from empirical human-student testing.
- **Reviewer I - Leitbeispiel Continuity (Mandatory)**: Independently verifies all nine recurring examples in actual chapter prose (never frontmatter tables, titles, cross-references, metadata, or `didactic_graph.json` alone) across phenomenon -> modeling -> solver -> experiments -> application; catches missing links, inconsistent assumptions, notation drift, and undocumented parameter changes.
- **Reviewer J - Literature and Research Integrity**: Verifies source existence, bibliographic metadata, original publications, DOI, publication year, attribution, claim-to-source support, distinction between established methods and research prototypes, current research status; rejects fabricated citations.
- **Reviewer K - Language and Editorial Quality**: Experienced German-language scientific textbook editor; evaluates explanatory prose quality, natural German language, terminology, sentence structure, narrative coherence, precision, readability, unnecessary compression, excessive jargon, repetition, cross-volume consistency; rejects AI telegram prose, formula collections, and superficial summaries.
- **Reviewer L - Reproducibility and Traceability**: Independently verifies actual test execution, actual laboratory execution, measurement data provenance, experiment configuration, hardware, software environment, random seeds, generated figures, PDF-to-source consistency, git commit identity, and scientific claim traceability (never accepting authoring summaries).

---

## Section 4. Teamwork Orchestration and Adversarial Acceptance Roles

- **Sentinel**: Preserves verbatim `ORIGINAL_REQUEST.md` / `INITIAL_SECTIONS_0_20.md` and guards against scope drift.
- **Project Orchestrator**: Coordinates M8-M14 plan, work packages, disjoint file ownership, and workflows without suppressing valid reviewer findings.
- **Explorers**: Inspect repository baseline, legacy SVGs, interfaces, and chapter structure.
- **Workers**: Disjoint authoring, visual, lab, and integration implementers.
- **Critic**: Independently reviews complete milestones; challenges incomplete requirements, incorrect assumptions, superficial explanations, and architectural defects; explicitly inspects and adjudicates unresolved disagreements among Reviewers `A`-`L`.
- **Challenger**: Actively attempts to falsify milestone claims (recalculates proofs, constructs counterexamples, blind-implements algorithms from textbook prose via `W04`, runs isolated labs, probes numerical edge cases, compares figures against raw source data, hunts misleading explanations and missing cross-volume links).
- **Auditor**: Validates all acceptance evidence against actual disk artifacts and logs; rejects invented test results, empty reviews, unverified assertions, fabricated scores, missing execution logs, incorrect commits, unverified finding closures, and skipped tests presented as passed.
- **Success Auditor**: Final project-level acceptance authority after M13; independently verifies the complete Section 20 Definition of Done against actual evidence before authorizing M14 release.

---

## Section 5. Baseline Verification and Known Findings (`DID-001`..`DID-006`)

Historical `v10.0` baseline claims (`34` chapters, `3` volumes + combined `482`-page edition, `34` registered multi-panel figures, `142` exercises/solutions, `20` standardized labs, `9` Leitbeispiele, `6` quality gates = `5` blocking PASS + `1` unexecuted extended gate, `M6-BOOK-004` C18 external data blocker, and claimed `9.68/10` overall scorecard) MUST be verified against actual HEAD rather than assumed, and `9.68/10` MUST NOT be reused as established `v11.0` quality evidence.

Priority known investigation targets:
- **`DID-001` - Figure density and diversity**: Audit the consolidation of ~`100`/`114` legacy SVGs (`docs/lehrbuch/`) into `34` multi-panel figures; restore/redesign lost explanatory content; never treat one central figure per chapter as sufficient.
- **`DID-002` - Incomplete Leitbeispiel continuity**: Specifically `LB-05` (crane) was announced in Band I and Band II frontmatter without substantive physical-model-to-solver chains in referenced chapters (`ch02`, `ch08`, `ch14`, `ch15`). Correct every remaining gap across all 9 threads.
- **`DID-003` - Excessive mathematical compression**: Formal chapter structures may lack sufficient mathematical intuition, motivation, and derivation depth; inspect every concept independently.
- **`DID-004` - Neural Operator presentation**: `10` Neural Operator families were compressed into a compact common enumeration (`ch30_neural_operators.tex:78-102`) with comparison-only plots; develop individual conceptual and architectural explanations plus dedicated illustrations for each major family.
- **`DID-005` - Insufficient evidence for didactic scores**: Replace presence-based evaluation (headings, figure/exercise counts, valid refs) with 15-criterion sufficiency and `W03`/`W04` reconstruction-based evaluation.
- **`DID-006` - Research completion boundaries**: Strictly separate verified results, partially verified results, historical results, skipped extended experiments (`Gate 6`), external blockers (`M6-BOOK-004` C18), and open research questions.

---

## Section 6. M8 - Complete Independent Didactic Audit

Read 100% of the textbook across Band I, Band II, Band III, shared appendices, and the combined edition: page by page, paragraph by paragraph, equation by equation, figure by figure, example by example, across both canonical `.tex` sources and rendered PDF pages. Never substitute contents pages, keyword searches, automated syntax checks, existing review summaries, section headings, or prior scores.

### 6.1 Fifteen Didactic Sufficiency Review Criteria
For every important mathematical concept, evaluate:
1. Is the underlying problem understandable?
2. Is the need for the method motivated?
3. Are all essential prerequisites introduced?
4. Is the mathematical idea developed?
5. Is the physical interpretation explained?
6. Is the geometric interpretation explained?
7. Are all nontrivial derivation steps present?
8. Are assumptions and limitations explicit?
9. Are fully worked numerical examples available?
10. Are typical misunderstandings addressed?
11. Are alternative methods considered?
12. Is the relationship to implementation explained?
13. Can a student independently reconstruct the method?
14. Can the student apply the method to a new problem?
15. Can the student implement the algorithm?

*Rule*: Create a structured finding whenever an explanation is formally correct but pedagogically insufficient.

### 6.2 Ten Persistent Coverage Record Fields
Every reviewed unit MUST record:
1. `section_id` (stable section identifier)
2. `source_path`
3. `source_revision` (exact git commit)
4. `pdf_edition` (`band1`, `band2`, `band3`, `gesamtausgabe`)
5. `pdf_page` (exact page number)
6. `reviewer_id`
7. `dimension` (review dimension / criterion)
8. `concrete_evidence` (quoted equation, line, figure, or verification check)
9. `finding_ids` (linked structured findings)
10. `review_status` (`pending`, `pass`, `finding`, `reverified_pass`, `blocked`)

No chapter may be marked complete solely because its metadata is complete.

---

## Section 7. M9 - Complete Leitbeispiel Continuity (`LB-01`..`LB-09`)

Mandatory nine recurring cross-volume threads:
- `LB-01`: Feder-Masse-Daempfer
- `LB-02`: Elektrischer Schwingkreis
- `LB-03`: Chemische Reaktionssysteme
- `LB-04`: Mechanisches Pendel
- `LB-05`: Kran mit pendelnder Last (`C13`)
- `LB-06`: Stoss- und Kontaktprobleme
- `LB-07`: Waermeleitung und Diffusion
- `LB-08`: Kavitaetsstroemung
- `LB-09`: ARGESIM-Benchmarkfamilie (family-level traceability structure)

**14-Stage Learning Progression** (substantive textbook content at every relevant stage, never frontmatter/cross-reference alone):
`Physical phenomenon` -> `physical system sketch` -> `modeling assumptions` -> `physical laws` -> `mathematical model` -> `analytical analysis` -> `numerical method` -> `solver algorithm` -> `software implementation` -> `numerical verification` -> `experiments` -> `comparison` -> `interpretation` -> `application`.

### 7.1 Fifteen-Field Persistent Leitbeispiel Specification (`leitbeispiele/LB-01..LB-09.json`)
`example_id`, `physical_description`, `system_diagram`, `parameters`, `units`, `coordinate_conventions`, `state_variables`, `mathematical_equations`, `initial_conditions`, `boundary_conditions`, `analytical_references`, `solver_interfaces`, `verification_criteria`, `relevant_experiments`, `book_section_references` (using consistent nominal models across volumes, explicitly documenting and justifying any parameter/model variants, plus family traceability for `LB-09`).

### 7.2 Nine Visual Learning Maps
Individual visual learning maps for each `LB-01`..`LB-09` with consistent cross-volume visual identity showing Band I (physical understanding & math), Band II (algorithms & implementation), Band III (experiments, comparison & application), placed in introductory and concluding sections.

### 7.3 Mandatory Detailed Thread: Crane `LB-05` (`C13`)
- **Band I**: Physical crane sketch; free-body diagrams; generalized coordinates; kinetic energy; potential energy; external forces; Lagrange equations; complete nonlinear equations; state-space formulation; linearization; eigenfrequencies; equilibrium; ODE and DAE representations where appropriate.
- **Band II**: Model function implementation; state vector; numerical solver interfaces; explicit and implicit integration; QSS integration where mathematically suitable; event handling; sampling; zero-order hold; independent reference solution; convergence; energy and constraint verification; solver comparison.
- **Band III**: Observability; controllability; state estimation; Kalman filter; LQR; MPC; prediction horizon; input and rate constraints; disturbance estimation; offset-free MPC; Neural Operator or surrogate prediction models; classical fallback; closed-loop validation; robustness; explicit limitations.
- Explain band-to-band transitions, unify figures/coordinates/notation, and clearly explain the exact relationship to `ARGESIM C13` (`argesim_benchmarks/models/c13_crane.py`).

---

## Section 8. M10 - Mathematical and Didactic Deepening

Target audience: undergraduate engineering students. Primary didactic philosophy: Lothar Papula's teaching approach (developing an original authorial voice; NEVER copying protected text, figures, or distinctive formulations).

### 8.1 Genesis of Mathematical Ideas
Never present important formulas merely as finished results: start with a recognizable problem -> explain what information is missing -> develop the mathematical idea -> introduce required concepts -> show intermediate steps -> explain why the approach works -> discuss limitations -> connect to an executable algorithm.

### 8.2 Eight-Level Didactic Architecture (`A`-`H`, Non-Mechanical)
Retain `A`-`H` as conceptual framework (`A` Motivation/phenomenon, `B` Math foundations/derivation, `C` Geometric/physical intuition, `D` Fully worked numerical examples, `E` Solver algorithm, `F` Software implementation, `G` Experiment/validation, `H` Limitations/interpretation/exercises) WITHOUT mechanical checkboxing or forced headings.

### 8.3 Forty-Six Mathematical Depth Priority Topics (Escalate via `/boost`)
Taylor expansions; Differentiation and integration; Interpolation; Approximation theory; Numerical error; Conditioning; Stability; Eigenvalues and eigenmodes; Fixed-point iteration; Newton iteration; Explicit and implicit integration; Runge-Kutta order conditions; Adaptive step-size control; Dense output; Radau IIA; BDF; DAE index and constraint manifolds; Geometric integration; RATTLE; Hybrid systems; Event localization; Brent; Saltation matrices; Zeno behavior; QSS1-QSS4; LIQSS; Quantization error; DEVS; Event calendars; PDES; Time Warp; PDE modeling; FDM, FVM and FEM; Method of Lines; Lattice-Boltzmann; Fourier transforms; Function spaces; Integral operators; Neural Operators; Physics-structured operators; Model reduction; Observability; State estimation; Kalman filters; MPC; Disturbance rejection.

### 8.4 Runge-Kutta Conceptual Narrative
Euler's missing curvature information -> 2nd slope evaluation -> midpoint method -> midpoint vs Heun -> weighted slope combinations -> Taylor order conditions -> Butcher tableaus *only after* need is understood -> RK4 -> why multiple stages improve approximation -> embedded methods -> error estimators -> adaptive step-size controllers -> stability restrictions & motivation for implicit methods. (Develop analogous narratives for other major methods.)

### 8.5 QSS & LIQSS Conceptual Narrative
Limitations of uniform time discretization for sparse/localized dynamics -> state quantization -> continuous vs quantized states -> next event time derivation -> hysteresis -> internal and external events -> **complete hand-worked coupled two-state example with event calendar at every step** -> QSS2, QSS3, QSS4 from polynomial approximations -> associated root-finding problems -> relevant error bounds -> why stiffness remains challenging -> motivation for LIQSS -> comparison with classical integration.

### 8.6 Neural Operators Conceptual & Individual Family Explanations (`DID-004`)
Progressive bridge: physical field-to-field mapping -> scalar functions vs vector-valued functions vs function-space operators vs discretized representations vs learned operators -> Fourier analysis -> FNO from integral operator (lifting, spectral convolution, learned weights, inverse transform, local paths, projection) with fully worked small examples, explicit tensor dimensions, and actual data flow -> why alternative architectures were developed -> **individual conceptual & architectural explanations and diagrams** for all 10 families:
`FNO`, `TFNO`, `SFNO`, `UNO`, `UQNO`, `FNOGNO`, `GINO`, `LocalNO`, `CoDA-NO`, and `Physics-structured and modal operators`.
Clearly distinguish published architectures from simplified local research implementations (`argesim_benchmarks/solvers/sciml/operators.py`), covering all 10 axes: approximation capabilities, discretization transfer, training, generalization, stability, error accumulation, out-of-distribution behavior, computational cost, physical constraints, and limitations.

---

## Section 9. M11 - Extensive Visual Engineering

Dedicated Visual Engineering Team + independent `Reviewer G`. A scientific result plot is NOT a substitute for a mathematical principle diagram; one multi-panel figure per chapter is NOT a sufficient design rule.

### 9.1 Fifteen Visual Categories (Section 9.2)
1. Physical system sketches
2. Free-body diagrams
3. Geometrical mathematical constructions
4. Step-by-step derivation illustrations
5. Algorithm execution diagrams
6. Data-flow diagrams
7. Software architecture diagrams
8. Sequence diagrams
9. Event timelines
10. Field visualizations
11. Scientific result plots
12. Error visualizations
13. Method-comparison illustrations
14. Typical misconception illustrations
15. Cross-volume learning maps

### 9.2 Fifty-Three Priority Figure Concepts (Section 9.3, Sequential Figures for Multi-Step Concepts)
Taylor approximation orders; Interpolation error; Numerical integration; Euler geometry; Heun geometry; Midpoint method; Runge-Kutta stages; Butcher tableau dependencies; Adaptive step acceptance and rejection; Dense output; Newton iteration; Jacobian interpretation; Stability regions; Fast and slow eigenmodes; DAE constraint manifolds; Constraint drift; Tangential projection; RATTLE; Hybrid events; Event localization; QSS quantization; QSS1-QSS4 polynomial evolution; Coupled QSS event sequences; LIQSS; Scheduler operations; DEVS model hierarchy; DEVS message sequences; Conservative PDES; Time Warp; Rollback timelines; Partition maps; PDE discretization; Finite-volume fluxes; Finite-element basis functions; Method of Lines; D2Q9; LBM collision; LBM streaming; Boundary conditions; Fourier modes; Spectral filtering; FNO architecture; Tensor factorization; Graph operators; Attention mechanisms; Physics-structured modal propagation; POD; Observability; Kalman covariance geometry; MPC prediction horizons; Receding horizon; Disturbance observers; Closed-loop architectures.

### 9.3 Implementation, `DID-001` Audit, and 12-Field Figure Registry (Section 9.4-9.6)
- Reproducible vector-preferred tools (`TikZ`, `PGFPlots`, `Matplotlib`, `SVG`, `PlantUML`, `Mermaid`, `Graphviz`), print-legible contrast, Okabe-Ito palette (`book/figures/style.py`), consistent physical-quantity colors across volumes, verifiable data provenance (`TraceabilityManifest` SHA-256) for empirical plots, clear visual separation between schematics and measured results, reading/printing-size PDF inspection.
- **`DID-001` Migration Audit**: Inspect all `114` legacy SVGs (`docs/lehrbuch/`) against the `34` consolidated `v10.0` figures; restore or redesign lost pedagogically valuable illustrations.
- **12-Field Figure Registry** (`figure_audit/figure_registry_v11.json` + synced `figure_registry*.csv`): `figure_id`, `figure_type`, `concept`, `didactic_purpose`, `source_code`, `data_provenance`, `related_equation`, `related_example`, `book_location`, `author`, `independent_reviewer`, `verification_result`.

---

## Section 10. Writing Quality and Permitted Expansion

- **No Maximum Page Cap**: 650, 900, or more pages are acceptable when genuinely aiding comprehension.
- **Indicative Planning Ranges (Orientation ONLY, NOT Quotas)**: `150`-`250` explanatory figures, `100`-`150` fully worked examples, `180`-`250` exercises, `9` complete cross-volume learning threads. Never pad content to hit a number.
- **Prose Standards**: Expansive, patient, natural German prose; multiple complementary viewpoints; coherent transitions; recurring examples; historical motivation, alternative derivations, geometric/physical interpretations, worked examples, typical mistakes, Merksaetze, comprehension questions, exercises, further reading.
- **Strictly Forbidden**: Telegraphic explanations, unexplained formulas, unmotivated algorithms, glossary-like compression, unsupported assumptions, excessive jargon, artificial repetition, superficial summaries, AI-generated filler, unnecessary complexity.

---

## Section 11. M12 - Laboratories, Mini-Experiments, and Reconstruction Transfer

- **Audit All 20 Existing Labs (`labs/*`)**: Read complete source code, execute in isolated environment (`env -u PYTHONPATH -u PYTHONHOME python3 -I -B`), verify numerical/mathematical contracts and clear learning objectives.
- **18+ Student-Facing Mini-Experiments (`labs/_mini_experiments/<topic_id>/`)**: Isolate core concepts across at least: Euler energy growth; RK convergence order; stability limits; stiffness; Newton convergence; DAE constraint drift; QSS event sequences; quantization accuracy; scheduler complexity; PDES synchronization; negative speedups; PDE grid convergence; LBM boundary conditions; Fourier transformations; elementary Neural Operator implementations; model reduction; Kalman estimation; MPC prediction and optimization.
  - **10 Mandatory Elements per Mini-Experiment**: learning objective, mathematical model, setup, executable code, expected behavior, tasks, independent reference, interpretation, typical errors, solution or solution guidance (plus `SHA256SUMS`).
- **Reconstruction-Based Acceptance (`W03` & `W04`)**: Independent agents reconstruct representative proofs (`W03`) and implement representative algorithms solely from textbook descriptions and documented prerequisites (`W04`, without prior access to `argesim_benchmarks/solvers/**` or `labs/**/impl.*`), comparing against independent references and logging a didactic finding whenever essential algorithmic detail is absent.

---

## Section 12. Persistent Multi-Agent Review Workflows (`W01`-`W10`)

Implemented under `tools/review_workflows/` with JSON Schema validation, parallel/sequential execution, and worktree isolation:
- **W01 - Full Chapter Audit**: Dynamically discovers all canonical chapters, frontmatter, and appendices; partitions into chapter/section units; runs mathematical, didactic, visual, editorial, literature, and implementation reviews in parallel; validates structured findings; rejects missing/invalid responses; deduplicates without dropping evidence.
- **W02 - Leitbeispiel Continuity**: Discovers `LB-01`..`LB-09` canonical specs; reviews each thread independently across Band I-III against actual chapter prose; outputs continuity matrix and missing-link findings.
- **W03 - Mathematical Reconstruction**: Selects central proofs/derivations; assigns to independent proof-reconstruction reviewers; escalates failures or disagreements to `/boost`.
- **W04 - Algorithm Reconstruction**: Extracts *only* textbook descriptions and documented prerequisites (withholding `argesim_benchmarks/solvers/**` and `labs/**/impl.*`); requires executable reconstructed implementations and tests compared against independent references.
- **W05 - Figure Audit**: Discovers every canonical and legacy figure (`114` SVGs); inspects source and rendered PDF/PNG representations; evaluates mathematical correctness and didactic suitability; identifies missing principle diagrams; verifies references and provenance.
- **W06 - Laboratory Audit**: Discovers all `20` standardized labs and `labs/_mini_experiments/`; executes in isolated environments; verifies `SHA256SUMS` and contracts; captures command output, numerical checks, and evidence.
- **W07 - Review, Fix, Reverify**: Collects `confirmed` findings; validates disjoint file ownership; dispatches fixes in isolated worktrees; re-executes affected tests; returns corrected artifacts to original or fresh independent reviewer until `verified` or `blocked`.
- **W08 - PDF Page Audit**: Renders Band I, Band II, Band III, and Gesamtausgabe via Docker toolchain + `render_pdf_pages.py`; dispatches rendered page batches for independent visual inspection (layout, equation/figure legibility at reading/printing size, references, editorial quality).
- **W09 - Incremental Main Review**: Determines changed chapters, figures, solvers, experiments, and dependency edges between two commits (e.g., PR `#106` `97a2016..92256ae`); reviews changed units and affected dependencies; verifies prior accepted findings remain resolved.
- **W10 - Final Release Acceptance**: Executes complete release gate pipeline (Gates 1-5 + `G-DID-01`..`G-DID-08`), verifies all 12 deliverable classes against exact single release commit SHA, reconciles findings, collects Pass 1-3+ and adversarial verdicts, and emits machine-readable `release_verdict.json`.

---

## Section 13. Structured Finding and Evidence Contract

Every reviewer output conforms to `docs/quality/didactic_excellence/findings/schema.json` (JSON Schema Draft 2020-12) with **23 required fields**:
`finding_id`, `reviewer_id`, `reviewer_role`, `reviewer_model`, `reviewed_commit`, `volume`, `chapter_id`, `section_id`, `pdf_page`, `source_path`, `source_line_start`, `source_line_end`, `category`, `severity`, `problem`, `evidence`, `impact_on_learning`, `proposed_correction`, `acceptance_criteria`, `verification_method`, `status`, `fixing_commit`, `verification_commit`.

- **Severities**: `P0` (fundamental math/numerical/scientific error), `P1` (major didactic/scientific/software defect), `P2` (relevant textbook quality improvement), `P3` (editorial/visual/smaller structural improvement - tracked and resolved, never silently dropped).
- **9 Lifecycle States**: `discovered`, `confirmed`, `assigned`, `in_progress`, `fixed`, `awaiting_verification`, `verified`, `rejected_with_evidence`, `blocked`.
- **Invariant**: `fixed != verified`. Closure requires `fixing_commit`, `verification_commit`, and independent reviewer verification. Active `v11.0` findings live in `docs/quality/didactic_excellence/findings/` so `grand_revision/findings_db.json` remains green until M14 reconciliation.

---

## Section 14. Context Management and Parallel Work Safety

Every work package in `execution_plan.yaml` defines **8 required fields**:
`objective`, `inputs`, `dependencies`, `assigned_agent`, `file_ownership`, `expected_outputs`, `acceptance_criteria`, `verification_assignment`.

Rules: prevent concurrent writes to the same file; use isolated git worktrees for concurrent edits; enforce single integration authority for shared files (`Integration and Publication Team`); rebase/merge via controlled integration and revalidate dependent artifacts; never restart the whole project on context exhaustion; use fresh reviewer contexts to prevent confirmation bias.

---

## Section 15. M13 - Independent Final Acceptance & Gates `G-DID-01`..`G-DID-08`

Minimum **3 independent acceptance passes** (more mandatory whenever material findings remain; 3 is NOT a maximum):
- **Pass 1**: Independent comprehensive review across Reviewers `A`-`L`.
- **Pass 2**: Independent verification of implemented corrections (`W07`).
- **Pass 3+**: Fresh-context final acceptance and targeted adversarial challenges (`Critic`, `Challenger`, `Auditor`), `/boost` for unresolved technical/mathematical disputes, and `Success Auditor` final Section 20 DoD verdict.

**Eight Didactic Quality Gates (`G-DID-01`..`G-DID-08`)**:
- `G-DID-01`: Conceptual Sufficiency (15 criteria across major concepts).
- `G-DID-02`: Mathematical Reconstruction (`W03` independent proof reconstructions).
- `G-DID-03`: Algorithm Reconstruction (`W04` blind algorithm implementations from textbook alone).
- `G-DID-04`: Leitbeispiel Continuity (`W02` across all 9 threads & full `LB-05`).
- `G-DID-05`: Visual Explanation (`W05` explanatory figures & provenance for difficult concepts).
- `G-DID-06`: Learning Transfer (`W06` theory, examples, exercises, 20 labs, 18+ mini-experiments aligned).
- `G-DID-07`: Editorial Consistency (`Reviewer K` + terminology, notation, natural German, cross-volume coherence).
- `G-DID-08`: Independent PDF Inspection (`W08` visual page review across Band I-III and Gesamtausgabe).

*(Note: Automated checks and structured expert assessments complement each other; never claim subjective didactic quality is fully measurable by mechanical tests alone.)*

---

## Section 16. Scientific, Numerical Regression Protection & Hardware Safeguards

- Execute Gates 1-5 (`fast`, `numerical`, `laboratory`, `scientific`, `publication`) with zero regressions; recalculate changed numerical examples; re-run affected experiments; regenerate dependent tables/figures; preserve negative results; distinguish measured results, theoretical estimates, and hypotheses; document unexecuted experiments (`Gate 6` isolated behind `--run-extended`) and external blockers (`M6-BOOK-004`).
- **Verified Host Safeguards**: `2` physical cores / `4` logical CPUs / `7.62` GiB RAM (`i5-3340M`). Serialize heavy Docker XeLaTeX builds, `run_quality_gates.py`, C++20 builds, and PyTorch SciML runs with `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`.

---

## Section 17. M14 - Release and GitHub Integration

Perform atomic, reviewable feature branches/PRs; reconcile PR `#106` without losing valid work; process all applicable Codex review findings; sync with GitHub respecting available permissions (stopping cleanly with verified local release branch/commits/artifacts if push/PR permissions are absent).

Publish **12 consistent artifact categories** from the single verified release commit:
1. Band I PDF (`docs/ARGESIM_Band_I_Grundlagen.pdf`)
2. Band II PDF (`docs/ARGESIM_Band_II_Solvertechnik.pdf`)
3. Band III PDF (`docs/ARGESIM_Band_III_Anwendungen.pdf`)
4. Combined edition PDF (`docs/ARGESIM_SOLVER_STUDY.pdf`)
5. Executable laboratory artifacts (`labs/` + offline lab ZIPs)
6. Canonical source files (`book/canonical/**`, `book/masters/**`)
7. Figure sources and registries (`book/figures/**`)
8. Exercise solutions (`book/canonical/appendices/appE*.tex`)
9. Review workflows (`tools/review_workflows/**`)
10. Finding database (`docs/quality/didactic_excellence/findings/`)
11. Scientific traceability artifacts (`docs/ARGESIM_Buchstand.json`, `traceability/manifests/**`)
12. Updated release report (`docs/quality/didactic_excellence/release_report.md`) accurately stating remaining limitations.

---

## Section 18. Persistent Mission State (`docs/quality/didactic_excellence/`)

All v11.0 mission artifacts persist under `docs/quality/didactic_excellence/` (`mission.md`, `requirements.md`, `baseline.json`, `execution_plan.yaml`, `progress.json`, `agent_registry.json`, `file_ownership.json`, `coverage/`, `findings/`, `reviews/`, `leitbeispiele/`, `mathematical_reconstruction/`, `algorithm_reconstruction/`, `figure_audit/`, `laboratory_audit/`, `evidence/`, `gates/`, `decisions/`, `release_report.md`) and integrate cleanly with `docs/quality/grand_revision/` without unnecessary duplication.

---

## Section 19. Milestone Execution Plan (`M8`-`M14`)

- **M8**: Complete independent didactic and mathematical audit (+ governance init, PR `#106` reconciliation, `W01`-`W10`).
- **M9**: Complete continuity of all nine Leitbeispiele (`LB-01`..`LB-09` + full `LB-05`).
- **M10**: Expand mathematical explanation depth, conceptual development, worked examples, and 10 NO families.
- **M11**: Extensive visual engineering, legacy SVG audit (`DID-001`), and explanatory figures.
- **M12**: Audit 20 labs, create 18+ student mini-experiments, and execute `W03`/`W04` reconstruction checks.
- **M13**: Independent Pass 1-3+ scientific, mathematical, visual, numerical, didactic, and software acceptance.
- **M14**: Complete release build, traceability lock, and verified GitHub integration.

---

## Section 20 & Section 21 (Verbatim From `ORIGINAL_REQUEST.md`)

*(ASCII provenance normalization: only the single `U+2013` en-dash in `M8<U+2013>M14` in Section 21 is normalized to `--`.)*

```markdown
# 20. DEFINITION OF DONE

The mission is complete only when:

- The actual current repository baseline has been identified.
- All three textbook volumes have been read completely.
- All relevant appendices have been reviewed.
- All confirmed mathematical findings have been corrected.
- All confirmed didactic findings have been corrected.
- Mathematical ideas are developed rather than merely presented.
- All nine Leitbeispiele form substantive cross-volume learning threads.
- The mathematical explanations are sufficiently detailed.
- New explanatory figures have been created wherever useful.
- Major Neural Operator architectures are explained individually.
- Student reconstruction checks have been executed.
- Representative algorithms have been independently reconstructed.
- Numerical examples have been independently recalculated.
- All laboratories have been audited.
- Required laboratories and tests have been executed.
- Affected scientific experiments have been repeated where feasible.
- All publication artifacts have been regenerated.
- All final PDFs have been visually inspected.
- All confirmed findings have been independently verified or explicitly blocked.
- All required quality gates have been executed.
- All agent executions and review evidence are traceable.
- The Success Auditor has issued an evidence-based acceptance verdict.
- The changes have been integrated into GitHub within available permissions.
- The final release report accurately states remaining limitations.

A completed plan, a long review report or a green checklist is not sufficient.

Actual implementation and independent verification are mandatory.

***

# 21. FINAL AUTHORIAL PRINCIPLE

Write as an exceptionally gifted professor who has taught mathematics and engineering for decades.

A professor who knows which mathematical step a beginner will not understand.

A professor who recognizes when a figure can replace a page of confusion.

A professor who develops a difficult mathematical idea gradually instead of presenting it as an unexplained finished result.

A professor who can explain the same concept through physical intuition, mathematical derivation, geometrical visualization, numerical calculation and software implementation.

A professor who regards failed experiments and numerical limitations as valuable learning opportunities.

The textbook must teach the reader to think mathematically, understand physical systems, implement numerical algorithms, investigate their properties and make scientifically justified engineering decisions.

Mathematical rigor and didactic clarity reinforce one another.

Do not optimize primarily for brevity.

Optimize for genuine comprehension.

Begin with Teamwork scoping, verify the available native orchestration commands, establish the persistent mission state and independently audit the current GitHub HEAD.

Use actual multi-agent execution.

Use independent specialist reviewers.

Use adversarial verification.

Use Boost for difficult mathematical and algorithmic questions.

Use Swarm and Dynamic Workflows for scalable independent reviews.

Continue through M8--M14.

Do not terminate after planning or the initial review.

Implement, verify, integrate and publish the complete revision
```
