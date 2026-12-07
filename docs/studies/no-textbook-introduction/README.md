# Textbook introduction: what a neural operator learns

Date: 2026-12-07. Target: Band III, Chapter III.8, Neural Operators.

This is the German textbook rewrite requested by the owner after the
discussion of FNOs and general PDE solving strategies. It explains the
physical solution map, field representations and learned processing before
introducing the formal architecture. It makes no new-method or performance
claim.

## Files and integration status

- [introduction.tex](introduction.tex): complete replacement for the opening
  prose after the chapter's guiding question and the old five-step bridge.
- [integration.patch](integration.patch): ready-to-review, inline patch for
  book/canonical/band3/ch30_neural_operators.tex. It does not introduce
  an input-file dependency in the book.
- [VALIDATION.md](VALIDATION.md): exact scope and results of source checks.

**Committed proposal, not installed in the canonical chapter.** Board
[#114](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/114)
and the active
[#127 write fence](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/127)
reserve that chapter and the atlas subtree for their existing author.
Only this new study directory is written. The chapter author can apply the
proposal while composing the pending atlas and algorithm changes.

The proposal preserves the chapter heading, guiding question and all
content from "Formal approximiert ..." onward. In the v12 source, the
preceding "Erst verstehen" paragraph is also preserved. Existing anchors
sec:III_8_theorie and subsec:III_8_fno retain their conceptual roles.
New anchors use III_8_intro_; existing formal equations, architecture
cards, algorithms, numerical results, laboratories and exercises are
outside the replacement.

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

The periodic constant-coefficient heat example is an analytic teaching
example. It does not require training and is not an ARGESIM/CFD result.
In particular, it does not supply evidence for acceptance dependencies
[#119](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/119)
or [#120](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/120).

## Source pins and use

The commit parent is main at
8957cd9029ee66ba9d1eb9c313633b455290eff0.
The patch is prepared against that source and checked against the public
v12 branch at 626456e6f2127167b7db0e244ca22726bf40cd48.
The uncommitted #127 atlas candidate is not accessible here and is not
claimed as verified.

After review by the existing chapter author, check the patch against the
actual integration checkout:

    git apply --check docs/studies/no-textbook-introduction/integration.patch

Only if that check and the content review succeed, the integration owner
can apply the same patch without the check-only option. Source validation
is separate from the later book-level build and visual review.

## Primary sources

The LaTeX reuses existing entries in book/canonical/bib_core.bib;
no shared bibliography edit is needed.

- li2021fno: Li et al., *Fourier Neural Operator for Parametric Partial
  Differential Equations*, ICLR 2021.
  <https://arxiv.org/abs/2010.08895v3>
- kovachki2023neuralop: Kovachki et al., *Neural Operator: Learning Maps
  Between Function Spaces With Applications to PDEs*, JMLR 24(89), 2023.
  <https://www.jmlr.org/papers/v24/21-1524.html>

The heat derivation and numbers follow directly from the stated equation
and data. They are not measurements or claims of a new result.
