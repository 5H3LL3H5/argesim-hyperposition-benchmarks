# v12 follow-up source, rights and figure register

The 169 physical addresses bind to four SHA-256-identified archival files in
the [source ledger](source-transfer.md) and [resolved matrix](source-transfer-matrix.csv).
The independent review verified the original bytes. Author checks used the CSV,
JSON and independent written report, plus the public sources below. Pilot
values are documentary summaries from the independent evidence. The checked
arithmetic concerns the transcribed aggregates and self-contained examples.

## New drawings

Each object is authored as standard TeX `picture` commands inside the cited
canonical chapter. Build inputs are the chapter and canonical preamble at the
integration revision. There is no separate generator, dataset, upstream image,
licensed clip art or extra asset to fetch. The labels resolve to individual
captions. Coordinates are schematic and dimensionless unless the caption gives
units. For an exact rendering use the existing book preamble and XeLaTeX with
the canonical fonts. Full-size and greyscale print acceptance remain open.

| Object and TeX label | Source and pedagogical content | Evidence and rights basis |
| --- | --- | --- |
| I.3 `fig:I_3_zwei_toene` | The chapter's two cosines at 50 and 200 Hz, sampled at 4000 Hz. The line closes at 40 ms. The 160-point DFT excludes that repeated endpoint. | Existing TeX drawing computed from the signal equation. No external waveform or image is embedded. |
| I.7 `fig:I_7_cn_steigungen` | ST68 and the author's linear test equation. Two endpoint slopes of magnitudes 1 and 0.6 over the 0.5 interval. | Author-drawn independent trapezoid. Slope values are analytic. |
| I.10 `fig:I_10_feldoperationen` | SB57 (group SB24). Gradient, divergence, curl and Laplacian with their roles and types. | Author-drawn analytic diagrams. They use no image from the original page. |
| III.5 `fig:III_5_dfg_sonden` | RP01, SB06, Z12 and public DFG 2D3 specification. Cylinder section, streamwise and transverse axes, front and rear pressure probes. | Author-drawn schematic, no numerical field or physical mesh. Geometry facts are attributed. |
| III.5 `fig:III_5_dfg_druckzellen` | ST67 and the cellwise pressure-space definition. Two traces can arise at an interior cell face. | Author-drawn conceptual cells. No published or pilot grid. |
| III.5 `fig:III_5_dfg_spiegel` | ST82-84. Wall midpoint and the original, centered and mirrored cylinder positions. Coordinates of centers in metres. | Author-drawn schematic. Geometry locations are factual summary data from the report. |

The [W05 registry](../figure_audit/figure_registry_v11.json) identifies each
of these six drawings by `source_kind: inline_tex`, its chapter path and its
TeX label in `book_location`. Each `source_sha256` covers the exact source
bytes from `\begin{figure}` through `\end{figure}`, including both delimiters
and excluding the following newline. These entries require no standalone PDF.
The CSV registries cover generated assets, including the atlas. W05 also
indexes inline TeX by source file and label. W09 uses the inline entries to
route chapter edits. The two replacement IDs below refer only to inline TeX.
The external generators and current artifact lists exclude both old IDs.

III.7 `fig:III_07` follows the same inline source-hash rule, but uses a TeX
table inside the figure. Its active ID is `fig_III_07_c18_memory_v12`.
The former `fig_III_07_sciml_c18_ident` plot remains retired. No digitized
measurements enter this example. Both states use the training series of
C18-SYNTHETIC-v1 (seed 173, 100 Hz, zero-based indices 1056 and 1234).
The input is identical in integer millionths; the outputs differ by 40092
millionths. Reproduce the values with `argesim_benchmarks/models/c18_synthetic.py`
and `recording(173)`. The generated CSV `argesim_benchmarks/data/c18_synthetic_traces.csv`
has SHA-256 `c6c65761b0261141d7dc439b14bd68df928229430b607c52dacc412494a65d17`.
These are not muscle measurements or validation results. The legacy A.6
and C.2 examples use a different series (validation seed 941). Print review
of the inline figure remains pending.

## Existing III.8 atlas

- **Source and scope.** The [intake](../figure_audit/atlas_v12_intake.json)
  records 20 schematic, author-drawn cards with 19 bibliography keys and
  one local-code source. All 20 cards have a source locator in the intake.
  TFNO, UNO, GINO, LocalNO and Modal use local methods. SFNO, LNO and
  WNO use pinned primary papers. The WNO locator supports learned mixing
  at the last decomposition level. Learned coupling between different
  decomposition levels remains unverified. FNOGNO binds the upstream and
  local forward paths, RNO binds the transformed branch of the Radon
  block, and FMNO binds the wavenumber-space transform and per-mode weights.
  `NO_TRANSFER` for SB22-31 and their ST aliases records that no archived
  artwork was inserted. The previous independent delta covered six cards
  on its own pin.
- **Rights.** The intake records original artwork and no third-party image
  or private source bytes in those cards. This is the author provenance
  statement, not an independent rights clearance. Permissions for any
  underlying archival or third-party object remain separate by object; the
  FeatFlow2 license below does not extend to those archives.
- **Embedding and print.** TeX references and registered IDs are source
  evidence. Actual PDF embedding, readability and greyscale remain NOT VERIFIED.

## III.12 decision map

The current [TeX map](../../../../book/canonical/band3/method_selection_map_v12.tex)
uses the two finite M4 runtime thresholds and the measured C13 actuator
limits. The W05 source locator is the inline figure with label
`fig:III_12`. Its active ID is `fig_III_12_decision_map_v12`.
Its source digest covers the figure delimiters in the included file.

For historical provenance only, the M6 record for the retired
`fig_III_12_method_selection_map` is in
`docs/quality/grand_revision/traceability/manifests/m6_fig_band23.json`
at `a2a5a656e80be78de3881602dacbb77b2146df5a`. It reports PDF SHA-256
`955af8d4e69bc3ecbb3f1001d833fefa5a28d475306fa5e6bc9c0ea8b7de8bcb`.
The SVG at that revision has SHA-256
`1cd211a38a96b2defc1d89398f8d51ba13201bf84bd4edd22c607450526dffc9`.
The old field tying this map to Abb. 17.2 is superseded. The
[migration matrix](../../grand_revision/migration_matrix.csv) assigns FIG-17.2
to measurement planning. These identifiers do not authorize reuse of
historical artwork.

## Quantitative and external objects

| Object | Case, output and provenance | Evidence boundary and rights |
| --- | --- | --- |
| III.5 2D3 probe and force formulas | RP01, Z12 and public DFG benchmark. SI pressure Pa and per-depth forces N/m. Synthetic circle pressures generated algebraically in the text. | Formula and independent worked example. Public facts used with attribution. |
| III.5 John table `tab:III_5_dfg_john_2d` | Z09, comparison of dimensionless 2D3 volume-functional peaks from John (2004). Last input pressure at 7.999375 s, separate extrapolation to 8 s. | Original arithmetic comparison of reported scalars. Exact solver configuration, peak times and raw curves could not be reconstructed. No source table or artwork copied. |
| III.5 diagnostic summaries | Z05 2D2 L2, dimensionless Strouhal, 14 cycles at about 25-30 s. Z08 2D3 preflight, 80 steps. Z10 force/pressure archive metadata. Z11 2D3 backend differences at 6400 steps. Z16 L1 Stitch, pressure and force summaries through 7.9996875 s. Z13/Z14 algebraic freeze at 8.005/6.005 s. | Summary statistics from the independent audit. Force coefficients are dimensionless and reported 2D3 pressures are in Pa. Raw fields, curves, matrices, complete restart inputs and original generator revisions are unavailable here. No reconstructed result curves or data redistribution. |
| III.5 3D source facts and Z05 cycle descriptions | SB13/36/55/56, ST75-77/80 and Z05, as transcribed into the independent source review. The book now distinguishes wall target lengths from measured mesh quantities, rounded force components from full series, and 14 sampled cycle records from continuous extrema. | Selected facts and a derived first-cycle hand calculation. Original fields, figures, full curves and archive scripts were not copied. The 12 row-specific rights statements are in the transfer matrix. |
| III.9 Lehrpuls | SB17 supplies split counts and the depth/filter comparison, SB18 supplies direct-vs-bilinear fine-grid cases. | Reported results in two separate passages. Original table, figures, films, test fields and models were not copied. No training or fine-grid results were reproduced. |
| III.5 G1/G4 diagnosis | Same-state 2D3-L1 force reevaluation over 12800 outputs. FeatFlow2 switches from one to four Gauss points per edge. The documented A/B comparison places the difference in the viscous wall-force contribution. | Source diff independently read. Run results attributed to #119. G1 is the archival regression, G4 the common force reference for that discrete setup. No archived field, result curve or upstream code copied. [FeatFlow2 commit](https://github.com/tudo-math-ls3/FeatFlow2/commit/3cbcc2e66296a4196e48ff4fb1c7164004ec5bd5) / [A/B evidence](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/119) |
| III.5 mirror endpoint and diagnostics | ST82-84, 3D original/mirrored/centered runs, 59 common outputs to 2.900 s. Dimensionless lift, reference difference and reflection tolerance. | Author's table of documented endpoint facts and independently checked arithmetic. The independent source report gives the run outcomes. No field archive, raw force curves or audited reproduction through 8 s. |
| CC2D L1 deck Z06 and metadata Z02 | The report identifies the deck, the two distinct boundary contracts and eight additional files required by the archived configuration. | The archive and its exact runtime have separate provenance. No deck or code copied. Source-specific redistribution requires exact file attribution and a rights basis. |
| FeatFlow2 identified upstream components | Independent review ties license evidence to upstream commit `91054e0be5a4699d0f695c0a154ab0b1b5bf761c`. | BSD 2-Clause applies to covered upstream files with the required notices. No license inference for the complete ZIP or private PDFs. [Pinned license](https://github.com/tudo-math-ls3/FeatFlow2/blob/91054e0be5a4699d0f695c0a154ab0b1b5bf761c/LICENSE) |
| `measure_run.py` Z15 and archived binaries | Review read the helper statically. Full historical command, manifest, execution logs and distributed-memory accounting are missing. | The book describes an independent instrumentation contract. The archived helper's redistribution rights and running results are NOT VERIFIED. |

## Public references and source versions

- FeatFlow's public 2D3 task supplies geometry, wall/inflow/outflow contracts, and the DFG coefficient definition. Snapshot SHA-256 `5275756482a88ffcd5867d48b59bce7a918d22f5b2ad6a1a69aadc525f531751`. [DFG 2D3 specification](https://wwwold.mathematik.tu-dortmund.de/~featflow/en/benchmarks/cfdbenchmarking/flow/dfg_benchmark3_re100.html)
- The 3D configuration describes the separate Re = 100 channel case. Snapshot SHA-256 `e7ad9e5b4716c3cac9f22bb2eda98442c9ed940c4a5f4c3d0f78f59089055fdb`. [DFG 3D configuration](https://wwwold.mathematik.tu-dortmund.de/~featflow/en/benchmarks/cfdbenchmarking/flow/dfg_flow3d/dfg_flow3d_configuration.html)
- Volker John (2006), *On the efficiency of linearization schemes and coupled multigrid methods in the simulation of a 3D flow around a cylinder*, Int. J. Numer. Meth. Fluids 50, 845-862. The book cites Fig. 2, p. 848 for the approximate signed 3D lift reading reported in ST80. The book uses a citation and the reported scalar. The earlier inspection recorded the author-copy SHA-256 `21b65b59672d0909b1a1e82111402c2fe205403d8346c397286e11fa74c48db7`. [DOI](https://doi.org/10.1002/fld.1080) / [Author copy](https://wias-berlin.de/people/john/ELECTRONIC_PAPERS/Joh06.IJNMF.pdf)
- Volker John (2004), *Reference values for drag and lift of a two-dimensional time-dependent flow around a cylinder*, 44, 777-788. Z09 reports the values used in the book's 2D3 table. [DOI](https://doi.org/10.1002/fld.679)
