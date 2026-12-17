# Band II: scoped source recheck (#125)

Compared the public [frozen-review summary](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/125#issuecomment-7479524720) with the source at the private author base and the corrections in this delta. The summary binds 23 FAIL and 17 NOT VERIFIED to the old inspected draft but does not enumerate individual IDs. Neither the original finding ledger nor a one-to-one mapping was recovered. `BII-Rxx` are new recheck IDs for the published categories, **not historical finding IDs**. A PASS below covers only the named text or hand check; it is neither runtime parity nor independent acceptance.

| Recheck | Current anchor | Observed evidence / boundary |
| --- | --- | --- |
| BII-R01 Observer ordering | II.1 `sec:II_1_events` | PASS (text): `_record_step` precedes event observation on accepted steps. NOT VERIFIED: complete callback and reset ordering against the implementation. |
| BII-R02 RK / FSAL | II.2 `satz:II_2_fsal`, `alg:II_2_adaptive_fsal` | PASS (text/arithmetic): a rejected trial preserves the left state; a pure reset from 1 to 3 for `y' = -2y` invalidates -2, requiring -6. No new solver test. |
| BII-R03 Radau and Newton | II.3 `subsec:II_3_radau`, `sec:II_3_newton` | PASS (text): exact cubic-RHS endpoint quadrature is not an order measurement; the fixed-T check uses `R(-2/N)^N`. Newton separates the updated raw defect from the preconditioned defect. Full convergence and fallback coverage NOT VERIFIED. |
| BII-R04 Linear solver workload | II.3 `subsec:II_3_heat_thomas` | PASS (scope): the tridiagonal worked example describes elimination and factor reuse; sparse direct vs. FGMRES is a comparison design, not measured runtime. The matched matrix and cylinder solve remain NOT VERIFIED. |
| BII-R05 C13 archive editions | II.4 `subsec:II_4_c13_dae`; `docs/C13_REFERENCE_ANALYSIS.md` | PASS (separation): the DAE description, separate linear A witness, and 2006/2007 load-friction distinction do not validate nonlinear or controlled traces. Historical harness/model equivalence NOT VERIFIED. |
| BII-R06 C13 trace and early return | II.5 `subsec:II_5_c13_ereignisse`, `alg:II_5_c13_zoh` | PASS (static): `C13Controller.step` returns before observer/timer after latching; `c13_controlled_study` appends again at the terminal sample. `600 - 77 = 523` braking intervals plus one repeated terminal flag gives 524. No continuous guard in that path; no new trajectory. |
| BII-R07 DEVS confluence / elapsed time | II.6 `def:II_6_atomic_devs`, `alg:II_6_devs_scheduler` | PASS (text): external before `ta`, confluent at simultaneous expiry and input; elapsed time belongs to the state/clock contract. Serial callback dispatch is not the parallel-DEVS coordinator. HSP-DEVS parity NOT VERIFIED. |
| BII-R08 QSS local time / tie | II.7 `bsp:II_7_coupled_qss1_calendar` | PASS (worked example): both updates at 1/4 precede recomputing slopes; the cancelled 5/4 entry does not advance time. General local-origin and coupled-calendar parity NOT VERIFIED. |
| BII-R09 LIQSS pairs and CheQSS end/tie | II.8 `alg:II_8_mliqss`, `eq:II_8_cheqss_poly` | PASS (text): paired publication and the self horizon vs. separate 1.001-quantum guard are distinguished. End-at-horizon/tied-event implementation contract remains NOT VERIFIED. |
| BII-R10 Scheduler and profiles | II.9 `eq:II_9_sort_key`, `eq:II_9_bag_cost` | PASS (text): macro/micro ordering, tombstones and stale skips are explicit; a single logical pop is not worst-case logarithmic in live entries alone. Profile/replay equivalence NOT VERIFIED. |
| BII-R11 CMB / Time Warp | II.10 `eq:II_10_lbts`, `eq:II_10_gvt` | PASS (text): conservative strict-less-than safety and in-transit positive/anti-message bounds are separate. Exact rollback/calendar implementation trace NOT VERIFIED. |
| BII-R12 D2Q9 corners and guards | II.11 `sec:II_11_raender`, `alg:II_11_d2q9_step` | PASS (geometry/kernel read): 3 missing links on a straight lid, 5 at a lid corner; `step_d2q9` dispatches different branches. Positive density is a teaching precondition, not a verified fallback. The M3 table reports whole-run mass differences, not isolated corner error. |
| BII-R13 M3 scalar vs. field, CP2 workload | II.11 `tab:II_11_cavity_mass`; II.12 `subsec:II_12_messvertrag`, `tab:II_12_m3_scaling`; `bm:CP2` | PASS (scope): M3 `65^2` / 400-step scalar and layout summaries are not the official `257^2` / 350000-step C2 case. Field parity and matched timer receipts NOT VERIFIED; empirical follow-up is #153. |

Unmapped historical IDs, full semantic coverage and the listed NOT VERIFIED
items stay open. The smallest historical reconciliation input is the frozen
finding ledger with exact IDs and anchors, or an independently executed new
source review with row-by-row dispositions on the delivery pin. No new
simulation, benchmark, build, hosted CI or release is implied by these rows.
