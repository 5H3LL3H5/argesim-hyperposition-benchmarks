# v12 source transfer and editorial review

## Original source intake (#131)

The [owner's source list](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/123)
identifies four originals by SHA-256. The [historical transfer receipt](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/131#issuecomment-7474567767)
reports 69 indexed physical pages at `626456e`. Its per-page attachment was
unavailable in this workspace. The ranges below describe proposed teaching
transfer. For exact original pages and figure rights the candidate status is
NOT VERIFIED.

| Required original | Expected SHA-256 | Candidate placement and disposition |
| --- | --- | --- |
| Referenzprotokoll PDF, 4 pp. | `b5e4c6758513f1a091697fe01ab41f7430acaf2da4ea31ae1dd4532be627e811` | II.3 and III.6, separate timer scope, physical comparison and code checks. Historical page coverage only. |
| Dortmund Solverbausteine PDF, 65 pp. | `900ae420819615184c2b154a2e2bb347a33af45cda838762b4d14a1c79c45d9d` | I.3, II.3, III.7-III.9, compare held data, spatial modes and solver structure. Historical page coverage only. |
| Referenzprotokoll Quellen ZIP | `d5f109a30fb1e77163112a9bb304c3159df88265be538322bdf3095f91e3639c` | Missing. No source deck, measurement, or rights claim. |
| Dortmund Spiegeltest PDF, 84 pp. | `a5a9f9bd6cc66a72d8298183d1265641604caea9598c56e9139de60d45a8c2b7` | Missing. No substitution by the editorial sample or reuse of its images. |

The #133 editorial samples are separate editions. Both were opened and
text-inspected as private inputs during this integration.

| Editorial sample | SHA-256 | Pattern used |
| --- | --- | --- |
| Dortmund Referenzsolver | `e32a664b4af734a6dfcc56a2254dda06edcfa5b11dd0169b8463a9434d07fd6c` | In the frequency and operator sections, use a small control problem before transferring to a changed geometry. State the question answered by each metric. |
| Band III Waermestab Leseprobe FNO | `989c868f554e7b934a5d09fb333fb43221c998519e3c7bd25af047ea2093b7c7` | In the opening heat example distinguish analytic modal attenuation, model structure, soft residuals and solver correction. |

No sample content, sample artwork, or private Drive URL is included in this
checkout. All new atlas visuals are original schematic drawings from
`book/figures/band3/atlas/cards.csv`. The [atlas intake](../figure_audit/atlas_v12_intake.json)
records references, source embeddings, input hashes, and each drawing hash.
No third-party artwork is included in this atlas. Standalone PDF conversion,
visual proofing at publication size and grey-scale print review await #132.

## Editorial standard (#133)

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

| Example | Baseline anchor and issue | Editorial treatment and review status |
| --- | --- | --- |
| FFT and convolution | I.3 `alg:I_3_radix2_fft`, domain and normalization only implicit at several steps | Use the positive bins of the two-tone signal as control values. Show the wrapped index and retain the FFT/DFT distinction. Integrated. |
| DAE constraints | I.8, constraint and algebraic initialization | Start with the algebraic constraint, substitute consistent initial values, then differentiate. Check that differentiating alone permits a nonzero initial constraint. Application through I.8 remains OPEN. |
| QSS Taylor updates | II.7 `sec:II_7_hysterese`, scalar rate conflated with stiffness | Show the step ratio and reference error for a scalar rate change. Scope any scalar root restart to its assumptions. Integrated for F03. General coupled-calendar parity remains NOT VERIFIED. |
| LBM transport | II.11 `alg:II_11_d2q9_step`, C++ listing as algorithm | State old/new buffers, positive density, streaming and signed reflection before the preserved C++ listing. Integrated. |
| FNO and physics layer | III.8 `subsec:III_8_bildatlas`, sparse coverage of visual paths | Give each card its own diagram and a hand check or explicit control. Separate teaching use of a Dirichlet basis, stored complex weights and empirical results. Integrated. |
| MPC | III.11, controller optimization and cost | Predict the sign of a first unconstrained control move, then check saturation and the model's feasibility conditions separately. Full chapter application remains OPEN. |

| Review question | Source check | Independent review |
| --- | --- | --- |
| Can readers locate equations, definitions and figure targets? | Verify label paths, registries and references. | Read a complete worked example and recompute it. |
| Can the procedure fail or stop? | Inspect algorithm contracts and retain executable listing bytes. | Reconstruct invariant and trace from the text. |
| Is the figure meaningful in print? | Verify origin, axes or node labels, hashes and non-colour cues. | Inspect size, contrast, legend, page breaks and greyscale. |
| Are the evidence claims scoped? | Identify analytic, schematic, archival, and measured items. | Check applicability and source version rather than assign a readability score. |

The earlier [independent editorial pilot](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/133#issuecomment-7479061304)
belongs to its frozen bytes. Independent evaluation of the new source and
typeset pages is NOT VERIFIED.
