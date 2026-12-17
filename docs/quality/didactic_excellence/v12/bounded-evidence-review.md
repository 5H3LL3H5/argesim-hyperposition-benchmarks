# Bounded existing-evidence review, correction round 2

Read-only search of the four existing pilot tests/model files, catalog-pilots,
C13_REFERENCE_ANALYSIS and its dated JSON, CP2 operator JSON, chapter 16 and
README members of the two named CP2 ZIPs. No new pilot, CFD or training run;
no complete archive/data audit. File hashes and grep/path inventory are in the
private delivery logs. 75/75 static CLI mappings are not pilot acceptance.
Only C10, C13R (CLI C13), C19R and CP2 belong to #134; #153 is untouched.

| Pilot | Existing, narrowly usable evidence | Smallest missing evidence / allowable teaching claim |
| --- | --- | --- |
| C10 | `tests/test_argesim_c10.py::test_c10_simultaneous_access_resolved_correctly` checks the synthetic t=17 conflict. Model `run_c10_simulation` detects all WAITING_RIGHT; `c10_task_b` selects seeds 0..49. Utilisation divides by termination_time; duration means use recorded intervals. Tests only assert positive endpoints, not per-seed final states. `c10_validation.md` reports seed 42 aggregate numbers without an event ledger. | Need a pinned per-seed terminal-state/empty-event justification and same-run duration/utilisation denominators plus actual conflict event trace. No such complete receipt found in this bounded search. Teaching claim: implemented priority rule and local synthetic conflict control, not independent deadlock statistics PASS. |
| C13R | `docs/C13_REFERENCE_ANALYSIS.md` and `docs/evidence/c13-reference-20260928.json` separate 2006/2007 damping. DOP853 is a shared-equation comparison; independent linear A uses a separate matrix-exponential formulation. `tests/test_argesim_c13.py` checks 3.1-s brake onset/release, emergency latch and disturbance schedules; document reports nominal B 0/601 brake samples and C 524 latched samples. | Need independent nonlinear A oracle for 2007 parameters; matched B position/brake/event traces and C observer/diagnostic/latch trace with 0.1-s clock. Existing local tests are not independent trajectories. Teaching claim: linear A and local switching examples only. |
| C19R | `tests/test_argesim_c19.py::test_table_one_parameters_and_independent_downstream_reference` binds 1e-5 m/s = 0.864 m/day. Heat-kernel and Green point references, conservative source/flux tests and weekday/weekend switch test exist. `catalog-pilots.md` retains printed approximately 1.7 m/day conflict and helper/CLI distinction. | Need explicit edition/scaling disposition attached to matched A/B full profiles and common steady start; C switched/continuous (50,0) series with day-origin/endpoints. No complete matched-field/calendar receipt found. Teaching claim: stated-parameter analytic points and schedule mechanics only. |
| CP2 | C1 source delegates timed serial/parallel work to benchmark_ordered_map; tests use 8 samples. C2 chapter `docs/lehrbuch/gesamtausgabe/kapitel/16.md` reports 257^2/350000 historical D2Q9 field metrics. ZIP `CP2_Kavitaet_257_QSS_Profil_eb1e551.zip` README describes only eight QSS segments, not full-run certification. `CP2_D2Q9_Ursache_Slowdown_257.zip` README distinguishes 1024-step pilot from reported full-run slowdown. C3 CLI `CP2 3` calls `cp2_task3_compare` (default numerical/analytical pairs at two positions and 0/5/8/10 s with maximum error). The separate Python helper `cp2_task3_swinging_rope` supplies traces, 5/8 s profiles and a surface through T=10. It is not a CLI task. Neither measures speedup. The operator JSON also uses 5/8 s. | Need C1 pinned 1000-sample timer-scope/raw timing receipt; C2 matching archived full-run fields/times/model pin and independent comparison receipt (not a new run); C3 disposition of printed 15/30 vs corrected 5/8 with exact variant-matched profiles. Teaching claim: corrected-variant Fourier control and clearly historical, bounded archive reports. No four-part pilot PASS. |

## Remaining source criteria outside the targeted delta

| Issue | Established source criterion | Smallest missing evidence |
| --- | --- | --- |
| #124 | All inventoried Band-I source blocks now mechanically current. | One per-section independent DoD disposition tied to this source inventory; layout remains a later separate gate. |
| #125 | Accepted FSAL/Radau and preserved ESDIRK changes; current block boundaries/hashes. | Reconcile the 23 historical findings individually against their exact current anchors; no bulk closure. |
| #126 | Accepted UQ/Dortmund teaching subset; precise pressure-space and RMS correction in this delta. | Remaining Band-III chapter/algorithm source verdicts with matched units, contracts and evidence. |
| #127 | Current 43-row band3_v11 registry includes 20 atlas cards; static W05 and trace checks. | Independent 20-card integration/provenance/rights verdict; historical 17/17 is not transferable, PDF readability later. |
| #128 | 82 listing/algorithm blocks, exact current boundaries/hashes, historic kinds retained. | Per-block mathematical input/output/invariant/failure contract versus API/lab disposition, not inventory counts alone. |
| #133 | Selected five PDF pages and accepted teaching corrections; FNO-02/FNO-05 historical dispositions retained. | Independent integrated guide/rubric disposition and QSS-03 coupled-calendar parity; no whole-PDF acceptance. |

All missing items remain NOT VERIFIED. No claim that absent evidence is absent
from every repository archive or Drive file; this search was intentionally bounded.
