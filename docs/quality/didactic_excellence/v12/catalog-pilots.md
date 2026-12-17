# ARGESIM source crosswalk

[catalog-cli.csv](catalog-cli.csv) identifies 75 local CLI registrations across
24 families, their static runner entrypoints and Appendix B anchors.
The four pilots below check printed definitions, counting eleven top-level
tasks and twelve mapped parts. Appendix B's `validated` and `implemented`
are local catalog labels, not official numeric verdicts. The [v12 scope
decision](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/134#issuecomment-7536853084)
requires an independent check of the originals, teaching principle, book
claims and explicitly stated limits. The empirical gaps below remain OPEN
or NOT VERIFIED and move to #153 after v12, as does the rest of the catalog.

## Original editions read

| Definition | Printed pages | SHA-256 |
| --- | --- | --- |
| [C10, SNE 6(18), 1996](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C10/C10-definition.pdf) | 32-33 | `2c1aa93f4dbd6262e654a4b49410bc0f782f943dce04539d1ae40a123a642182` |
| [C13R, SNE 17(1), 2007](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C13/C13-definition-2.pdf) | 49-52 | `7809746abdadc7923781667c7fefeccaffa16c96ab66ef8f0360b1a89afe48a5` |
| [C19, SNE 15(44/45), 2005](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C19/C19-definition.pdf) | 51-52 | `86805fc5eb67a5ed2ec15f56e913404366f71c6b6fffdbbd8f6ecb92c00becbf` |
| [C19R, SNE 16(3-4), 2006](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C19/C19-revised-definition.pdf) | 63-66 | `a2f7aa1595c3c2cbe4ffe027b9c29211ad842f74cf5ffbda8fc91ea761fb3d53` |
| [CP2, SNE 17(1), 2007](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/CP/CP2-definition.pdf) | 53-56 | `fa692210cea36e69aedc5e86f9ae9d530c9a67264134d8f4377b1573ec5044ce` |

## Tasks and controls

| Printed task and source | Local CLI | Given and requested | Evidence and limits |
| --- | --- | --- | --- |
| C10 i(a), p. 33 | `C10 A` | Five philosophers initially think. Thinking and eating durations are discrete uniform on 1 to 10. Run to deadlock. Report durations for thinking, waiting and eating by philosopher and in aggregate with dispersion, plus chopstick utilization. | The teaching analysis distinguishes completed waits from intervals truncated at deadlock. The local implementation includes both in the same waiting statistics; this is not separate accounting. Same-run reference NOT VERIFIED. |
| C10 i(b), p. 33 | `C10 A` | Same run. Show the queue or equivalent event trace at a simultaneous acquisition and its resolution. | At a contested stick the right neighbour requesting it as their left stick wins. Check order and resource identity. Full same-run trace NOT VERIFIED. |
| C10 ii, p. 33 | `C10 B` | At least 50 runs ending in a deadlock. Report extrema of the deadlock times. | Per-seed proof of endpoint and distinction between deadlock and a run limit NOT VERIFIED. |
| C13R A, p. 52 | `C13 A` | Linear and nonlinear models, controller and brake off. From rest, drive force 160 N through 15 s. Disturbance at 4 s through 7 s for -750, -800 and -850 N. Load-position difference in metres near steady state around 2000 s. | Impulses are +150, 0 and -150 N s. The [existing linear witness](../../../C13_REFERENCE_ANALYSIS.md) is scoped to the three linear endpoints. Nonlinear independent reference and historical variant equivalence NOT VERIFIED. |
| C13R B, p. 52 | `C13 B` | Nonlinear dynamics, control and brake. Setpoints 3, -0.5 and 3.8 m at 0, 16 and 36 s. Force -200 N at 42 s for 1 s. End at 60 s. Display cart and load positions, angle and brake status. | Brake flag is a Boolean time trace. There is no independent position and event-time reference in this candidate. |
| C13R C, p. 52 | `C13 C` | Adds diagnosis and emergency stop. B schedule plus +200 N at 46 s for 1 s. Include latched emergency state. | The printed 0.1 s clock and the interpretation of observer coefficients require reconciliation. Independent acceptance of the diagnostic trace remains NOT VERIFIED. |
| C19R A, pp. 64-65 | `C19R A` | No degradation. Constant 2 mg/s at (0,0), domain -10 to 60 m by -20 to 20 m. Compare absolute concentrations and differences across x=50 m at 50, 100 and 150 days. | $10^{-5}$ m/s gives 0.864 m/day. The printed prose gives about 1.7 m/day. Record the chosen edition and scaling before any field comparison. |
| C19R B, pp. 65-66 | `C19R B` | Begin from the steady plume. Plant centres (40,5) and (40,-5) m, influence radius 5 m. Report sections at x=30, 40 and 50 m after 100 days. | Use sink-sign-consistent notation. With positive decay coefficient, a parcel spending one million seconds in the sink retains 10 percent. CLI and helper profiles are different outputs. Matched field NOT VERIFIED. |
| C19R C, p. 66 | `C19R C` | Same starting condition. Weekday night operation and continuous weekend operation. Compare switched and continuous concentration at (50,0) from 0 to 150 days. | The (5,0) near-field probe in the local teaching example is not the official (50,0) trace. Specify day origin and endpoints explicitly; exact trace and reference agreement NOT VERIFIED. |
| CP2 C1, p. 54 | `CP2 1` | Draw damping from 800 to 1200 kg/s independently per trajectory. Produce mean displacement for 1000 trajectories at 0.01 s resolution through 2 s and document timing. | With 450 kg and 9000 N/m, the undamped angular frequency is sqrt(20) per second. Samples or clock variants in local runs require separate labels. |
| CP2 C2, p. 55 | `CP2 2` | Lid-driven square cavity. A 257 by 257 lattice runs for 350000 steps, Re=1000, lid 0.1 in lattice units, initial velocity zero and density one. Obtain normalized steady velocity magnitude and speedup relative to the serial case. | Distinguish timer scope and wall convention. The external Dortmund cylinder, different Reynolds sweeps, and auxiliary solver variants have independent evidence. No new flow solution is claimed. |
| CP2 C3, pp. 55-56 | `CP2 3` (sample comparison only) | Fixed endpoints. Request time traces at L/2 and 3L/4, two spatial profiles, a space-time surface and speedup. | `CP2 3` calls `cp2_task3_compare`. Defaults return numerical and analytical pairs at 3L/4 and L/2 at 0, 5, 8 and 10 s plus the maximum absolute error. The separate Python helper `cp2_task3_swinging_rope` has no registered CLI task. It returns traces, profiles at 5 and 8 s and a surface over 0-10 s. Both use the corrected default nu=0.06. Keep the printed nu=0.6 and requested 15/30 s profiles distinct. Neither entry point measures speedup or establishes archived parity. |

Primary definitions describe model and output requirements. The [pilot review](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/134#issuecomment-7483929228)
also identifies separate C13 harness and C19 helper issues. This candidate
makes no equivalence claim for their historical numeric output.
