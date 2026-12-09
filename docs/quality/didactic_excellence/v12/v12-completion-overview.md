# v12 completion overview after the targeted author corrections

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
| #125 Band II | II.2 `subsec:II_2_fsal`: pure reset invalidates stale slope (-2 vs -6). II.3 `subsec:II_3_radau`: exact cubic-RHS endpoint distinguished from fixed-T order-5 test. `tests/test_v12_review_corrections.py`. ESDIRK sources unchanged from d80138f. | Targeted corrections only; NOT VERIFIED: disposition of all 23 historical findings and semantic/layout remainder. |
| #126 Band III | III.9 exercise beside `satz:III_9_conformal`: all 12 jointly exchangeable and almost surely distinct; common-U counterexample. III.5 `subsec:III_5_dfg`, `ex:III_5_dfg_druckkraft`, `subsec:III_5_dfg_dof_probe`, `par:III_5_dfg_exitcode`. | NOT VERIFIED: full chapter/algorithm DoD and layout outside this delta. UQ theorem and implementation retained. |
| #127 Atlas | `book/figures/band3/atlas/cards.csv`, `docs/quality/didactic_excellence/figure_audit/atlas_v12_intake.json`, `docs/quality/grand_revision/traceability/manifests/v12_fig_atlas.json`; no atlas delta. | NOT VERIFIED: independent acceptance of all 20 current cards, embedding/provenance/rights and print readability. Historical 17/17 not transferred. |
| #128 Listings | `listing-inventory.csv`; no listing conversion in this round. | NOT VERIFIED: complete algorithm/API/lab contract crosswalk, independent remainder disposition and layout. |
| #131 Sources | `source-transfer-matrix.csv`: original 169 identities/statuses retained, only resolved line bindings regenerated; unchanged checked regenerator. `additional-pdf-transfer.md`: five selected physical pages, new bounded prose plus redundancy decisions. | NOT VERIFIED: empirical reproduction, missing raw objects, object rights and independent acceptance of this new delta. Twelve aggregate OPEN rows remain OPEN. |
| #133 Guide | `source-transfer.md` editorial standard and `additional-pdf-transfer.md`; two exact sample hashes verified, selected pages text-read. `findings.md` retains FNO-02 FIXED, FNO-05 SUPERSEDED with PDF gate, QSS-03 NOT VERIFIED. | NOT VERIFIED: independent integrated guide/pilot verdict and remaining coupled-calendar parity. No whole-PDF acceptance inferred from selected pages. |
| #134 Pilots | `catalog-pilots.md` task-level definitions and limitations, `catalog-cli.csv`. v12 scope exclusively C10, C13R (local CLI C13), C19R, CP2. | NOT VERIFIED: four specific independent candidate PASS receipts including data/reference/rights/readability. Missing details below. #153 rest catalog untouched. |
| #138 Graphics registry | `book/figures/figure_registry.csv`, `book/figures/figure_registry_band3_v11.csv` (43 rows including 20 atlas cards); current W05 JSON in the private package `logs/w05.log`, atlas intake above. Static checks are recorded separately at the exact candidate. | NOT VERIFIED: consolidated independent registry/provenance/rights/integration and PDF receipt. W05 is not rights clearance. |

## Missing specific pilot evidence (#134 only)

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

No new CFD/training, PDF/hosted CI, push, GitHub post, merge or release.
The private testmatrix records actual commands, counts, deselections and skips.
No historical finding is silently closed by a static or author-only check.

## Round 2 source follow-up

See [bounded existing-evidence review](bounded-evidence-review.md) for concrete
existing pilot controls and the smallest missing per-pilot/per-issue receipts.
The static catalog has 75 local rows, not 75 independently accepted tasks.
[Inventory contract](inventory-contract.md) binds 830 section blocks and 82
listing blocks to the current source, with a stale-paragraph negative test.
The prior round target is the historical reference; current delivery pin and
W05 output are recorded in the private package. No total-source PASS follows.
