# Benchmark & Verification Methodology

## Evidence Gates

| Catalog level | Evidence required |
|---|---|
| `cataloged` | Official identity, active revision, and model family. |
| `specified` | Definition, parameters, event rules, inputs, tasks, and required outputs. |
| `implemented` | Executable paths and tests for the required task types. |
| `validated` | A named observable agrees with an independent analytical, numerical, or published reference under a declared criterion. |
| `benchmark-ready` | Validated results plus workload parity, recorded environment, warm-up, repeated measurements, and retained raw results for a comparable experiment. |

The [coverage tables](ARGESIM_COVERAGE.md) are generated from the catalog and
task registry. C18 illustrates the difference between an executable algorithm
and a reproducible official workload: its identification methods run on
supplied or digitized Figures 1 and 2 data, while the original 100 Hz recordings remain
unavailable ([C18 provenance](docs/C18_FIGURE_RECONSTRUCTION.md)).

## Six Automated Quality Gates

The Grand Revision engineering harness (`scripts/run_quality_gates.py`) organizes
verification into six deterministic gates with explicit exit codes (`0` = PASS,
`1` = FAIL, `2` = ENV_BLOCKER, `3` = SKIPPED_EXTENDED for Gate 6 only):

1. **Gate 1 (`fast`)**: `compileall`, `ruff check --no-fix .`, strict 7-bit ASCII
   enforcement (`scripts/check_ascii.py`), `scripts/merge_revision_state.py --check`,
   `scripts/build_studienbuch.py --check`, core unit tests, and smoke benchmark suite.
2. **Gate 2 (`numerical`)**: analytical ODE/PDE convergence orders, Method of
   Manufactured Solutions (MMS), DAE/Hamiltonian invariants, differential testing
   against SciPy (`DOP853`, `Radau`), root-bracketing / `EventBracket` / Zeno edge
   cases, and C++20 kernel parity (`argesim_benchmarks/kernels/build_kernels.py --test`).
   IDAS-dependent checks use the optional runtime; `--strict-idas` makes its
   absence blocking.
3. **Gate 3 (`laboratory`)**: verification of all ~251 MB split field archives in
   `Feldpakete.json` via `labs/_shared/field_loader.py --verify`, 11-part contract
   audit and execution (`evaluate.py` + `SHA256SUMS` + unit tests) across all 20
   unpacked directories in `labs/*`, plus C++20 lab compilation (`-Wall -Wextra -Werror`).
4. **Gate 4 (`scientific`)**: selected CP2 accuracy/operator, SciML and MPC
   regression modules plus revision-state and traceability checks. The operator
   suite needs the optional runtime (see `ARGESIM_SCIML_PYTHON`). This gate does
   not run the full ARGESIM observable suite or a topology scaling experiment.
5. **Gate 5 (`publication`)**: build the four PDFs with the native XeLaTeX
   toolchain or the configured Docker toolchain; check specific fatal and
   unresolved-reference log patterns, PDF navigation/attachments and text, and
   run the configured rasterization check. This is not a zero-warning guarantee.
6. **Gate 6 (`extended_research`)**: returns `SKIPPED_EXTENDED` by default. The
   opt-in `--run-extended` currently runs only `run-suite --profile definition
   --benchmark C01`. Full-grid QSS3/4, large-N PDES and operator sweeps remain
   deferred workloads, not executions of Gate 6.

## Traceability Manifests & Revision Governance

Registered figures, comparison tables and data can be linked via
machine-readable `TraceabilityManifest` records under
`docs/quality/grand_revision/traceability/manifests/*.json` (merged into
`manifest_index.json`), capturing `artifact_id`, `artifact_type`, `git_commit`,
`experiment_id`, `config_path`, `solver_id`, `solver_version`, `seed`,
`command`, `data_path`, `data_sha256`, `figure_id`, `book_section`, and
`verified_utc`. All 17-dimension page/section coverage fragments, P0-P3 findings,
and figure registries in the revision state are checked by
`scripts/merge_revision_state.py --check`.

## Execution Evidence & Provenance

From the repository root, run a single task or a benchmark suite:

```sh
python3 -m argesim_benchmarks run C01 C
python3 -m argesim_benchmarks run-suite --profile smoke --benchmark C01
```

`run-suite` records the task entrypoint, supplied arguments, effective defaults,
seed, UTC timestamps, elapsed wall time, environment metadata, and failure
details. For clean worktrees, `argesim_benchmarks/evidence.py` embeds the exact
Git HEAD SHA (or `ARGESIM_GIT_SHA` for verified source exports).

<a id="diagnostic-timing-and-parallel-comparisons"></a>

## Diagnostic Timing & Physical-Core vs SMT Discipline

```sh
python3 -m argesim_benchmarks run-performance --profile smoke --benchmark C01 --task C01:C \
  --warmup 1 --repetitions 9 --output-dir benchmark-results/c01-diagnostic
```

Performance and scaling studies (`argesim_benchmarks/performance.py`,
`argesim_benchmarks/parallel.py`, `argesim_benchmarks/experiments/perf_scaling.py`)
use single-thread settings for selected serial baselines. Record whether CPU
affinity was available and distinguish physical-core counts from logical CPUs
when reporting speedup or efficiency. Diagnostic timings alone do not establish
independent numerical validation or comparable workload parity.

## Continuous, Hybrid, and Spatial Solvers

Compare solvers using identical equations, initial states, intervals, and
observables, keeping accepted/rejected step and RHS evaluation counts alongside
wall time. The hybrid runtime (`argesim_benchmarks/hybrid.py`) checks directed
guards on accepted steps, isolates roots on cubic Hermite interpolants or affine
BQSS1 flights, and reports `EventBracket(..., diagnosis="time_resolution")` when
floating-point resolution prevents tighter bracketing (`argesim_benchmarks/solvers/roots.py`).

For PDEs (C19R, CP2), space and time discretizations are varied independently.
Regular index-one DAEs use residual/projection solvers (`argesim_benchmarks/solvers/dae.py`),
while higher-index mechanical systems use index reduction or symplectic RATTLE.

## Discrete-Event Ordering & PDES Experiments

`HyperTime` represents rational macro time plus an integer microstep.
`DesScheduler` orders callbacks by macro time, microstep, integer priority, and
FIFO insertion order. Seven calendar implementations (`nsa_devs/calendars.py`:
binary heap, indexed heap, d-ary heap, Calendar Queue, Ladder Queue, bucket
calendar, hierarchical calendar) and both conservative Lookahead/null-message
and optimistic Time Warp PDES engines (`nsa_devs/pdes.py`) are verified against
identical deterministic event traces.

```sh
python3 benchmarks/benchmark_event_chain.py --length 1000 --repeat 21
python3 benchmarks/benchmark_euler_convergence.py
```

## Scientific Neutrality for SciML, Neural Operators, and MPC

Report splits, compute budgets and negative results per experiment. The CP2
operator baseline uses train/validation/test splits; the separate textbook UQ
experiment also reserves a conformal calibration split. Evaluate non-finite
fallbacks or out-of-distribution rollouts where the model provides such tests.
The closed-loop and actuator checks cover selected observer and MPC workloads,
not every architecture or operating point.
