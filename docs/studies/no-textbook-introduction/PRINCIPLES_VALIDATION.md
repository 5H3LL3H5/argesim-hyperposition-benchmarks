# Validation of the twenty principle introductions

Date: 2026-12-07. Extension of proposal commit
13f2aa59e00cc6432df1db2136d0081287e37a43.

This receipt covers the new explanatory source and its proposed
integration. It is not a book-build, model, benchmark or release verdict.

## Exact source and patch bindings

| File | SHA-256 |
|---|---|
| operator_principles.tex | b2f313ec38f65b2d6f53774236c7b7610027948294f350a2d1eb854f371d8e15 |
| principles-integration.patch (v12) | 2d2b14ba90c875d5cf158416567ac979cff051d4002e67da7d72f3c2c6590723 |
| principles-main.patch (alternative) | 6882f1803aa62745d3b231b69c9f4255ee36be388ab0bf09bd2a3500fc616df6 |
| additional_references.bib | 7fb15024b0869e0527c52ada3318692af99e0562d35624bda1f4d654fd99a516 |
| bibliography.patch | 39207e987584f552221ead2be6d015f6a62cace28a998be75fa190939bacd28e |

The original introduction.tex and integration.patch are unchanged from
the first proposal. Their hashes remain recorded in VALIDATION.md.

## Integration checks

The following checks passed in separate temporary directories:

1. Main source 8957cd9029ee66ba9d1eb9c313633b455290eff0:
   opening patch + principles-main.patch + bibliography.patch.
2. Public v12 source 626456e6f2127167b7db0e244ca22726bf40cd48:
   opening patch + principles-integration.patch + bibliography.patch.

For both sets, the combined git-apply check and application succeeded
with whitespace errors treated as errors. Resulting chapter bytes matched
the intended opening replacement and one additive principles insertion.
The existing atlas on v12 and all other chapter text were retained.
The bibliography changed only by the FMNO entry replacement and two
appended entries. Reverse checks and applications restored both input
files byte-for-byte.

The two principle patches are alternatives. Main and v12 have different
insertion contexts because the public v12 chapter already contains an
atlas. The uncommitted #127 candidate was not read or tested.

## Static source checks

- PASS: exactly twenty distinct principle subsections.
- PASS: ASCII encoding, balanced environments, braces and math delimiters
  in the introductory source.
- PASS: no duplicate chapter labels after either proposed integration.
- PASS: internal explanatory references resolve against the opening and
  supplement together.
- PASS: all twenty-one citation keys used by the opening and supplement
  exist after the proposed bibliography integration; no duplicate keys.

These are static checks, not a TeX compilation. Page layout, complete
book references and bibliography rendering remain unverified.

## Teaching calculations

The following calculations were checked arithmetically and/or
algebraically. They evaluate the stated small formulas, not trained models.

| Principle | Checked teaching result |
|---|---|
| FNO | Heat amplitudes exp(-0.1) = 0.9048374180 and 0.5 exp(-0.9) = 0.2032848299 |
| TFNO | Dense real 8^4 tensor: 4096 numbers; rank-two Tucker count: 80 |
| SFNO | Degree-one spherical mode has eigenvalue -2 and factor exp(-0.2) |
| U-NO | Both (1,3) and (2,2) average to 2; retaining detail (-1,1) distinguishes them |
| LocalNO | Centered difference of x^2 is exactly 2x; unscaled version is 2xh |
| DeepONet | (2,-1) dot (1,0.5) = 1.5 |
| FNOGNO | Scalar teaching weights 1/4 and 3/4 give 3.5 from 2 and 4 |
| GINO | Unit-circle signed distances at radii 0.9 and 1.1 are -0.1 and 0.1 |
| CoDA-NO | Equal attention weights mix scalar latent values 2 and 4 to 3 |
| LNO | (1-exp(-2t))/2 has zero initial value and satisfies u'+2u=1 |
| WNO | Haar coefficients of (1,3): 2 sqrt(2), -sqrt(2); removing detail yields (2,2) |
| HNO | Stated Green function vanishes at x=0, has derivative jump -1 and a separated rank-one boundary term |
| RNO | Stated 2x2 field has row sums (1,1), column sums (2,0); quarter-turn swaps roles up to ordering |
| WLNO | Additive gated value 2 + 0.2 times 0.5 = 2.1 |
| FMNO | Doubling positive frequency radius shifts its logarithm by log(2); spatial Fourier scaling includes its dimension-dependent amplitude |
| Modal model | d = log(2)/pi^2 produces amplitude 1/2 after one time unit |
| PINN | Residual 2A-1 vanishes at A=1/2 |
| PINO | Residual 2b(q)-q vanishes for b(q)=q/2 |
| UQNO | Center 2, scale 0.1 and calibrated factor 1.5 give [1.85,2.15] |
| Hybrid | Stated SPD example gives alpha=1, energy change -1/2 and residual (0,1); an orthogonal direction gives alpha=0 |

The direct arithmetic checks were run locally using the standard Python
library and exact rational arithmetic where appropriate. Structural
identities and interpretation were also checked by the text reviewers.
No numerical PDE time integration or neural training was performed.

## Review and corrections

Three assistant reviewers cross-read sections outside their drafting
assignments for mathematical accuracy, teaching clarity and source scope.
Their review led to these explicit corrections:

- energy nonincrease versus strict decrease in the hybrid example;
- frequency radius versus spatial dilation in FMNO;
- a circle centered at the origin in the GINO example;
- the coefficient-count statement limited to the illustrated Haar
  transform;
- unknown-parameter estimation instead of a blanket learning-cost claim
  for the modal model.

The final corrected passages were rechecked against the source hash
above. No findings from that targeted recheck remain open. This is
assistant source review, not independent human or experimental acceptance.

## Remaining scope

Integration into the active atlas and the shared bibliography still
belongs to their coordinated owners under #114/#127. The source ledger
records the HNO abstract-only verification and the distinction between
published architectures and local prototypes. This work does not change
the #119/#120 acceptance dependencies or establish new CFD, training,
stability, accuracy or performance evidence.
