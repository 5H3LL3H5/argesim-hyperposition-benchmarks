# S7 reference: independent verification entry point

## What this branch publishes

This branch publishes the completed standalone S7 reference artifact for
review, following the user's request to make verification easier in GitHub.
It adds only `docs/studies/135-fv-lbm-contract/s7-reference/` to main at
`3acb09c443359eca911324abd061deac8ef59e04`. The mathematical specification
remains pinned to PR #147 merge
`d3f41d47feb2cb6cd0b1d53920234900520037eb`.

The original 37 artifact files are byte-identical to the delivered archive.
This guide is the only new publication-context file and is deliberately
outside the original `SHA256SUMS` manifest. The Git commit pins this guide.
Historical statements such as "no repository changes" and "created outside
a checkout" describe the original investigation. This subsequent branch
publication was requested separately; it does not revise that evidence.

## Review order

1. Read [the acceptance report](S7_ABNAHMEBERICHT.md), especially its scope,
   numerical tolerances, counterexamples and open coupled-system gates.
2. Read [the runtime](s7_reference.py): baseline rejection, joint nullspace
   projection, actual entropy budget, equilibrium policy, and final KKT check.
3. Check [the independent exact tests](audit/test_kin27_exact.py) before
   [the runtime tests](test_s7_reference.py). The exact suite does not import
   the runtime and gives separate mathematical oracles.
4. Check [the false-success rejection tests](audit/test_runtime_certificate_audit.py)
   and [the review findings and their resolution](audit/RUNTIME_REVIEW.md).
5. Inspect [the test receipt](results/test_results.json),
   [the comparison summary](results/baseline_summary.csv), and the complete
   per-case data in [the comparison JSON](results/baseline_comparison.json).

## Verify the archived bytes before running anything

From this directory, first run:

```bash
sha256sum -c SHA256SUMS
```

All 36 listed files must match. Together with `SHA256SUMS` they form the
original 37-file artifact. The archived runtime SHA256 is:

```text
90545ec3a381d3547765a39cd9a4533683000d61c613a223c195e9cf5bef8f15
```

The delivered ZIP SHA256 was:

```text
512bde3c9a880fec5684557fc501b6910b52e0ab40ce14d43395cf009f2c6c7f
```

The ZIP itself is not duplicated in this branch.

## Reproduce in a temporary copy

The scripts write result files. Preserve the committed historical evidence
by running them in a temporary copy, after the checksum check above:

```bash
s7_review_dir="$(mktemp -d)"
cp -a . "$s7_review_dir/"
cd "$s7_review_dir"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  python run_validation.py
```

Use the tested Python 3.12 environment, with NumPy 2.3.5 and SciPy 1.17.0.
The pins in `requirements.txt` require Python >=3.11; they are not a
Python 3.10 compatibility claim. Matplotlib 3.10.8 is needed only for plots.
If dependencies are missing, install them in a separate virtual environment
using `python -m pip install -r requirements.txt` before the offline run.

Expected test count:

| Suite | Tests |
|---|---:|
| Unchanged archived contract | 20 |
| Independent rational audit | 13 |
| Runtime KIN-27 / OPT tests | 53 |
| Independent certificate rejection | 2 |
| Total | 88 |

The local synthetic comparison is a separate, optional run in that copy:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  python compare_baselines.py
```

It contains 16 manufactured states and 160 method/constraint combinations.
The archived run had 32 baseline controls, 128 certified local optima, and
zero fallbacks. Exact timings are host-specific and are not an acceptance
criterion. Keep positivity-only and entropy-budget groups separate.
The optional `plot_results.py` reads these results. Do not run
`package_artifact.py` as part of ordinary verification: it regenerates the
artifact manifest and writes a ZIP in the parent directory.

## What the evidence does not establish

- The 88 local tests are not repository-wide CI acceptance. The repository's
  `unittest discover -s tests` does not automatically collect this archive.
- The original source style is preserved. Repository Ruff integration has
  not been performed; semicolon/one-line statements and lambda assignment
  are known integration concerns under the repository's rules.
- The original German evidence includes UTF-8 text. Evaluate it against the
  repository's strict ASCII policy before proposing an integrated merge.
  This branch does not alter allowlists, lint configuration, or workflows.
- A `[skip ci]` publication commit avoids requesting CI through this archive
  publication. Local PASS must not be presented as a green CI result.
- This is a review artifact, not a merge approval or a production solver
  integration. Coupled stability, physical flow accuracy, and runtime
  benefits over Neural Operators remain unverified.
- #119 remains the classical 2D acceptance dependency. #120 remains the
  genuine 3D/film gate. No CFD, training, workflow dispatch, board message,
  claim change, or gate change is part of this publication.

## Prepared review-PR summary

Suggested title: `study(135): isolated S7 reference and verification evidence`

PR #147 specified KIN-27 and OPT checks without executing a new S7 suite.
This branch archives the implemented standalone reference, independent
oracles, negative tests, and measured classical baselines so reviewers can
inspect a stable diff and reproduce the local evidence. It preserves the
original artifact bytes and adds this verification guide. The local scope
passed 88 tests; the synthetic comparison contains 160 combinations.
Repository-wide integration gates and #119/#120 remain separate.

The branch publication does not send an AGY/board announcement. Publishing
a PR discussion is a separate action from this prepared review text.
