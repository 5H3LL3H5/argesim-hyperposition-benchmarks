# Draft #152 listing and source-provenance evidence

Author evidence for [#128](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/128)
and [#131](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/131).
Draft base `e0f4db7f9f5db94bcd9584ec8f6117f5d5b4adbd`, tree
`3ca6041c06de2a25c8ac5644e558892f0e216a08`. The preceding D2Q9 round
corrected one Appendix E solution and added a focused regression. In that
round the listing inventory and all twelve source-transfer records were
byte-identical to the draft base. Independent acceptance of that round and
full source acceptance remain open.

In the earlier correction based on
`a2a5a656e80be78de3881602dacbb77b2146df5a`, listing bytes changed in
rows 01, 44, 45, 69 and 82. Row 44 records the projection and epoch
limit. Row 45 bounds the rung index before integer conversion and
keeps equal projected times on the same side of the upper boundary.

The previous W04 revision used the sources at
`324e864ff7036683c4a971cb60c97a71ff409e8e`. Line ranges changed
for 35 of the 82 listings. Content changed in 38 listings, including some
whose line ranges stayed the same. The affected rows are
01, 03, 06, 08, 10, 18, 20, 22, 25, 27, 28, 29, 31, 33, 34, 35, 37, 39,
41, 43, 44, 45, 47, 49, 52, 54, 56, 58, 59, 60, 62, 65, 67, 69, 71, 73, 75
and 77.

The preceding revision followed the blind reconstruction of
Draft 152 at `2f628c8e5aa2195169c47ff02976d71a20de66ab`. The revision changed
21 line ranges among the 82 listings. Content changed in 26 listings,
listed below by their inventory numbers.
01, 03, 08, 10, 12, 18, 20, 22, 25, 33, 34, 35, 37, 39, 41, 45, 47, 54,
62, 65, 67, 69, 71, 73, 75 and 77.

The next W04 review used Draft 152 at
`526255f30c3db48cf71f80fed60341b78e17823e`. Its corrections shift
12 of the 82 line ranges. The following 14 listings change in content.
01, 03, 18, 20, 22, 25, 35, 44, 45, 47, 59, 65, 67 and 69.

The review of Draft 152 at
`29af6866cdd6cc7497cbe50d4045409f154bcedb` led to updates in all three volumes.
Of the 82 listings, 32 have new line ranges. The following 25 changed
in content.
01, 08, 10, 12, 14, 20, 22, 25, 35, 39, 41, 47, 54, 56, 58, 59, 60, 62,
65, 67, 69, 71, 73, 75 and 77.

After W04 at `66eb956005af86addd58ff56537f76535f078e3d`,
10 of 82 listings changed line ranges. The following 16 changed in content.
01, 03, 08, 12, 22, 25, 35, 41, 44, 45, 47, 60, 62, 73, 75 and 77.

The evidence and open questions retain their
original scope. Updated lines and hashes confer no additional coverage.

## #128 listing coverage

The crosswalk uses the 82 existing [inventory](listing-inventory.csv) rows
in their original order (one-based data row). The chapter or appendix and
inclusive lines point to the inventory's exact spans and SHA-256 values.
The 44 mathematical algorithms, 29 experiment listings and nine API listings
need different evidence. For an algorithm, look for a domain, result,
invariant, stopping or failure semantics and applicable cost. For an exercise
or experiment, look for a setup, observable, test oracle and failure criterion.
For an API example, look for the supported inputs, outputs, errors and
observable behaviors on the pinned implementation. Protocol rows use
decision or completion criteria in place of implementation cost.

The open facet column lists specific contract evidence still needed.
A dash in the test column means no targeted, listing-bound test was established
in this pass. It makes no claim about tests for the underlying solver elsewhere.
Entries name limited existing evidence. **Direct** tests extract the printed
code. **Inline** checks are printed examples awaiting an independent execution
receipt. **Local** is the freshly run corner test of the matching teaching
implementation. Source checks and archived reconstructions cover only the
facets named. Open facets are follow-up evidence requests, not confirmed defects.

| Row | Span | Listing | Open contract facet | Targeted evidence |
| --- | --- | --- | --- | --- |
| 01 | I.1:287-304 | Simulation workflow | Decision thresholds and escalation when validation fails | - |
| 02 | I.1:317-370 | Cooling experiment | Pinned settings and numeric pass threshold for the reported run | - |
| 03 | I.2:358-370 | Model construction from balances | Acceptance of a model against independent observations | - |
| 04 | I.2:381-482 | Oscillator and RC circuit | Success and rejection domains of the combined experiment | Inline conservation and residual checks |
| 05 | I.3:584-602 | Radix-2 FFT | Executable parity and error envelope in the supported domain | Reused source facet F1 |
| 06 | I.3:760-781 | Brent root algorithm | Independent evidence on all stop outcomes and failure paths | - |
| 07 | I.3:794-838 | Binary64, differences and roots | Expected cancellation and crossover results across the chosen sample range | Direct adjacent bracketing in B1 |
| 08 | I.4:314-327 | State-space conversion | Independent equivalence of the general conversion and its failure domain | - |
| 09 | I.4:340-419 | Order reduction and phase portraits | Finite-difference Jacobian and general order-reduction oracles | Direct phase classification in B1 |
| 10 | I.5:447-465 | Explicit RK step | Executable stage parity for arbitrary permitted tableaux | - |
| 11 | I.5:476-537 | Heun experiment | Oracle for the study driver across its data sets | Direct order, clipped step, nonfinite states and budget in B1 |
| 12 | I.6:375-399 | Adaptive RK | Trace of accept, reject, retry and stop for the stated controller | - |
| 13 | I.6:406-437 | RK45 and Hermite sample | Dense output error oracle and endpoint handling | - |
| 14 | I.7:435-451 | Fixed-tableau adaptive ESDIRK 3/2a | Exact adaptive and Newton failure trace and work bound | Author quadrature check for $y'=t(t-2\gamma)$, $t_0=y_0=0$, $h=1$: $Y_3=0.05590727236$ (rounded), versus $0.06413347849$ with excluded low weights $(1/2,0,1/2,0)$. W04 stiff decay and stability on its reconstruction |
| 15 | I.7:456-478 | Stiff RK45/ESDIRK comparison | Reference errors and acceptance of all reported costs | - |
| 16 | I.8:321-336 | RATTLE pendulum | Constraint-root branch and tolerance or failure evidence for the entire step sequence | Historical PROOF-03 source pin differs |
| 17 | I.8:340-359 | RATTLE invocation | Pinned exception and invariant oracles for the shown call | - |
| 18 | I.9:267-293 | Hybrid mode/reset loop | Independent contract for simultaneous guards and exhausted budget | - |
| 19 | I.9:299-330 | Bouncing body | Full event and final-state oracle at the illustrated cutoffs | - |
| 20 | I.10:373-410 | Method selection and MOL | Selection and acceptance when several constraints bind | W04 selection and separate space/time studies on its reconstruction |
| 21 | I.10:414-434 | Heat equation MOL | Bound output error and cross-check for the shown grid/time pair | - |
| 22 | II.1:187-213 | RHS guard | Executable C++ parity and complete resource and error coverage | W04 bit repeatability, statefulness, mutation and bad dimension on its reconstruction |
| 23 | II.1:233-278 | Python RHS guards | External execution receipt and negative-case completeness | Inline good and bad RHS controls |
| 24 | II.1:283-340 | C++ RHS excerpt | Compile and bind the printed excerpt, including failed contract inputs | Kernel self-check in `test_verif_calendars_pdes.py` |
| 25 | II.2:253-285 | FSAL adaptive step | Whole accepted/rejected trace and exact counter oracle | B12 source guards for floor, remainder and no progress |
| 26 | II.2:321-360 | FSAL and Hermite example | Independent receipt for the printed counter and interpolation experiment | Inline FSAL and Hermite checks |
| 27 | II.3:242-251 | Coloring and band factorization | Pattern and bandwidth preconditions and collision or pivot failure oracles | - |
| 28 | II.3:253-270 | JFNK | Finite-difference breakdown, preconditioner limits and stopping evidence | - |
| 29 | II.3:405-435 | ESDIRK stages | Independent stage and failure trace for both Jacobian paths | Author trace of zero defect, final-iteration acceptance and exhaustion |
| 30 | II.3:449-478 | Stiff follower experiment | Matched accuracy, repeatability and cost oracles for both Jacobian modes | - |
| 31 | II.4:261-285 | Consistent DAE initialization | Rank failure and admissible initialization evidence across stated premises | Historical PROOF-03 source pin differs |
| 32 | II.4:299-334 | DAE init and RATTLE reversibility | Tolerance portability and independent execution receipt | Inline constraint and reversibility checks |
| 33 | II.5:125-140 | C13 sampled controller | Trace across hold, saturation and position contacts including final time | - |
| 34 | II.5:242-261 | Brent and ULP diagnostics | Exact correspondence of all returns with the listing-level stop conditions | Adjacent bracket test in B1 exercises the shared API |
| 35 | II.5:263-316 | Hybrid integration | Same-time guards, restart and resource-limit oracle | - |
| 36 | II.5:327-382 | Brent/hybrid experiment | External receipt for the printed endpoint and reset controls | Inline bracketing and bounce checks |
| 37 | II.6:239-261 | DEVS scheduler | Isolation of ties, cancellation and pending events at the horizon | - |
| 38 | II.6:273-319 | HyperTime and relay example | Range/overflow and full queue/relay trace oracles | Inline time, queue order and relay controls |
| 39 | II.7:498-519 | Versioned QSSp | Orders 2-4, stale entries and finite-precision event limits | B12 checks QSS1 post-state and source rules |
| 40 | II.7:524-555 | QSS1-QSS4 comparison | Pinned trajectory error and event-work oracles for all four orders | - |
| 41 | II.8:237-265 | mLIQSS coupling | Coupling-choice, singular and exhausted-iteration evidence | - |
| 42 | II.8:270-294 | Coupled stiff example | Pinned error and work controls for the stiff comparison | - |
| 43 | II.9:200-209 | d-ary heap key update | Invalid handle and heap/position invariants after all transitions | - |
| 44 | II.9:211-220 | Calendar resize | Float projection, epoch cap, wraparound and exact event order through a resize | - |
| 45 | II.9:242-285 | Ladder queue rung | Tie, depleted rung and worst-case overflow behavior | - |
| 46 | II.9:304-334 | Seven calendar implementations | Independent receipt of the shown equal-order case and stronger adversarial trace | Inline ordering parity |
| 47 | II.10:197-235 | CMB and Time Warp | Liveness/delivery assumptions and complete rollback trace | Author trace of final Time Warp commit below the periodic GVT interval |
| 48 | II.10:240-277 | PDES ring | Independent and incomplete-run acceptance for the shown comparison | Inline committed-state comparison |
| 49 | II.11:350-374 | D2Q9 one-step algorithm | Whole-tick executable parity, density failure and full-field evidence | Reused source facet F3 and local lid/side corner witness |
| 50 | II.11:378-416 | D2Q9 C++ push excerpt | Compiled excerpt, signed one-tick population oracle and density failure handling | Local corner classification in matching teaching code |
| 51 | II.11:553-571 | CP2 mass example | Roundoff tolerance and production boundary-path parity for the printed call | - |
| 52 | II.12:230-263 | Scaling metrics and topology | Invalid timing data and reproducible parallel measurement | - |
| 53 | II.12:350-366 | OrderedExecutor example | Exception, order and resource controls tied to this printed path | - |
| 54 | III.1:257-267 | Benchmark evaluation protocol | Run validity and handling of incomplete coverage or failed records end to end | - |
| 55 | III.1:358-438 | Scores, Pareto and profiles | Scoring and Pareto contracts across invalid, duplicate and failed records | Direct solver-domain and unsolved denominator in B3 |
| 56 | III.2:155-164 | Binary64 C12 algorithm | Broader coupled-contact ordering and complexity contract | Astra C12 source delta and printed-code endpoint fixtures for row 57 |
| 57 | III.2:245-314 | C12 cradle API | Broader domain and solver-family parity | Direct horizon, independent/coupled contacts and budget in B3, plus Astra receipt |
| 58 | III.3:105-114 | HyperTime calendar rule | Direct transition equivalence and cancellation/termination trace | - |
| 59 | III.3:198-225 | HyperTime teaching pseudocode | Whole scheduler parity including cancellation, cap and clock advance | Reused source facet F2 |
| 60 | III.4:120-151 | C19R 2D TVD MOL | Boundary fluxes, conservation and admissible grid/source setup end to end | Row 61 supplies partial 1D spatial evidence |
| 61 | III.4:224-287 | C19R Green's function and TVD APIs | 2D setting and Green/source user-domain coverage | Direct minmod scaling and 1D periodic advection in B3 |
| 62 | III.5:114-155 | D2Q9 coarse/fine Hankel blend | Pinned basis/model data and timing/error acceptance | - |
| 63 | III.5:267-276 | Field blend | Endpoint and invariant oracles for the fields and weights | - |
| 64 | III.5:282-319 | Teaching D2Q9 | Whole-field accuracy and production-corner equivalence | Reused source facet F4 and local teaching-corner regression |
| 65 | III.6:79-116 | Parallel diagnosis protocol | Reproduced timings, nondiagnostic outcomes and attribution of bottlenecks | Reused source facet F5 |
| 66 | III.6:222-263 | CPU pool measurement | Accuracy and timing oracle on pinned worker and hardware settings | - |
| 67 | III.7:314-348 | Identification protocol | Identifiability and split acceptance through a full run | - |
| 68 | III.7:353-373 | C18 identifiability example | Pinned split and independent parameter, rollout and cost oracle | - |
| 69 | III.8:1078-1179 | Operator training and cost protocol | Family-specific execution and actual training/cost evidence | Pipeline source and amortization check in `test_v12_source_contracts.py` |
| 70 | III.8:1186-1214 | Neural operator example | Executable shape, spectral behavior and error evidence for shown networks | - |
| 71 | III.9:407-420 | Hybrid proposal and fallback | Independent end-to-end accuracy, conservation and quality bounds | Reused source facet F6 |
| 72 | III.9:425-452 | Rollout/OOD/UQ/fallback example | Dataset, split/group assumptions and outcome oracle for the joint example | - |
| 73 | III.10:286-323 | POD-Galerkin and Joseph Kalman | Rank limit, observability and covariance verification through transitions | - |
| 74 | III.10:329-364 | ROM and filter example | Error/reduction and innovation/covariance oracle at fixed inputs | - |
| 75 | III.11:256-280 | Offset-free MPC guard | Independent constrained feasibility, observer and fallback traces | Historical PROOF-07 source pin differs |
| 76 | III.11:292-323 | Closed-loop C13 comparison | Pinned disturbances, constraint trajectories and replay oracles | - |
| 77 | III.12:110-123 | Seven-step verification protocol | Completion criteria for each project gate under representative failure | - |
| 78 | III.12:126-138 | Quality-gate commands | Exact CLI/output oracles for each shown action | - |
| 79 | B:347-350 | C02 CLI invocation | Printed arguments, output contract and failure behavior in one receipt | - |
| 80 | B:378-381 | C08 CLI invocation | Printed replication arguments, output and invalid-case oracle | - |
| 81 | B:441-444 | C20 CLI invocation | Printed scenario arguments and independent replication/output oracle | - |
| 82 | C:418-441 | C++20 RHS API example | Executable binding of this exact example and forbidden-allocation case | Kernel self-check in `test_verif_calendars_pdes.py` |


B1 is [`test_band1_review_examples.py`](../../../../tests/test_band1_review_examples.py),
B12 is [`test_textbook_review_band12.py`](../../../../tests/test_textbook_review_band12.py),
and B3 is [`test_band3_listing_examples.py`](../../../../tests/test_band3_listing_examples.py).
Existing tests named in the table were located by source inspection. Current
executions are listed below.

### Author checks for rows 29 and 47

Base `66686d4b5383b21331a8a7c13824a74c0474a8a1`. Independent acceptance
of these corrections remains open.

- Row 29. For `y' = t(t - 2*gamma)`, `t0 = y0 = 0`, `h = 1` and
  `gamma = 0.435866521508459`, a trace of `_esdirk_trial` matched the
  printed tableau with both a zero analytic Jacobian and central differences.
  Stages 2, 3 and 4 completed in order. Stage 2 had zero defect and no
  linear solve. The trial returned `y_hi = -0.10253318817512577`,
  `y_lo = 0.05590727236469109` and `k4 = 0.128266956983082`.
  For a stage with RHS `1 - y`, zero base and guess, weight `gamma`,
  matrix `M = 1`, `atol = 20` and `rtol = 0`, the scaled correction
  and defect checks accepted in iteration 2 with `K_max = 2`.
  `K_max = 1` raised `RetryStep` on exhaustion.
- Row 47. With one seed at `t = 0`, no emissions and `gvt_interval = 8`,
  both Time Warp cancellation modes performed one GVT computation and
  returned one committed record. The trace and end state matched the serial
  reference.

### Receipt reuse and its limits

The following comparisons describe the earlier draft. They were not
repeated for the current chapter files.

- The [historical #128 assessment](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/128#issuecomment-7479194002)
  indexed 64 outer entries and 65 environment spans at `626456e6f2127167b7db0e244ca22726bf40cd48`.
  It remains historical. Current 82-row coverage comes from the current inventory.
  The six facets below use the exact listing hashes documented in the
  [completion overview](v12-completion-overview.md#anchor-evidence-since-a6b91e26).
  The referenced implementation files were compared byte-for-byte at the stated
  documentation pin `a6b91e26fbdded4f39964c61c7ee38ae006963fd` and at the draft base.
- Regenerating only the extracted W04 specification, prerequisites and manifest
  with [the existing extractor](../../../../tools/review_workflows/w04_algorithm_reconstruction.py)
  gave all three files identical for **I.7, I.10 and II.1**. The archived reconstruction,
  test code and receipts for these three bundles also match the archive-introducing
  commit `8ef79c58befdb6866a78ce921a44ec00783bfdfa`; the tests use the archived
  implementation and Python standard library. The table reuses the recorded
  results for those reconstructed cases. The other **31** bundles have a
  mismatch in at least one of the three extracted inputs, so their recorded
  results are historical here. There was no reconstruction test rerun.
  [Archived W04 bundles](../algorithm_reconstruction)
- Full-file source hashes in PROOF-01 (I.5/I.6), PROOF-03 (I.8/II.4) and
  PROOF-07 (III.11) differ at this draft. Their conclusions are not imported as
  listing evidence. The existing narrower section claims remain anchored in
  the completion overview. [Proof inputs](../mathematical_reconstruction)
- Astra's independent SOURCE_DELTA PASS for the five fixes at this exact
  draft base, session `01a25ff2-e97d-77b2-b8ef-5a6ae46eac67`, covers the C12
  endpoint behavior. The current edit changes other examples in III.2.
  The two C12 listings retain their bytes. The independent result concerns
  the tested endpoint domain only.

| Facet | Dependency and result carried forward |
| --- | --- |
| F1, row 05 | The revised radix-2 listing and unchanged `labs/core_bachelor/experiments/beispiele/fourier_operator.py` separate the unnormalized forward transform from chapter scaling. The listing's domain is positive powers of two, including the singleton. The evidence covers this distinction and the domain reading. |
| F2, row 59 | Teaching-calendar ordering by macrotick, microstep, priority and insertion, and past-time rejection. Both `nsa_devs/hypertime.py` and `nsa_devs/scheduler.py` also match the original `626456e` inputs. |
| F3, row 49 | Positive input density, old/new buffers, one finite tick and the push/pull sign convention for moving links. This is a source contract facet from L2 and the #128 crosswalk, not a whole-field result. |
| F4, row 64 | Finite relaxation/lid/density guards and valid teaching grid sizes. `labs/core_bachelor/experiments/beispiele/lbm_d2q9.py` is unchanged. The teaching link priority and stationary production corners are different contracts. |
| F5, row 65 | Odd repeat count of at least nine and nonnegative warm-up agree with unchanged `argesim_benchmarks/performance.py::measure_task`. The former five-vs-nine finding applies to the older listing. |
| F6, row 71 | Hard-off, invalid prediction and high-weight branches from Astra's older comparison. The listing, both weight equations and `argesim_benchmarks/solvers/sciml/operators.py` match the reviewed `7daefb602ccc4ee3e917feff3da0000ef4c170ee` dependencies. |

### D2Q9 correction and regression

At the left top fluid node the outgoing push with `k=7` has direction
`(-1,-1)`, so `nx=-1` and `ny=N-2`. Together with `k=3` it reflects
at the side with zero lid increment. The north-moving `k=2,5,6`
reach `ny=N`, with `k=6` also crossing the left wall. The two diagonal
lid increments cancel and the vertical link contributes zero. The
[solution to II.11.4](../../../../book/canonical/appendices/appE_band2_loesungen.tex#L387)
now gives this partition. The [printed push loop](../../../../book/canonical/band2/ch21_pde_lbm_solver.tex#L378)
and the [half-way teaching implementation](../../../../labs/core_bachelor/experiments/beispiele/lbm_d2q9.py)
already implement it. The small regression checks the solution's two direction
sets and the actual reflected links and increments for both upper corners
without advancing the solver.
[Test](../../../../tests/test_band2_review_examples.py#L35)

## #131 physical sources and bound outputs

The [independent archival receipt](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/131#issuecomment-7533802347)
identifies the archival originals at `803ad2fff0f864aef5fab608453cbd666a9f9269`
and tree `7c4dea07dbeec2700b9ca3bf57743161b8500a5b`. This round used the
receipt and the [resolved source matrix](source-transfer-matrix.csv) instead
of rereading the private objects. For the twelve rows, the ten distinct
current labeled spans resolve uniquely at their recorded lines. The earlier comparison with the source-binding refresh
`575d3946faa93431f30f93d47e390e12878fc2a4` predates the current source
edits, including the archive-wrapper attribution in II.12.
The ST-P080 span carries the citation correction below. Exact
SHA-256 values are in
[the section inventory](section-inventory.csv). SB/ST addresses refer to
physical PDF pages. Z05 has both outer ZIP and inner checksum evidence.
Z15 is covered by the outer ZIP and has a recorded entry digest, with no
individual entry in the inner `BELEGE.sha256` file.

| Physical source | Bound book output | Treatment and missing proof |
| --- | --- | --- |
| SB-P013 | [III.5 3D contract](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L584), [III.1 evidence context](../../../../book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L39) | Paraphrases the stationary Re=20 control and the transient 3D window, with three velocity slices at 4 s. Missing raw fields, slice planes, configuration and generator. Original plots and pilot-data rights unverified. |
| SB-P017 | [III.9 ablation](../../../../book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex#L70), [III.1 comparison context](../../../../book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L128) | Paraphrases 20/4/6/3 pulse counts, 10.04/6.75 percent model errors and 0.39 percent filter baseline. Pulse IDs, splits, weights and filter artifacts are missing. Rights to the original table and data are unverified. |
| SB-P018 | [III.9 fine-grid countercheck](../../../../book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex#L82), [III.1 comparison context](../../../../book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L128) | Paraphrases the ID and OOD direct/bilinear pairs, with an input prefix. Identified cases, fields, interpolation/evaluation code and models are missing. Film, figure and data rights are unverified. |
| SB-P036 | [III.5 wall mesh](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L721), [II.12 measurement context](../../../../book/canonical/band2/ch22_speicher_parallel_performance.tex#L184) | Paraphrases the about-14-mm first layer and nine/six-layer lift results. Missing coordinates, fields, curves and evidence isolating effects. Original plots and data rights unverified. |
| SB-P055 | [III.5 3D contract](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L584) | Paraphrases the pilot geometry, outlet and normalization. Cites the public 3D configuration separately. Exact pilot deck, mesh and run are missing. Rights to original geometry material and pilot data unverified. |
| SB-P056 | [III.5 wall mesh](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L721) | Paraphrases 432/1170 cells, directional settings and first radial cell statistics. Missing mesh, generator and exact mapping for wall distances. Rights to original mesh/plot objects and data unverified. |
| ST-P075 | [III.5 discretization](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L623), [3D contract context](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L584) | Paraphrases axial 4-to-8 refinement, ramp distinction and reported signed lift. Missing meshes, states, time series and convergence evidence. Original curves and data rights unverified. |
| ST-P076 | [III.5 discretization](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L623) | Paraphrases two 864-cell meshes and signed lifts for axial vs angular-plus-cross-strip refinement. Missing layouts, fields and local errors. Curves and pilot-data rights unverified. |
| ST-P077 | [III.5 discretization](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L623) | Paraphrases the 1741/2626/3869 element counts and wall targets. Meshes, geometric maps and generator are missing for measuring curvature and first-cell size. Original graphics and data rights unverified. |
| ST-P080 | [III.5 force comparison](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L775) | Reports the ST80 graphical estimate of signed 3D lift (about -0.0109, reading tolerance +/-0.0002), citing John (2006), Fig. 2, p. 848, DOI 10.1002/fld.1080. The figure is referenced; no prose or artwork is reproduced. The rounded T3 pressure/shear/mantle and momentum-balance values are archive pilot aggregates. The same span independently cites Dortmund BenchValues for the 4.000 s sample and uses a hypothetical scale check and the reported ST84 same-pressure quadrature as diagnostics. Historical SI force integrals, the exact T3 revision and postprocessing remain unavailable. Force time series, fields and the evaluation chain remain missing. Rights to archive force assets and the John/Wiley figure are unverified. The adjacent Z09 2D3 table uses John (2004), DOI 10.1002/fld.679. |
| ZIP-Z05 | [III.5 cycles](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L850) | Paraphrases 14 sampled cycles in `belege/dortmund_2d2_L2_cycles.json` and derives the first-period `T=0.34 s` and `St=5/17`. Missing full series, continuous extrema, starting field and historical run attribution. Rights to the JSON and underlying data unverified. |
| ZIP-Z15 | [II.12 archive-wrapper paragraph](../../../../book/canonical/band2/ch22_speicher_parallel_performance.tex#L204) | Describes monotonic walltime, child CPU/RSS and exit status from a static reading of `measure_run.py`. Missing command, rank/phase accounting, `timing.json` and `process.log`. Script redistribution rights unverified. |

These rows bind citations, paraphrased facts and original arithmetic. The
nearby III.5 probes, pressure cells and mirror-position graphics are separate
author-drawn schematics; their exact labels and distinct source bindings appear
in the [source object register](source-object-register.md#new-drawings). The
pinned outputs reproduce no cited original image, film, table design, code file
or data file from these twelve rows. Archival identity and the book bindings
supply neither an object-specific license nor a numerical reproduction receipt.

## Focused checks and handoff

The offline pytest selection ran the upper-corner regression, source-matrix
address resolution, separation of teaching/reproduction/rights statuses,
Z05 and ST80 arithmetic and exact inventory binding. Five tests and both
corner subtests passed. That D2Q9 inventory refresh changed only the
`sol:II_11_4` section row; the listing inventory and source-transfer matrix
were byte-identical in that round. As a negative control the new regression rejects the
pinned old solution at the missing side-only classification. Git whitespace,
ASCII, Python lint and the ledger's local links were checked. The next
independent check can compare this ledger with the exact child, confirm the
D2Q9 correction and identify the remaining contract and test gaps.
