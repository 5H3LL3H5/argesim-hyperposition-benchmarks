# Sources and teaching scope for the twenty principles

Checked on 2026-12-07. The new text explains mechanisms, not a ranking of
twenty interchangeable solvers. A transform, a weight factorization, an
architecture, a training objective, uncertainty calibration and solver
coupling can be combined in one design.

The small calculations are original teaching derivations. They are not
reproduced experiment results. Statements about local implementations
refer to the pinned chapter description; this task did not independently
execute or audit the solver code.

## Coverage and primary sources

| Principle | Main teaching question | Primary source and scope |
|---|---|---|
| FNO | How can global convolution be evaluated in Fourier coordinates? | [Li et al., ICLR 2021](https://arxiv.org/abs/2010.08895v3); fixed transforms, learned spectral channel maps |
| TFNO | How can repeated patterns in weights share storage? | [Kossaifi et al., MG-TFNO](https://arxiv.org/html/2310.00120v1), sections 3.5-3.6; existing TMLR 2024 bibliography entry |
| SFNO | Which spectral basis respects spherical geometry? | [Bonev et al., ICML 2023](https://proceedings.mlr.press/v202/bonev23a.html); spherical harmonics and qualified equivariance |
| U-NO | How can coarse structure and fine detail be processed together? | [Rahman et al., U-NO](https://arxiv.org/html/2204.11127v3), section 3; TMLR 2023 |
| LocalNO | What does a local operation mean as the grid changes? | [Liu-Schiaffini et al., ICML 2024](https://proceedings.mlr.press/v235/liu-schiaffini24a.html), [full text](https://arxiv.org/html/2402.16845v2), sections 3.2-3.5 |
| DeepONet | How can an input profile and a query location be handled separately? | [Original preprint](https://arxiv.org/html/1910.03193v3), section 2.1; [journal publication](https://doi.org/10.1038/s42256-021-00302-5), 2021 |
| FNOGNO | How can regular-grid features be decoded at arbitrary points? | [Official model documentation](https://neuraloperator.github.io/dev/modules/generated/neuralop.models.FNOGNO.html); [GNO foundation](https://arxiv.org/abs/2003.03485); software composition, not a separately verified paper titled FNOGNO |
| GINO | How can body geometry enter a field prediction? | [Li et al., GINO](https://arxiv.org/html/2309.00583v1), figure 1 and section 3.2; NeurIPS 2023 |
| CoDA-NO | How can complete field functions exchange information? | [Rahman et al., final preprint](https://arxiv.org/html/2403.12553v3), section 3, equations 4-6; NeurIPS 2024 |
| LNO | How can poles and residues represent transient response? | [Cao et al., NMI 2024](https://doi.org/10.1038/s42256-024-00844-4), [preprint](https://arxiv.org/abs/2303.10528v2) |
| WNO | How can local detail be represented at different scales? | [Tripura and Chakraborty, CMAME 2023](https://doi.org/10.1016/j.cma.2022.115783), [preprint](https://arxiv.org/abs/2205.02191v1) |
| HNO / boundary correction | How can translation-invariant interior response and boundary influence be separated? | [Barman and Ray, 2026 preprint](https://arxiv.org/abs/2611.13989); official indexed abstract only; see limitation below |
| RNO | What does a field look like through directional line integrals? | [Lu et al., NeurIPS 2025](https://proceedings.nips.cc/paper_files/paper/2025/hash/e66233a208ef32f56df6312263239fa0-Abstract-Conference.html) |
| WLNO | How can a pole-residue path and a Haar-detail path be combined? | [Abid et al., 2026 preprint](https://arxiv.org/html/2605.24658v1), sections 3.3-3.5, equations 9-13 |
| FMNO | How does logarithmic frequency radius represent changes of scale? | [Alvez et al., PRE 114, 025301 (2026)](https://journals.aps.org/pre/abstract/10.1103/n1nt-spjp), [full preprint v3](https://arxiv.org/html/2601.14810v3), section III.4 |
| Physics-structured modal model | Which dynamics can be fixed analytically, leaving only unknown parameters to learn? | Own heat-equation derivation; the specific two-field, three-parameter prototype is described in the [pinned chapter](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch30_neural_operators.tex) |
| PINN | How can a candidate solution be checked against its differential equation during optimization? | [Raissi et al., author presentation](https://maziarraissi.github.io/PINNs/); existing JCP 2019 bibliography entry |
| PINO | How can equation residuals supervise a family of predicted solutions? | [Li et al., accepted journal paper](https://authors.library.caltech.edu/records/06m4r-8jf10); ACM/IMS Journal of Data Science 2024 |
| UQNO | How can a residual operator and calibration describe uncertainty? | [Original preprint](https://arxiv.org/html/2402.01960v2), sections 2.2-3.3; [TMLR publication](https://openreview.net/forum?id=cGpegxy12T); [official API](https://neuraloperator.github.io/stable/modules/generated/neuralop.models.UQNO.html) |
| Hybrid numerical method | How can a learned proposal be used within a numerical iteration? | [Zhang et al., HINTS](https://arxiv.org/abs/2208.13273v2), [NMI 2024](https://doi.org/10.1038/s42256-024-00910-x); SPD energy example is separate classical algebra |

## Attribution and interpretation decisions

1. **FNOGNO:** The official documented direction is regular input grid to
   arbitrary query points. The existing locally named encoder-FNO-decoder
   prototype is distinguished explicitly. The added software citation
   records an access date; it is not a claim of a separate FNOGNO paper.
2. **CoDA-NO:** The final source uses function-valued tokens and
   function-space inner products. Pointwise attention in the local
   prototype is a different construction. The new text does not claim
   that the local coupled-diffusion example is copied from that paper.
3. **UQNO:** The TMLR version has four authors, including David Pitt; the
   older freely readable preprint has three. The method is a
   residual/quantile operator plus functional calibration, not defined by
   the local Gaussian-likelihood two-head implementation.
4. **LocalNO:** The basic differential construction uses zero-mean kernel
   weights with first-derivative scaling. A second derivative needs its
   own moment conditions and scaling. The unscaled local 3x3 prototype
   does not establish a property of the published construction.
5. **HNO:** The official arXiv search index verifies authors, title and
   the Toeplitz plus finite-rank Hankel-type idea. Direct primary full-text
   retrieval failed. No full theorem, implementation or performance
   verification is claimed. The half-line Green-function calculation is
   independently derived; the paper's general theorem is not reproduced.
   The existing bibliography subject category was not verified here.
6. **WLNO:** The cited preprint has one Haar level and additive gated
   fusion. This is not a general claim about arbitrary Laplace-wavelet
   combinations or a convex mixture of physical solutions.
7. **FMNO:** The checked construction is the paper's linear Fourier-Mellin
   kernel. Spatial Fourier transformation precedes the logarithmic polar
   coordinate map. Spatial scaling also changes Fourier amplitude and
   frequency arguments. The paper concerns scale-free processes; the text
   does not elevate its example to a general nonlinear PDE solver.
8. **Physics and guarantees:** A basis, loss penalty, uncertainty band or
   learned correction has a different role. Hard boundary satisfaction,
   probabilistic coverage, energy monotonicity and small test error are
   not interchangeable claims.

## Bibliography proposal

The separate bibliography.patch:

- adds the official FNOGNO documentation entry and the HINTS paper;
- updates the existing FMNO entry to its published PRE version and
  correct arXiv subject category, preserving its citation key.

Existing citation keys are reused for the other families. No shared
bibliography is modified by this commit.

## Composition with the active atlas

The proposal adds the conceptual explanations before the atlas on v12;
the alternative main patch inserts them before the older taxonomy.
It does not replace the independently
reviewed but uncommitted #127 atlas candidate or its figures. The chapter
author must reconcile the old prototype wording with that candidate so
that old FNOGNO, CoDA-NO, UQNO, SFNO and LocalNO statements do not contradict
the new principles. The new text makes the relevant distinctions explicit;
this is not a claim that every older chapter statement has been corrected.
