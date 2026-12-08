# S7 maintained reconstruction and verification

The 38 files in `s7-reference/` remain frozen at publication commit
967949493afdb50722e34c21f2a6f5cac62e25c4. Their inventory and SHA256 hashes are
checked by `scripts/validate_s7.py`. Exact historical source paths alone are
exempted from Ruff; nine historical UTF-8 files are explicitly ASCII-allowlisted.
These exceptions do not cover the maintained implementation or future files.

The maintained implementation is
`argesim_benchmarks/experiments/s7_reference.py`. It preserves the original API
and all numerical acceptance thresholds. It is an isolated experiment, not a
production CFD solver or an accepted coupled-system method.

## Observed failure and recovery

On Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 with OpenBLAS 0.3.30
(NumPy ILP64, SciPy LP64), the historical suite passed 87 of 88 tests.
D3Q27-03 exited SLSQP with status 8 before polishing; D3Q27-07 failed final
entropy verification and had scaled stationarity about 1.9e-7. The historical
comparison returned 126 optima, 32 controls and two fallbacks.

Candidate generation and certification are separate. A failed optimizer's
finite candidate can be polished but cannot bypass the final verifier. Each
candidate is checked in emitted FP64 populations, not just optimizer coordinates.
The recovery sequence is bounded to three optimizer calls:

1. Original unscaled SLSQP from zero correction.
2. SLSQP with positive objective scaling by the maximum of one and the initial
   gradient infinity norm. A verified feasible convex retreat initializes it.
3. Analytic-gradient/Hessian trust-constr, followed by the same polish/verifier.

Each call is limited by `maxiter` (400 by default). Feasible initialization uses
at most 64 common halvings, otherwise returns to the known feasible baseline.
No random starts, componentwise clipping, tolerance changes or solver-success
acceptance are used. Constraint scaling is deliberately unchanged: existing
mass normalization already defines the constraint units; original-unit entropy
and delivered-state certification remain authoritative. Coordinate transforms
and additional solver dependencies were not introduced.

A small inward feasibility adjustment alone did not repair D3Q27-07: its KKT
certificate still failed. The scaled retry instead produces a candidate accepted
by the original verifier. Trust-constr is a bounded last candidate generator,
not an independent correctness oracle. Failed certification returns the baseline.
The original exact rational oracles and false-certificate tests remain separate.

## Reproduction

Use Python 3.11-3.13, NumPy 2.3.5 and SciPy 1.17.0. Threadpoolctl 3.6.0 records
loaded BLAS libraries. Ruff 0.15.21 matches repository CI. Set BLAS/OpenMP threads
to one and use an output directory outside the checkout:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  python scripts/validate_s7.py --output /tmp/s7-current-receipts
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  python -m unittest tests.test_s7_recovery -v
```

The runner replays all 88 unchanged original tests against the maintained module
in a temporary copy, then runs all 160 combinations with deterministic repeats.
`--historical` selects the archived runtime to reproduce historical failures;
its nonzero exit is evidence, not a reason to edit the archive.

Receipts include HEAD, dirty status, runtime source SHA256, environment, BLAS
configuration, test logs, comparison rows and recovery attempts for both cases.
The dedicated S7 workflow checks Python 3.11, 3.12 and 3.13 and uploads receipts
bound to the actual PR head SHA. Local evidence is not hosted-CI acceptance.
Independent AGY review is coordinated in #151 under Board #114. No merge,
#119/#120 acceptance, physical-flow accuracy or speed claim follows from this work.

## Integrated publication packaging

The owner selected integration into the published runtime package. Therefore
S7 remains included in `canonical_source_files()` and the existing publication
integrity checks remain unchanged. The normal `--package-only` pipeline rebuilt
the distribution from source commit
`be968181d6249a8d3467e11e4cd40b863c3c87da`, without typesetting changes.

The Bachelor archive now has 1,400 entries, including the byte-identical
maintained S7 runtime; its CRC and Git-source binding passed. The manifest keeps
the current edition v11.1 and records the updated source and output hashes.
The three individual volume PDFs and operator archive are unchanged. The
repackaged Gesamtausgabe passed text, TOC and 72-dpi pixel equality against its
previous version on all 623 pages. All four PDF verification checks and the
previously failing publication/source consistency regression passed locally.
S7 remains optional Python >=3.11 numerical functionality with the dependencies
specified above; inclusion is not scientific acceptance of coupled CFD.

## Independent-review follow-up

A candidate whose emitted-state certificate raises (for example a movable zero
population in the exact entropy gradient) is now recorded as REJECTED and the
bounded recovery continues. A deliberately injected boundary candidate followed
by a real solver is covered by regression; three boundary candidates still yield
the unchanged baseline with FALLBACK. No certification condition is bypassed.
`work_units` now sums optimizer iterations over all attempted solves, including
rejected attempts and exhausted recovery. It does not count polishing function
evaluations; individual optimizer iterations remain in the attempt records.
