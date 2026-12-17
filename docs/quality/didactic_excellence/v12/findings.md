# v12 author finding matrix

Starting point `fd16647b3a08f2453e329d3e4bba21eb95228bbb`. FIXED
means the candidate contains the author correction and lists a way to check
it. Astra Max's disposition belongs to #132. Historical receipts are scoped
to their original bytes. The exact candidate SHA trio and fresh execution
log are recorded in Draft PR #152 and the handoff.

## Astra findings

| ID | Author status | Source location and change | Regression evidence |
| --- | --- | --- | --- |
| A132-F01 | FIXED | `ConformalUQCalibrator.fit/intervals`, commit `990de5bfe1d587305db022701644471c8ad87594`. Validate before publishing state, require a fit, retain a successful fit on failed refit. | `test_conformal_fit_is_transactional_and_requires_finite_inputs`: both modes reject pre-fit and a two-case refit, preserve n=19 and q=18 and explicitly allow infinite intervals. |
| A132-F02 | FIXED | Same class and commit. Reject nonfinite calibration inputs and scores. | Same regression injects NaN, +Inf and -Inf in mean, scale and targets in both modes. |
| A132-F03 | FIXED | II.7 `sec:II_7_hysterese`, `7a59b9a756342044d2a4692b8e3089a73f5224cf`. Decay rate alone is insufficient to identify stiffness. | `test_euler_stability_ratio_does_not_depend_on_time_units` recomputes 0.36603234 and 1/200 for both rates. |
| A132-F04 | FIXED | III.8 `alg:III_8_pipeline` and `sciml_operator_study.py`, runtime fix `04f74a7280b36177b23f83e852c9aac90b2e8b31`. Reject missing valid checkpoints and exact input copies. Keep trajectory groups together in all four splits. | `test_pipeline_rejects_zero_epochs_before_building_an_operator`, `test_pipeline_rejects_entirely_invalid_validation_losses` (mocked network, loss and optimizer), both `test_four_way_split_*` grouping and duplicate checks, and `test_pipeline_contract_and_both_amortization_cases`. |
| A132-F05 | FIXED | III.9 opening and dual witness `eq:III_9_dual_cert`, same source commit. Empirical fallback and separate two-node argument scoped explicitly. | `test_two_node_dual_witness_is_scoped_and_recomputes_exactly`: Q=1/8, q=1/9, error 1/72 and bound 1/18. |
| A132 interval input extension | FIXED | `ConformalUQCalibrator.intervals`, same commit as F01. Check shapes and finiteness after a successful fit. Check fitted feature dimensions in pixel mode. | `test_conformal_intervals_reject_bad_shapes_and_nonfinite_predictions`: mismatch including broadcastable shapes, NaN and signed Inf in both inputs and modes. |
| A132 exercise-level rendering | SUPERSEDED | Base `book/canonical/preamble.tex`, `argeaufgabeniveau` maps historic research tags to the displayed label Vertiefung. | Source mapping and static TeX guards. Printed pages still NOT VERIFIED. |

## Trajectory calibration follow-up

| ID | Author status | Source location and change | Regression evidence |
| --- | --- | --- | --- |
| A132-UQ-T01 | FIXED | `ConformalUQCalibrator.fit_trajectories` calibrates one locally normalized maximum per explicit trajectory ID, and the fixed-horizon UQ study passes the actual calibration IDs. III.8 and III.9 distinguish the grouped split from grouped calibration. | Exact ranks recover 2/3 for the historical flattened witness, and 5/6 versus 11/12 for eleven trajectories. Ordinary regressions also cover the minimum sample count, time-axis equivalence, invalid refits, first-axis compatibility and pipeline metadata. [Contract and control cases](uq-trajectory-contract.md) |

The earlier [Astra delta-PASS](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/132#issuecomment-7533015917) applies to `eec9f956f048899c525ce2184ba0656d4bf13fa9`. Independent acceptance of the trajectory follow-up is tracked on its own target commit.

## Astra Max delta on baseline head 803ad2f

The runtime changes are in `04f74a7280b36177b23f83e852c9aac90b2e8b31`.
The six drawing and text corrections are in `5add392019abd668be4feb57802b6499157bbc47`.
The exact candidate test commands and outcomes are recorded in Draft PR #152.
All FIXED entries are author dispositions, pending independent delta review.

| Delta | Author status | Source location and regression |
| --- | --- | --- |
| F04 checkpoint | FIXED | `_train_torch_operator` checks the epoch budget and returns only a restored checkpoint with finite validation MSE. Zero epochs and NaN/+Inf/-Inf loss sequences are tested without training. |
| F04 data partitions | FIXED | `split_train_select_cal_test` rejects exact input rows before assigning trajectory groups. The seed 2027 fixture exercises a copy of trajectory 2 with the same or a new ID. Distinct timesteps stay together in training, selection, calibration or test. |
| UQ arithmetic | FIXED | `ConformalUQCalibrator.intervals` promotes arithmetic to at least float64 and validates the half-width and both endpoints for regular fits. The explicit insufficient-calibration mode still produces unbounded intervals. `test_conformal_intervals_promote_float16_and_reject_float64_overflow` covers both modes and the width and endpoint overflow cases. |
| Atlas FNO | FIXED | III.8 `fig:III_08_atlas_fno`. iFFT and pointwise Wv feed the sum, then activation. [Li et al., Fig. 2](https://arxiv.org/abs/2010.08895) |
| Atlas CoDA-NO | FIXED | III.8 `fig:III_08_atlas_codano` and the local prototype equation. Global L2 field products and per-point prototype attention have distinct paths. [Rahman et al., Sec. 3.2 and Eqs. (4)-(6)](https://arxiv.org/abs/2403.12553) |
| Atlas UQNO | FIXED | III.8 `fig:III_08_atlas_uqno`. The paper's separate base and residual operators and the local shared mean/scale network have distinct paths. [Ma et al., Fig. 1 and Algorithm 1](https://arxiv.org/abs/2402.01960) |
| Atlas DeepONet | FIXED | III.8 `fig:III_08_atlas_deeponet`. Both branch and trunk vectors feed the dot product. [Lu et al., Fig. 1D and Eq. (2)](https://arxiv.org/abs/1910.03193) |
| Atlas HNO | FIXED | III.8 `fig:III_08_atlas_hno`. Nonperiodic Toeplitz convolution and finite-rank Hankel boundary term share the lifted field. [Barman and Ray, Definition 8 and Fig. 1](https://arxiv.org/abs/2611.13989) |
| Atlas WLNO | FIXED | III.8 `fig:III_08_atlas_wlno`. The same lifted tensor feeds both branches and the local bypass. [Abid et al., Sec. 3.5 and Eqs. (10)-(13)](https://arxiv.org/abs/2605.24658) |
| Atlas drawing check | FIXED | `test_astra_atlas_delta_draws_the_required_node_roles_and_edges` independently reconstructs the six directed graphs from drawn SVG paths and TeX vectors and checks their labels and connection points. |
| Other book, source and PDF gates | OPEN / NOT VERIFIED | The pre-existing open scope and gate findings below retain their individual statuses. |

## Other issue scope and follow-up findings

| Source | Status | Location and evidence |
| --- | --- | --- |
| #124 two-tone DFT and vector calculus | FIXED | I.3 `subsec:I_3_dft_fft_einstieg` fixes displaced ticks, states normalized positive bins and derives the wrap. I.10 `subsec:I_10_nabla_field` computes all operations on one field. |
| #124 remaining chapter revisions | OPEN | [Section inventory](section-inventory.csv). All 34 chapters plus appendices are inventoried. For unchanged sections, the inventory records bytes. Didactic sufficiency is pending. Other modelling, discretization and illustration requests require targeted review and edits. |
| #125 heat-to-solver transfer | FIXED | II.3 `subsec:II_3_heat_thomas`: tridiagonal elimination, substitution checks, factor reuse and a conditioned comparison design. |
| #125 historic 23 source failures and 17 unverified checks | NOT VERIFIED | The [current source recheck](band-ii-evidence.md) assigns new IDs, current anchors and observed witnesses to the categories in the frozen summary. Its scoped outcomes do not reconcile the missing individual historical IDs. |
| #125 HSP-DEVS and matched DFG matrix comparison | OPEN | II.3 and Band II review. No matched matrix, actual runtime or HSP-DEVS parity supplied by this candidate. |
| #126 III.9 fallback vs. formal bound | FIXED | III.9 introduction and `alg:III_9_hybrid`. Source distinguishes prototype, separate projection step and dual certificate. |
| #126 remaining visual/applications sweep | OPEN | [Band III audit](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/126#issuecomment-7473475765) and section inventory. Archived evidence needs matched targets, units, references and timing across the remaining chapters. |
| #127 Atlas source diagrams | FIXED | III.8, 20 distinct source bindings and checks. [Intake](../figure_audit/atlas_v12_intake.json) gives paths, SHA-256, inputs, sources and artwork origin. |
| #127 sealed historical atlas v1 | SUPERSEDED | [Historical receipt](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/127#issuecomment-7515989111) explains why the 49 original files could not be loaded. The candidate uses new drawings. Historical 17/17 applies to its frozen bytes. |
| #127 proofing and DFG comparison | NOT VERIFIED | Standalone PDF pairs, print and greyscale checks and physical validations deferred. Evidence in the atlas is schematic or analytic. |
| #128 FFT domain and convolution contract | FIXED | I.3 `alg:I_3_radix2_fft` handles invalid inputs and declares unnormalised output. Equations distinguish one-sided amplitude and transformed convolution. |
| #128 scaling contract | FIXED | III.6 `alg:III_6_diagnosis` uses odd repetition count of at least nine and states warm-up, parity, statistics and failure. See `performance.measure_task`. |
| #128 HyperTime | FIXED | II.9 `eq:II_9_sort_key` and following example. Added macro/micro ordering, invalid scheduling and tombstone distinction. `tests/test_hypertime.py` checks local time semantics. |
| #128 LBM conversion | FIXED | II.11 `alg:II_11_d2q9_step` states the push-streaming contract. The original C++ block is byte-identical and is now outside the algorithm environment. |
| #128 remaining algorithm contract pass | OPEN | [Listing inventory](listing-inventory.csv) covers the candidate code and mathematical blocks. Unchanged contracts require individual sufficiency review. |
| #131 historical missing-source status | SUPERSEDED | Independent 2026-12-08 evidence identifies four originals, 153 physical pages and 16 ZIP entries. The old 69-page receipt remains historical. See [source transfer](source-transfer.md). |
| #131 page/entry-to-book binding and independent teaching additions | FIXED | The 169-row [matrix](source-transfer-matrix.csv) includes exact source identity, actual labels and lines, transfer decisions and remaining limits. The new external DFG case starts at `subsec:III_5_dfg`. |
| #131 Z05 earlier cycle-data description and associated source omissions | SUPERSEDED | The independent source recheck of `8332605` identified reported values for all 14 Z05 cycles. Band III now separates cycle rows, sampled extrema, continuous extrema and raw time series. The other reviewed reports are individually attributed. |
| #131 twelve reviewed source rows | OPEN | [Source transfer matrix](source-transfer-matrix.csv). Twelve rows now record separate teaching, empirical reproduction and object-rights decisions. Teaching additions are FIXED for the reviewed scope. Raw curves, fields, mesh/generation or run records and identified object permissions remain open by row. |
| ESDIRK stage defect at stale simplified-Newton matrix | FIXED | `embedded23.py`, `tests/test_embedded23.py`, and `alg:II_3_esdirk`. The base accepted a stage near `2.8717330403e-9` with true defect near `1`. The true scaled defect now has its own acceptance test. Analytic and finite-difference Jacobian cases reject at the prescribed minimum step. A constant-RHS control still completes. |
| #131 direct author verification of private originals and redistribution rights | NOT VERIFIED | Original file links were inaccessible in this environment. The independent hashes and deduplication are documented. The [object register](source-object-register.md) scopes the material used. |
| #132 prior F04/UQ/six-card delta | FIXED | Astra's independent delta-PASS applies to `eec9f956f048899c525ce2184ba0656d4bf13fa9`, the current local integration base. See [delta review](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/132#issuecomment-7533015917). |
| #119 / #131 earlier open 2D3-L1 force discrepancy in RP03 / Z16 | SUPERSEDED | III.5 `subsec:III_5_dfg_g1_g4` documents the same-state G1/G4 force evaluation and the wall-shear difference. The 3D mirror discrepancy remains open. [FeatFlow2 diff](https://github.com/tudo-math-ls3/FeatFlow2/commit/3cbcc2e66296a4196e48ff4fb1c7164004ec5bd5) / [A/B evidence](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/119) |
| #131 / #132 MINRES assumptions | FIXED | II.3 `subsec:II_3_frozen_system` derives the simultaneous continuity-row and RHS sign change, identifies remaining symmetry conditions and requires a fixed SPD preconditioner. The synthetic MINRES control checks the original equations with nonzero continuity RHS. |
| #131 / #132 pressure in the 3D reflection contract | FIXED | III.5 `subsec:III_5_dfg_spiegel` derives the change in natural traction under a pressure shift. The synthetic outlet control checks the pressure reference and unchanged probe difference separately. |
| #132 full book, rights, print and greyscale acceptance | NOT VERIFIED | Local source checks and independent follow-up reading apply only to the scoped integration. Full publication acceptance remains open. |
| #133 editorial guide and both reading samples | FIXED | [Guide](source-transfer.md) includes sample hashes, six paired examples, literature and a review rubric. |
| #133 FNO-02 | FIXED | III.8 FNO teaching card distinguishes real endpoints in the teaching construction from complex stored weights. |
| #133 FNO-05 | SUPERSEDED | The main SVG and generator already use `sin(m*pi*x) sin(n*pi*y)`; the v12 modal hand check and caption include the unit-square factor. PDF validation remains gated. |
| #133 QSS-03 and independent evaluation | NOT VERIFIED | II.7-9 analytical examples cover stated local assumptions. General coupled-calendar parity and the new guide's independent pilot remain unverified. |
| #134 S-02 | FIXED | Appendix B and [CLI crosswalk](catalog-cli.csv) distinguish 24 families from 75 registrations and the number of official subtasks. |
| #134 C13-10 | FIXED | Appendix B `bm:C13` and [pilot crosswalk](catalog-pilots.md) distinguish metre-valued cart position, Boolean switches and latched emergency output. |
| #134 CP2-03 | SUPERSEDED | The base Appendix B and CP2 model use m=450 kg, k=9000 N/m and a sampled damping coefficient per trajectory. The source pilot unit-checks the resulting frequency. |
| #134 CP2-07 | FIXED | Appendix B `bm:CP2` and pilot crosswalk bind 257 by 257, 350000 steps and Re=1000 to official C2. Variants and external DFG are marked separately. |
| #134 CP2-08 | FIXED | Appendix B `bm:CP2` scopes the local timer to stepping and any executor lifecycle. |
| #134 CP2-10 | FIXED | Appendix B `bm:CP2` and crosswalk distinguish CEA input/times, printed conflicts and pointwise parity. |
| #134 C19-03 | OPEN | The C19R helper-labelled outputs still require specific source and data pin review, separate from the CLI adapters. |
| #134 C13-12 and C13-13 | OPEN | Original harness and model documentation artifacts need their own baseline and reconciliation against the later C13R definition. |
| #134 four teaching pilots | OPEN | Independent checking of source, principle, claims and limits on the current book is still needed. The [pilot crosswalk](catalog-pilots.md) separates the local names and statistics from the originals. Missing empirical references and the remaining catalog go to #153 after v12. |
| #138 registry and source bindings | FIXED | Consolidated CSV, Band III CSV, W05 registry and traceability index contain the same 20 new IDs. Offline checks cover source snippets, unique IDs, checksums and all figure targets. |
| #138 independent print and embedding | NOT VERIFIED | Static TeX source and SVG bytes are available. No complete publication PDF or independent visual verification yet. |

The initial source branch `rev/v12-visual-didactics@626456e` is an ancestor
of the base. Its absent atlas payload was not applied. The asset manifest
pins the original drawing-source commit for unchanged cards. The six
corrected cards point to the delta drawing-source commit and their new hashes.

## Targeted follow-up after independent partial review of d80138f

This paragraph supplements, rather than closes, historical findings above.
See [the per-issue completion overview](v12-completion-overview.md) and the
[separate selected-PDF register](additional-pdf-transfer.md).

- III.9 exercise: all twelve scores jointly exchangeable and almost surely
  pairwise distinct; equally likely strict ranks and common-continuous-U
  counterexample explained. The theorem and A132-UQ-T01 code are unchanged.
- II.2: pure state reset invalidates a stale FSAL slope even with unchanged
  mode/parameters (-2 before, -6 after the stated reset).
- II.3: cubic-RHS interior error separated from exact endpoint quadrature;
  fixed-T exponential test verifies global endpoint order five.
- III.5: question before formula, positive force directions, numeric signed
  exercise, separate official/pilot contract, limited equal-DOF comparison
  and residual-versus-exitcode bridge. G1/G4 and mirror section retained.

These are author corrections. Independent acceptance of the new candidate,
PDF/layout, raw empirical reproduction and object rights remain NOT VERIFIED.

## Narrow rest patch after the private author handoff

- II.5 `alg:II_5_c13_zoh`: sampled latch bypasses the observer and timer;
  523 intervals and one repeated terminal flag, no continuous guard.
- II.11 `sec:II_11_raender`: three straight-wall and five corner populations;
  the C++ corner branch is separate, and measured mass drift is not a corner bound.
- Appendix B: four teaching pilots with explicit provenance and limits;
  the local C10 statistics and C19R near-field output are not the official results.
- See [Band II evidence](band-ii-evidence.md) and the [atlas and rights split](source-object-register.md#existing-iii8-atlas).
