# v12 completion overview after the targeted author corrections

Use the [pre-v12 Harness rules](harness.md) for issue, source and artifact handoffs.

Scope: local candidate descended from d80138f446334c474242116339b1ef7bc0ae5a44,
identified by commit/tree in the private delivery receipt. Author evidence,
not Astra acceptance. The read-only private issue matrix (SHA-256
9bef80ca9de7078ae9153d5d55e94c87506fea12eb3b080f3fd2554a0c54119f)
is the historical routing source, not a live status update. No issue closed.
The independent review of d80138f has SHA-256
3e7e1bb56dacc1902ac52ba7400b67a0c53fcdd395499de9d342f6d73164dee1.
Its partial PASS is limited to its stated pin and scope.

| Issue | Exact current evidence / author disposition | Completion / missing evidence |
| --- | --- | --- |
| #124 Band I | `section-inventory.csv`; no Band I delta in this round. | NOT VERIFIED: current complete Band I DoD verdicts and layout receipt. |
| #125 Band II | [Scoped source recheck](band-ii-evidence.md): 13 current anchors/checks for the published categories, including the II.5 latch/flags and II.11 wall/corner correction. | NOT VERIFIED: individual disposition of the historical 23 FAIL / 17 NOT VERIFIED; new IDs are not a reconstructed historical ledger. Independent semantic/layout review remains open. |
| #126 Band III | III.9 exercise beside `satz:III_9_conformal`: all 12 jointly exchangeable and almost surely distinct; common-U counterexample. III.5 `subsec:III_5_dfg`, `ex:III_5_dfg_druckkraft`, `subsec:III_5_dfg_dof_probe`, `par:III_5_dfg_exitcode`. | NOT VERIFIED: full chapter/algorithm DoD and layout outside this delta. UQ theorem and implementation retained. |
| #127 Atlas | `book/figures/band3/atlas/cards.csv`, `docs/quality/didactic_excellence/figure_audit/atlas_v12_intake.json`, `docs/quality/grand_revision/traceability/manifests/v12_fig_atlas.json`; no atlas delta. | NOT VERIFIED: independent acceptance of all 20 current cards, embedding/provenance/rights and print readability. Historical 17/17 not transferred. |
| #128 Listings | `listing-inventory.csv`; no listing conversion in this round. | NOT VERIFIED: complete algorithm/API/lab contract crosswalk, independent remainder disposition and layout. |
| #131 Sources | `source-transfer-matrix.csv`: original 169 identities/statuses retained, only resolved line bindings regenerated; unchanged checked regenerator. `additional-pdf-transfer.md`: five selected physical pages, new bounded prose plus redundancy decisions. | NOT VERIFIED: empirical reproduction, missing raw objects, object rights and independent acceptance of this new delta. Twelve aggregate OPEN rows remain OPEN. |
| #133 Guide | `source-transfer.md` editorial standard and `additional-pdf-transfer.md`; two exact sample hashes verified, selected pages text-read. `findings.md` retains FNO-02 FIXED, FNO-05 SUPERSEDED with PDF gate, QSS-03 NOT VERIFIED. | NOT VERIFIED: independent integrated guide/pilot verdict and remaining coupled-calendar parity. No whole-PDF acceptance inferred from selected pages. |
| #134 Pilots | `catalog-pilots.md`, `catalog-cli.csv`, and Appendix B: v12 teaching scope is C10, C13R (local CLI C13), C19R and CP2. | Independent book/label review NOT VERIFIED. Unverified numerical evidence below goes to #153 after v12; it is not a v12 release gate. |
| #138 Graphics registry | `book/figures/figure_registry.csv`, `book/figures/figure_registry_band3_v11.csv` (43 rows including 20 atlas cards); current W05 JSON in the private package `logs/w05.log`, atlas intake above. Static checks are recorded separately at the exact candidate. | NOT VERIFIED: consolidated independent registry/provenance/rights/integration and PDF receipt. W05 is not rights clearance. |

## Anchor evidence since a6b91e26

This addendum started at `a6b91e26fbdded4f39964c61c7ee38ae006963fd`.
The #126 entry for `sec:III_1_experimente` now includes the C05 clarification
in `77c8d4dac2f791778f60cb78f01956d4ff0dcada`. The updated hash covers
the current section. The earlier audit covers only its original scope.
The SHA-256 beside
each anchor identifies the enclosing [section](section-inventory.csv), or the
exact [listing](listing-inventory.csv) for an `alg:` label. Every listing
below has inventory kind `MATHEMATICAL_ALGORITHM`. The evidence column names
the independent input and the facet it supports. The
last column lists what still needs an independent verdict. The archive counts,
repeat-count cases and hand calculations are author checks for Astra to review.

| Issue and current anchor (SHA-256) | Independent evidence, dependencies and result | NOT VERIFIED |
| --- | --- | --- |
| #124 [`def:I_5_fehler`](../../../../book/canonical/band1/ch05_ode_explizit.tex) in `sec:I_5_konvergenz`, `8de8902df5d26f8c0d91b15c185048bc1401a6fc045dc50d48cc0e94f13eea1d`, also `satz:I_5_konvergenz` in that block | PROOF-01 reconstructed the error recurrence on these exact section bytes. Starting a single step at the exact state gives the defect `tau`. For sufficiently smooth solutions, `d = tau/h` turns its uniform bound `C h^(p+1)` into `C h^p`. On a fixed finite interval take sufficiently small uniform `h=(T-t0)/N` and an increment uniformly Lipschitz in the state with `L_Phi >= 0`. Summing the recurrence gives order p for exact start. A perturbed start retains its amplified initial error. For `L_Phi=0` the sum has n terms without division by L. | Application to the rest of I.5 and its exercise/solution pairs. |
| #124 [`satz:I_6_ordnung`](../../../../book/canonical/band1/ch06_rk_adaptiv.tex) in `sec:I_6_ordnung`, `699a6bb183cc80f3c7b146ff129379f8bd007299fd64791604cfd974faf4551e` | PROOF-01 reconstructed the RK order conditions on these exact section bytes. The displayed derivation starts at the exact state for a smooth scalar autonomous RHS and explicit stages with `c=A1`. As a rational control, Kutta's three stages with `c=(0,1/2,1)`, `a31=-1, a32=2` and `b=(1,4,1)/6` give `sum(b), b.c, b.(c^2), b.(A c) = 1, 1/2, 1/3, 1/6`. | Independent review of the remaining I.6 examples and exercises. This control covers terms through order three. |
| #126 [`tab:III_1_suites`](../../../../book/canonical/band3/ch23_methodik_vergleichsstudien.tex) in `sec:III_1_experimente`, `97da648b2e8fd3c52e878d2b6fac1a337d04c1ccb938863b9f90273a7da17528` | The [Band III audit](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/126#issuecomment-7473475765) at `626456e` separated archived measurements from reproduction (comment body SHA-256 `89c606c925d942f3d430574cec5cfb4374fd2d91b80a03b9052e584c64850edb`). Counting the four CSVs in [the cited archive](../../../lehrbuch/gesamtausgabe/daten) gives 399, 456, 520 and 138 rows in table order. In `qss-extension.csv` (SHA-256 `56d65b536115049e39c7f1309deb899a07ee49c92f9d9ca75863c97d7c335802`) 350 rows have both time and normalized error. C05 has 0/57 passes, so the right-hand solved fraction is bounded by 7/8. | Independent execution of the reported timings and benchmark measurements. Counting archive rows also gives no evidence for the separate measurement-planning experiment. |
| #126 [`alg:III_9_hybrid`](../../../../book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex) in `sec:III_9_algo_code`, `80ce63cc9eaa01c5ff06fd320a5a3af2373953254d045a4a552aee9b14b35ac3` | Astra compared the listing with [`HybridCorrectedSolver.forward_with_diagnostics`](../../../../argesim_benchmarks/solvers/sciml/operators.py) at `7daefb602ccc4ee3e917feff3da0000ef4c170ee` in the direct review message. The chapter (including both referenced weight equations) is unchanged. The listing hash and the whole implementation SHA-256 `0bc7d77ddca423055f53d7189fc62650b05a565bd46b1ae77c5389b59f94ab5f` match both pins. With fallback configured, hard-off rows bypass prediction. Invalid predictions use fallback, and finite predictions with weight at least 0.999 retain the raw output. Without fallback, prediction errors surface. The prototype makes no projection, goal-error or certification decision. | A general error guarantee or independent whole-chapter verdict. The supplied review message has no separate receipt file or digest. |
| #128 [`alg:III_6_diagnosis`](../../../../book/canonical/band3/ch28_parallelisierungsstudien.tex) in `subsec:III_6_cluster`, `8ad6b1b6408eea3710d36d9aab2e7727584fd0989f9c57d03e1ba1477c4ed80b` | The #128 crosswalk below found five vs nine at `626456e` (old listing SHA-256 `7ccfe45fe48da865a08a79dd058204863255add13dd4f6c0e197e7eab5bffd97`). The current listing says an odd number of at least nine timed runs after warm-up. [`measure_task`](../../../../argesim_benchmarks/performance.py) lines 114-118, file SHA-256 `f4f2f37461afe0ba48277ccf3c7828d5f4f735edd97ae88d9a44081eabb6a22f`, rejects 5, 8 and 10, admits 9 and 11 for nonnegative warm-up, and rejects negative warm-up. This supersedes the repeat-count finding only. | Timing reproduction and other scaling or bottleneck diagnoses. |
| #128 [`alg:I_3_radix2_fft`](../../../../book/canonical/band1/ch03_mathematische_grundlagen.tex) in `subsec:I_3_dft_fft_einstieg`, `0953b4b03ea5565c7fd5f60dfe1fbc79bcfdab27f8266407eb781fa0981ab8ea` | The #128 crosswalk distinguishes the unnormalized forward transform in `labs/core_bachelor/experiments/beispiele/fourier_operator.py::fft` from the orthonormal spectral layer. The independent #133 pilot recomputed the Fourier example. The current radix-2 listing rejects an empty or non-power-of-two input, returns the singleton and uses `X=F/N` for the chapter's normalization. The caller may use direct DFT for other positive lengths. | API parity outside that domain and other spectral-layer contracts. |
| #128 [`alg:III_3_hypertime_pseudocode`](../../../../book/canonical/band3/ch25_argesim_hybride_des_systeme.tex) in `sec:III_3_python`, `685e0335982bb37dd7fca4f3b098f4d657f4fa969217511b03c874c0fab61a2c` | The #128 crosswalk checked `nsa_devs/hypertime.py` and `nsa_devs/scheduler.py`, both unchanged since its pin. The matching facet is lexicographic macro/micro time, then priority and insertion order among pending events, with past-time rejection. L2 separately read the time-order and cancellation contract at `eq:II_9_sort_key` (section `sec:II_9_kalender`, SHA-256 `a10ba9774cc099f3e31029e0026ffd18e5a121b75b3e65caf8797e5393621c43`, identical to its reviewed block). The III.3 listing describes a teaching calendar. | Tombstone, event-limit and clock-advance equivalence of the whole listing. The C10 production stick scan is a separate implementation. |
| #128 [`alg:II_11_d2q9_step`](../../../../book/canonical/band2/ch21_pde_lbm_solver.tex) in `sec:II_11_algorithmus`, `0435d3e901949a017da4db05f531dd9bd291df50e8f04d0300004468852ad160` | L2 below checked this exact block for positive input density, old/new buffers, one finite tick and moving-wall reflection. The #128 crosswalk reconciled the negative outgoing push sign with the positive incoming pull sign (opposite lattice vectors). | A runtime density fallback or full-field accuracy. |
| #128 [`alg:III_5_lbm_pseudocode`](../../../../book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex) in `sec:III_5_python`, `126ad9acc8c2636a7cb9ea150af7a1c9336a6272f3ee5d352222b69971866c6d` | The crosswalk distinguished north-lid-priority teaching links from stationary production corners. Astra's reviewed change from `7daefb6` to this pin (binary diff SHA-256 `ef5a9035264582094fd429872ba95882ed413eb65c09fba15b7131c9747631fa`) covers the new guards: finite tau > 1/2 and finite lid speed, integer nx >= 1 and ny >= 3, finite positive density before division. `labs/core_bachelor/experiments/beispiele/lbm_d2q9.py` uses reference density one in the link correction. | Numerical equivalence to the stationary-corner production kernel or any full cavity run. |
| #133 | [DAE and MPC worked examples and reading-sample comparison](source-transfer.md#editorial-standard-133) bind the current anchors to PROOF-03, PROOF-07 and the independent pilot. | Independent reread of the corrected III.11 prose and separate print review. The table records the scoped I.8 and Waermestab/FNO source results. |

**Independent inputs.** Each [mathematical reconstruction](../mathematical_reconstruction)
names its reviewer, premises and source hashes at `4741c21574a58c48247847b1af11e540136f3f19`.
Those hashes match the pinned chapter files. SHA-256 of the reconstruction JSON:

| Input | SHA-256 |
| --- | --- |
| [PROOF-01 (I.5/I.6)](../mathematical_reconstruction/PROOF-01.json) | `8650d144e859e6d3ffc1c0efaae29a166e9d335035c4a2edb128f4eb938cb4e0` |
| [PROOF-03 (I.8 RATTLE)](../mathematical_reconstruction/PROOF-03.json) | `fcce40db96fa619b25a9baa94cdfb32012846c8dcdf122dd31c42d45418e1e16` |
| [PROOF-07 (III.11 MPC)](../mathematical_reconstruction/PROOF-07.json) | `396957b12165707dccea77cfcdc5036d702c675892520cc8887321ae5c17b9a5` |

The [#128 read-only source assessment](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/128#issuecomment-7479194002)
at `626456e6f2127167b7db0e244ca22726bf40cd48` reports inventory SHA-256
`18d0d18c143be6a587f22b492dd60c67dabfdba7b069cfa2875629c2a1e74a80`
and report SHA-256 `6edd222f6237c6ab018c9c3477336439826f8b5fa17287afe45a3082743da944`.
[L2 and L5](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/114#issuecomment-7536894203)
are LettaHead's scoped source readings at `eec9f956f048899c525ce2184ba0656d4bf13fa9`
(comment body SHA-256 `2520b25b7486636afdc21f7e7c4b7268e712f6c38471539ed550231f69ec89ae`).

**Historical limits.** The [M8 signoff](../reviews/m8_critic_auditor_signoff.md)
(SHA-256 `188f404a7bc505b14712124f9ae7dd587ee861e7e9582cf7e32161f7220527aa`)
audited 337 coverage records and 131 findings at `a84b939e0b9598293468337d9d98c9029248ac9a`.
Astra matched the historical interval hashes at `6b6fb5488208f2c892825cb45e86e523f3d28749`.
These 13 zero-based JSON pointers identify the reviewed **TEXT INTERVAL** only.

| M8 coverage file | JSON pointers within the file |
| --- | --- |
| [m8_band1_p1_coverage.json](../coverage/m8_band1_p1_coverage.json) | `#/coverage_records/9`, `#/coverage_records/16`, `#/coverage_records/17`, `#/coverage_records/31`, `#/coverage_records/59` |
| [m8_band1_p2_coverage.json](../coverage/m8_band1_p2_coverage.json) | `#/records/21`, `#/records/30`, `#/records/35` |
| [m8_band2_p1_coverage.json](../coverage/m8_band2_p1_coverage.json) | `#/records/8`, `#/records/43` |
| [m8_band2_p2_coverage.json](../coverage/m8_band2_p2_coverage.json) | `#/records/2`, `#/records/24`, `#/records/32` |

The II.5 interval (`m8_band2_p1_coverage.json#/records/43`) crosses a current
section boundary. Whole current sections, labs, figures and runtime are outside
these interval matches.

The [runtime receipt](../../../reviews/deep_review_2026-12-07/evidence/runtime_acceptance.json)
(SHA-256 `e8ccd68d52371e5bb70b6cd0aa890283ccc7906ef7810544651ba5805f0b6219`)
records 69 tests and 47 subtests with source parent `fe6bdcadb58f696cc8acf73d7dce8094812ea5b1`.
Its executed `tests/test_deep_review_runtime.py` SHA-256 was
`d64b234ffac55d4791d1aaf00d73e0473d4f480b64bf4f6dc2bfc7b189918271`.
The current file hashes to `932c7639169a3dede5c67513ea33075e960f75125ceed7f1a433e454fe57bdc4`.
Runtime acceptance on this pin remains NOT VERIFIED.

## Deferred empirical pilot evidence (#153 after v12)

- C10: same-run duration denominators and simultaneous-acquisition event trace;
  at least 50 per-seed deadlock endpoints distinguished from censoring/run limit.
- C13R: independent nonlinear A reference; B position/brake/event traces;
  C diagnostic/emergency trace and 0.1-s observer-clock interpretation.
- C19R: edition/velocity scaling disposition; matched A/B fields and initial
  steady plume; C switched/continuous trace with explicit day origin/endpoints;
  helper-versus-CLI outputs remain distinct.
- CP2: C1 sample/timing contract; C2 same 257x257, 350000-step/Re1000 reference
  with timer/wall convention; C3 printed-time conflict and corrected-variant
  pointwise parity. The Dortmund cylinder supplies none of these pilot PASSes.

No new CFD/training, PDF/hosted CI, push, merge or release. Author checks do
not replace the independent source or separately authorized PDF acceptance.
No historical finding is silently closed by a static or author-only check.

## Round 2 source follow-up

See [bounded existing-evidence review](bounded-evidence-review.md) for concrete
existing pilot controls and the smallest missing per-pilot/per-issue receipts.
The static catalog has 75 local rows, not 75 independently accepted tasks.
The [inventory contract](inventory-contract.md) binds every row of the generated
[section](section-inventory.csv) and [listing](listing-inventory.csv) inventories
to current source. A stale-paragraph test exercises that binding.
The prior round target is the historical reference; current delivery pin and
W05 output are recorded in the private package. No total-source PASS follows.
