# Textbook introductions: neural operators and their underlying ideas

Date: 2026-12-07. Target: Band III, Chapter III.8, Neural Operators.

This is the German textbook rewrite requested by the owner after the
discussion of FNOs and general PDE solving strategies. It explains the
physical solution map, field representations and learned processing before
introducing the formal architecture. The follow-up adds the principles
behind all twenty approaches listed in the active atlas task. Each
explanation starts with its purpose, develops the mechanism, gives a small
teaching calculation and states the limits. It makes no new-method or
performance claim.

## Files and integration status

- [introduction.tex](introduction.tex): complete replacement for the opening
  prose after the chapter's guiding question and the old five-step bridge.
- [integration.patch](integration.patch): ready-to-review, inline patch for
  book/canonical/band3/ch30_neural_operators.tex. It does not introduce
  an input-file dependency in the book.
- [operator_principles.tex](operator_principles.tex): twenty introductions,
  including a short FNO recap and nineteen complementary approaches.
- [principles-integration.patch](principles-integration.patch): insertion
  before the existing atlas on the pinned v12 source.
- [principles-main.patch](principles-main.patch): alternative insertion
  before the older taxonomy on pinned main. Choose one principles patch.
- [additional_references.bib](additional_references.bib) and
  [bibliography.patch](bibliography.patch): two new references and the
  updated FMNO journal entry, supplied as a separate integration proposal.
- [PRINCIPLE_SOURCES.md](PRINCIPLE_SOURCES.md): complete coverage, primary
  sources, publication/prototype distinctions and source limitations.
- [VALIDATION.md](VALIDATION.md) records the opening-text checks;
  [PRINCIPLES_VALIDATION.md](PRINCIPLES_VALIDATION.md) records the extension
  and combined-patch checks.

**Committed proposal, not installed in the canonical chapter.** Board
[#114](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/114)
and the active
[#127 write fence](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/127)
reserve that chapter and the atlas subtree for their existing author.
Only this new study directory is written. The chapter author can apply the
proposal while composing the pending atlas and algorithm changes.

The opening patch preserves the chapter heading, guiding question and all
content from "Formal approximiert ..." onward. In the v12 source, the
preceding "Erst verstehen" paragraph is also preserved. Existing anchors
sec:III_8_theorie and subsec:III_8_fno retain their conceptual roles.
New anchors use III_8_intro_; existing formal equations, architecture
cards, algorithms, numerical results, laboratories and exercises are
outside the replacement.

The principles supplement is additive. On v12 it precedes the existing
atlas, so the concepts can be read before the cards and implementation
details. The exact uncommitted #127 candidate still requires composition
by its existing author.

## Reading sequence

1. A vector-valued neural network and a function-space operator.
2. Which coefficients, sources, boundary data, geometry and dynamic state
   define a solution map.
3. Fixed spatial Fourier transforms and learned mode/channel processing.
4. An exact periodic heat-equation calculation, including two numerical
   mode amplitudes and preservation of the mean.
5. Use as a direct approximation or a numerical starting value; limits of
   mesh transfer, residuals, repeated time steps and memory.
6. Transition to the existing integral-operator and FNO architecture.

The supplement covers FNO, TFNO, SFNO, U-NO, LocalNO, DeepONet, FNOGNO,
GINO, CoDA-NO, LNO, WNO, HNO/boundary correction, RNO, WLNO, FMNO,
physics-structured modal models, PINN, PINO, UQNO and hybrid methods.
These are explained as complementary design ideas, not twenty
interchangeable complete PDE solvers.

The periodic constant-coefficient heat example is an analytic teaching
example. It does not require training and is not an ARGESIM/CFD result.
In particular, it does not supply evidence for acceptance dependencies
[#119](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/119)
or [#120](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/120).

## Source pins and use

The first proposal commit
13f2aa59e00cc6432df1db2136d0081287e37a43 is based on main at
8957cd9029ee66ba9d1eb9c313633b455290eff0. This extension continues that
proposal branch. The public v12 source is
626456e6f2127167b7db0e244ca22726bf40cd48.
The uncommitted #127 atlas candidate is not accessible here and is not
claimed as verified.

After review by the existing chapter author, check the patch against the
actual integration checkout:

    git apply --check \
      docs/studies/no-textbook-introduction/integration.patch \
      docs/studies/no-textbook-introduction/principles-integration.patch \
      docs/studies/no-textbook-introduction/bibliography.patch

Only if that check and the content review succeed, the integration owner
can apply the same patch without the check-only option. Source validation
is separate from the later book-level build and visual review.

The command above targets v12. For the pinned older main source, replace
principles-integration.patch with principles-main.patch. Do not apply both.
If the opening introduction was already installed, omit integration.patch.
The bibliography proposal also requires the coordinated integration owner
because it targets a shared file.

## Primary sources

The original opening reuses existing entries in book/canonical/bib_core.bib.
The supplement reuses the established keys and supplies its two missing
entries separately.

- li2021fno: Li et al., *Fourier Neural Operator for Parametric Partial
  Differential Equations*, ICLR 2021.
  <https://arxiv.org/abs/2010.08895v3>
- kovachki2023neuralop: Kovachki et al., *Neural Operator: Learning Maps
  Between Function Spaces With Applications to PDEs*, JMLR 24(89), 2023.
  <https://www.jmlr.org/papers/v24/21-1524.html>

The heat derivation and numbers follow directly from the stated equation
and data. They are not measurements or claims of a new result.
The complete source map for the other mechanisms is in
[PRINCIPLE_SOURCES.md](PRINCIPLE_SOURCES.md).
