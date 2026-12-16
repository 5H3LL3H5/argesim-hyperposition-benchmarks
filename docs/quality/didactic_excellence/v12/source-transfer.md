# v12 source transfer and editorial review

## Original source intake (#131)

The original #131 receipt indexed 69 physical pages at `626456e`. At that time
this checkout lacked the per-page ledger and original ZIP and Spiegeltest PDF.
The independent read of 2026-12-08 supersedes the earlier missing status. It
verified all four original files against the hashes below, 11 inner manifest
hashes, and the duplication of ST pages 1-65 by comparison of normalized text,
links and 72 dpi page renders. The author of this follow-up inspected the CSV
and JSON evidence directly. This environment could not open the four private
originals through their source links, so the author byte and page inspection is
NOT VERIFIED. The #133 editions remain distinct.

| Original | SHA-256 | Physical inventory |
| --- | --- | --- |
| `ARGESIM_Referenzprotokoll.pdf` (RP) | `b5e4c6758513f1a091697fe01ab41f7430acaf2da4ea31ae1dd4532be627e811` | 4 pages, RP01-04 |
| `ARGESIM_Dortmund_Solverbausteine.pdf` (SB) | `900ae420819615184c2b154a2e2bb347a33af45cda838762b4d14a1c79c45d9d` | 65 pages, SB01-27 |
| `ARGESIM_Dortmund_Spiegeltest.pdf` (ST) | `a5a9f9bd6cc66a72d8298183d1265641604caea9598c56e9139de60d45a8c2b7` | 84 pages, 65 duplicate links and ST66-84 |
| `ARGESIM_Referenzprotokoll_Quellen.zip` (ZIP) | `d5f109a30fb1e77163112a9bb304c3159df88265be538322bdf3095f91e3639c` | 16 entries, including one directory and 11 manifest-checked files |

The [resolved page and entry matrix](source-transfer-matrix.csv) has 169 data
rows. Of the 153 physical PDF pages, 88 have distinct contents under the review
procedure. Each row keeps the historical decision and status at
`803ad2fff0f864aef5fab608453cbd666a9f9269`. Initial bindings were resolved in the
working tree based on PR #152 head `eec9f956f048899c525ce2184ba0656d4bf13fa9`.
Treat that commit as the integration base. The PR main base was
`fd16647b3a08f2453e329d3e4bba21eb95228bbb`. The CSV `binding_at_integration` field
uses `path:line#label`, with ` | ` separating multiple bindings.
The previous W04 corrections based on `324e864ff7036683c4a971cb60c97a71ff409e8e`
move 14 of the 59 distinct targets. Only the line numbers in that field
change across 95 rows. Source pages, labels, decisions and rights stay fixed.

The follow-up to the reconstruction at
`2f628c8e5aa2195169c47ff02976d71a20de66ab` moves 14 of the 59 targets in 95 rows.
It updates only the line numbers. All 751 addresses keep their paths and
labels. The source pages and decisions remain unchanged.

After W04 at `29af6866cdd6cc7497cbe50d4045409f154bcedb`, line numbers
change for 15 distinct targets in 103 rows. All 751 bindings retain
their paths and labels. Source pages, decisions and rights remain unchanged.

German prose and mathematical symbols in the derived CSV use ASCII spellings.
The externally supplied CSV digest above the editorial guide identifies the
original UTF-8 bytes.
`group_dispositions` names the decision and remaining limit for every group.
`FIXED` covers the named teaching integration. Run evidence and rights have
their own fields. `OPEN` indicates an outstanding row-level transfer item.
`EVIDENCE_ONLY`, `DUPLICATE`, and `NO_TRANSFER` retain a trace without a second
teaching object. The group-level atlas bindings cover all 20 cards. The exact
pairing of every original atlas page with individual cards remains NOT VERIFIED
in this run.

The supplied matrix CSV SHA-256 is
`b2d7cc6da6f0cbdc7fe58d3a3a8f6f083a89e3dc6da0a752a060abf560b08faa`.
The supplied machine-readable review SHA-256 is
`05e69ba8fe95700e0c96540dce532d947e35eb6498c9522d2c1e0b8828c0c218`.
The [object register](source-object-register.md) documents new illustrations,
source lineage, run limits and rights. Source identity, integration, numeric
reproduction, protected materials and print acceptance have separate statuses.

The independent source recheck of `8332605` corrected the disposition of
12 unresolved rows. Their `followup_teaching_transfer`,
`followup_empirical_reproduction` and `followup_object_rights` columns
record three independent decisions. Their aggregate `OPEN` stays in place
for reproduction or rights even where the teaching additions are complete.
`reviewed_evidence_scope` and `reviewed_rights_status` preserve the earlier
audit wording. In particular, Z05 documents 14 individual cycles and
sampled extrema. A full time series, continuous extrema, the start state
and independent replay of the archived run remain open. The follow-up
package supplies the generator and private references to the two exact
checksummed review inputs. The package alone does not include those bytes.

The #133 editorial samples are separate editions. Both were opened and
text-inspected as private inputs during the preceding v12 integration.

| Editorial sample | SHA-256 | Pattern used |
| --- | --- | --- |
| Dortmund Referenzsolver | `e32a664b4af734a6dfcc56a2254dda06edcfa5b11dd0169b8463a9434d07fd6c` | In the frequency and operator sections, use a small control problem before transferring to a changed geometry. State the question answered by each metric. |
| Band III Waermestab Leseprobe FNO | `989c868f554e7b934a5d09fb333fb43221c998519e3c7bd25af047ea2093b7c7` | In the opening heat example distinguish analytic modal attenuation, model structure, soft residuals and solver correction. |

Selected reported facts from physical pages 85-87 now appear in independent
prose; see [the separate additional-PDF register](additional-pdf-transfer.md).
No original sample artwork, raw data or private Drive URL is included in this
checkout. All new atlas visuals are original schematic drawings from
`book/figures/band3/atlas/cards.csv`. The [atlas intake](../figure_audit/atlas_v12_intake.json)
records references, source embeddings, input hashes, and each drawing hash.
No third-party artwork is included in this atlas. Standalone PDF conversion,
visual proofing at publication size and grey-scale print review await #132.

## Editorial standard (#133)

The [six worked comparisons](editorial-examples.md) connect the evidence
to actual examples in all three volumes. Each includes a countercheck
and identifies the base and current text in the section inventory.

Start with the modelled phenomenon and the technical question. Use the figure
to establish the objects or relationships that the equations will express.
Define each symbol and its unit before using it. Derive the operation from the
assumptions, then evaluate it on a worked example small enough to check by
hand. For a procedure, state inputs, outputs, invariant, termination and
failure. End with a countercheck or a limit to transfer. In a proof the
question can be whether the assumptions hold. In a lab retain the executable
code and identify its correspondence to the mathematical operation. Prediction
prompts are optional.

Evidence for worked examples and segmented presentations guides these
editorial decisions. The cited studies have particular populations,
materials, and outcomes. They do not measure learning from this manuscript.

- Sweller, *Cognitive Load During Problem Solving: Effects on Learning*,
  Cognitive Science 12 (1988), 257-285. Design use: keep mechanics and new
  notation from competing in the first worked calculation.
  [DOI](https://doi.org/10.1207/s15516709cog1202_4)
- Atkinson, Derry, Renkl and Wortham, *Learning from Examples: Instructional
  Principles from the Worked Examples Research*, Review of Educational
  Research 70 (2000), 181-214. Design use: place a closely related practice
  problem after an explained solution and vary one condition at a time.
  [DOI](https://doi.org/10.3102/00346543070002181)
- Mayer and Moreno, *Nine Ways to Reduce Cognitive Load in Multimedia
  Learning*, Educational Psychologist 38 (2003), 43-52. Design use: connect
  labels directly to their visual objects, limit unrelated decoration,
  and keep the mathematical statement independently readable.
  [DOI](https://doi.org/10.1207/S15326985EP3801_6)

| Example | Source anchor and issue | Editorial treatment and review status |
| --- | --- | --- |
| FFT and convolution | I.3 `alg:I_3_radix2_fft`, domain and normalization only implicit at several steps | Use the positive bins of the two-tone signal as control values. Show the wrapped index and retain the FFT/DFT distinction. Integrated. |
| DAE constraints | #133 I.8 [`bsp:I_8_rattle_hand`](../../../../book/canonical/band1/ch08_dae_zwangsbedingungen.tex) in `sec:I_8_beispiele`, `7f8f214197ff5c9ed35d8c0e2b65a91965af150b984f4e08597ae7bc4fe67eda` | Start with consistent position and velocity, then check both after projection. PROOF-03 reconstructed this step with a consistent horizontal unit pendulum, initial tangential speed 2 m/s, gravity 9.81 m/s^2 and h=0.1 s. The transverse predictor is 0.15095 m. The positive root restores unit length, and the final velocity is tangent. The example's change since review corrects the projection coefficient to 1/s (q.w divided by q.q). Astra checked the I.8 source path from consistent initialization through projection and all four exercise/solution pairs (`ex:I_8_1` through `ex:I_8_4` with the corresponding `sol:I_8_*`). PDF layout remains NOT VERIFIED. |
| QSS Taylor updates | II.7 `sec:II_7_hysterese`, scalar rate conflated with stiffness | Show the step ratio and reference error for a scalar rate change. Scope any scalar root restart to its assumptions. Integrated for F03. General coupled-calendar parity remains NOT VERIFIED. |
| LBM transport | II.11 `alg:II_11_d2q9_step`, C++ listing as algorithm | State old/new buffers, positive density, streaming and signed reflection before the preserved C++ listing. Integrated. |
| FNO and physics layer | III.8 `subsec:III_8_bildatlas`, sparse coverage of visual paths | Give each card its own diagram and a hand check or explicit control. Separate teaching use of a Dirichlet basis, stored complex weights and empirical results. Integrated. |
| Waermestab/FNO reading sample | #133 `subsec:III_7_waermestab_pinn_operator_hybrid`, [`subsec:III_8_fno`](../../../../book/canonical/band3/ch30_neural_operators.tex) (`2614cf93df3d47437b10dbfee2be09c6c9cad5800f130bdc0ed8624d08543604`), `subsec:III_9_hybrid` | The current section hash includes the small-grid spectral correction, which awaits independent review. Astra recorded a source-method PASS for [original pp. 1-2](additional-pdf-transfer.md) (125296 bytes, SHA-256 `989c868f554e7b934a5d09fb333fb43221c998519e3c7bd25af047ea2093b7c7`). The text distinguishes one PINN problem, an operator across profiles, and a hybrid with classical stopping. The original uses dimensionless time 0.025. The book deliberately uses 0.02 and initial amplitudes (1, 0.5) K, giving (0.82087, 0.22702) K by analytic modal damping. |
| MPC | #133 III.11 [`bsp:III_11_qp_hand`](../../../../book/canonical/band3/ch33_mpc_kranregelung_c13.tex) in `sec:III_11_handrechnung`, `1cd80b8e34029776c8924263c5fe75351cf9c3816f56b2fdd8ea6216b035cf06` | Predict the first unconstrained move, then check the active constraint. PROOF-07 reconstructed this two-step double-integrator example. With dt=1/2, Q=P=diag(10,1), R=1/10, initial state (-1,0) and previous input zero, det(H)=14801/25600. Under input bound 3/2 and step bound 1 the optimum is (1,85/81). The first slew limit has multiplier 26999/12960 and the second gradient component is zero. The separate stationary calculation at wind force -40 N gives angle -40/981 rad and holding force +40 N. These hand results do not reproduce the archived closed-loop trajectory. Independent review of the full III.11 prose after the C13 solver-contract and observability corrections remains NOT VERIFIED. |

| Review question | Source check | Independent review |
| --- | --- | --- |
| Can readers locate equations, definitions and figure targets? | Verify label paths, registries and references. | Read a complete worked example and recompute it. |
| Can the procedure fail or stop? | Inspect algorithm contracts and retain executable listing bytes. | Reconstruct invariant and trace from the text. |
| Is the figure meaningful in print? | Verify origin, axes or node labels, hashes and non-colour cues. | Inspect size, contrast, legend, page breaks and greyscale. |
| Are the evidence claims scoped? | Identify analytic, schematic, archival, and measured items. | Check applicability and source version rather than assign a readability score. |

[Proof records and source pin](v12-completion-overview.md#anchor-evidence-since-a6b91e26)
identify the mathematical facets above. At `626456e6f2127167b7db0e244ca22726bf40cd48`
the [independent editorial pilot](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/133#issuecomment-7479061304)
reported six rubric deltas and seven of ten selected example facets passing
(recheck SHA-256 `10dce05cfa9d061a490541c4eea45c291587f5f4016d1d682162f798d2449b2a`).
It did not rereview DAE, LBM or MPC. The later L5 reading established the presence
of the guide. The I.8 and Waermestab/FNO rows record Astra's subsequent source
readings. Full guide acceptance and review of the typeset pages remain NOT VERIFIED.
