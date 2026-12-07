# Source validation of the NO textbook introduction

Date: 2026-12-07. Scope: the proposed introduction and its integration patch.
This receipt is not a book-build, numerical-model or release acceptance.

## Exact inputs

| Item | Pin |
|---|---|
| Main source commit | 8957cd9029ee66ba9d1eb9c313633b455290eff0 |
| Main chapter Git blob | 1448e6be6dd5e5d382bc5accfb4f39e90eb0f67e |
| Public v12 source commit | 626456e6f2127167b7db0e244ca22726bf40cd48 |
| Public v12 chapter Git blob | 08bbf98394e75fe54b00aba702e1b76da8b20b3b |
| introduction.tex SHA-256 | 2d4c8a42daca58b022aaac31c2104bd17240c2dc1bdd162641b075efe176c3eb |
| integration.patch SHA-256 | effb58a3fce88295e7fa233b3be50f4ea0ed9770d7306c0537842479c77796c2 |

Both chapter copies were checked against their Git blob hashes before use.

## Checks performed

| Check | Result and scope |
|---|---|
| Patch forward check and application | PASS on both pinned chapter copies, with whitespace errors treated as errors |
| Scope of replacement | PASS: bytes before the replaced opening and from "Formal approximiert ..." onward remain identical |
| Patch reverse check and application | PASS on both copies; restored files are byte-identical to their inputs |
| Text encoding | PASS: introduction, patch and README are pure 7-bit ASCII |
| Static LaTeX structure | PASS: balanced environments, braces and math delimiters in the introduction |
| Labels | PASS: no duplicate labels within the introduction or collisions with the retained chapter text; existing theory and FNO anchors retained |
| References | PASS: internal equation references resolve and both citation keys exist in the pinned bibliography |
| Heat example | PASS: analytic mode factors, rounded amplitudes, mean preservation and ratio of decay rates checked |

The static checks are lightweight source checks, not a TeX compilation.
The existing cross-reference to Chapter III.9 is retained by name; global
cross-reference resolution is part of the future book build.

The heat numbers, evaluated directly from the stated formula, are:

    exp(-0.1)       = 0.9048374180359595
    0.5*exp(-0.9)   = 0.20328482987029955
    exp(0)         = 1
    3**2 / 1**2    = 9

These are analytic teaching values, not a PDE simulation or training run.

## Independent text review

Two separate assistant reviewers read the draft, one for mathematics and
one for didactic clarity. They identified two local issues in the solver
paragraph:

1. An undefined input symbol and an equality between a function-valued
   prediction and a discrete vector.
2. The need to distinguish error relative to the discrete solution from
   discretization error relative to the continuous PDE.

Both were corrected. Both reviewers re-read the changed paragraph and
confirmed the corrections against the introduction hash above. No findings
from those reviews remain open. This is a source review by assistants,
not independent human, numerical or publication acceptance.

## Remaining integration checks

- The #127 author must review and compose this patch with the actual
  uncommitted atlas and algorithm candidate. That candidate was not read.
- Full XeLaTeX compilation, bibliography resolution, page layout and visual
  review have not been performed.
- No benchmark, CFD run, neural training, performance comparison or
  scientific novelty claim is part of this change.
- No canonical chapter, shared bibliography, figure registry, master,
  acceptance state or release file is modified by this proposal.

Board #114, the #127 chapter ownership and the #119/#120 acceptance
dependencies remain in effect. The committed files provide an integration
proposal; they do not themselves install the introduction in the book.
