# ARGESIM and NSA-DEVS Reference Suite & Three-Volume Textbook

Run the ARGESIM benchmarks (`C01`-`C22`, `CP1`, `CP2`), execute the 20
standardized calculation laboratories (`labs/`), verify numerical solvers and
C++20 kernels, evaluate Neural Operators and MPC studies, or build the canonical
three-volume textbook ("Numerische Simulation dynamischer Systeme").
Python 3.10 or later is required. The core packages (`argesim_benchmarks` and
`nsa_devs`) depend solely on the Python standard library. The `dae` extra adds
CasADi/IDAS; the `operators` extra adds the SciML runtime. SciPy differential
checks use a separate SciPy installation. XeLaTeX is an external publication
toolchain, not a Python extra.

## Quick Start from a Checkout

List benchmark families, inspect a task contract, and run C01:

```sh
python3 -m argesim_benchmarks list
python3 -m argesim_benchmarks describe C01
python3 -m argesim_benchmarks run C01 C
```

Run the `smoke` suite across the registered tasks (75 in the catalog), or run unit tests:

```sh
python3 -m argesim_benchmarks run-suite --profile smoke
python3 -m argesim_benchmarks run-suite --profile smoke --benchmark C19R --benchmark C22
python3 -m unittest discover -s tests -v
```

For installed `argesim` and `argesim-cifasis-oracle` console entrypoints, run
`python3 -m pip install -e .` in a virtual environment. The `definition` profile
executes full registered workloads, including CP2's 350,000-iteration cavity
calculation. For C18, supply training and validation CSVs to `run C18 all`; its
smoke task selects the digitized Figures 1 and 2 reconstruction, not the
original pair of 100 Hz recordings
([C18 provenance](docs/C18_FIGURE_RECONSTRUCTION.md)).

## Three-Volume Textbook and Gesamtausgabe

This checkout contains the v11.1 textbook sources. The four PDFs and two
distribution ZIPs are recorded in the [publication manifest](docs/ARGESIM_Buchstand.json). The
[v9.22 Gesamtausgabe and lab notes](docs/lehrbuch/gesamtausgabe/Labor.md)
document the earlier single-volume edition.

The canonical LaTeX sources are under `book/canonical/` and `book/masters/`.
Build them with `book/build/build_books.py` or `scripts/build_studienbuch.py`
with the native XeLaTeX toolchain or the `argesim-book-toolchain:trixie` container.

| Volume | Scope | Canonical Source | Output PDF |
|---|---|---|---|
| **Band I -- Grundlagen** | Chapters `I.1`..`I.10`: modeling, floating-point, ODEs, adaptive RK, stiff/implicit solvers, DAEs/RATTLE, hybrid systems, MOL/PDEs | `book/masters/band1_grundlagen.tex` | [Band I PDF](docs/ARGESIM_Band_I_Grundlagen.pdf) |
| **Band II -- Solvertechnik** | Chapters `II.1`..`II.12`: solver architecture, ODE/DAE/hybrid implementation, DES/DEVS, QSS1-QSS4, LIQSS/mLIQSS, 7 event calendars, PDES, D2Q9 LBM, AoS/SoA & scaling | `book/masters/band2_solvertechnik.tex` | [Band II PDF](docs/ARGESIM_Band_II_Solvertechnik.pdf) |
| **Band III -- Anwendungen** | Chapters `III.1`..`III.12`: benchmark methodology, C01-C22/CP1/CP2 studies, SciML & 10 Neural Operators, OOD/UQ/hybrid solvers, POD-ROM, Kalman, Offset-free MPC | `book/masters/band3_anwendungen.tex` | [Band III PDF](docs/ARGESIM_Band_III_Anwendungen.pdf) |
| **Gesamtausgabe** | All 34 chapters (`I.1`..`III.12`), Appendices `A`..`F`, verified BibTeX, and embedded lab attachments | `book/masters/gesamtausgabe.tex` | [Gesamtausgabe PDF](docs/ARGESIM_SOLVER_STUDY.pdf) |

Use the [v11.1 publication snapshot](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/tree/book-v11.1) to check
its recorded source and artifact hashes.

```sh
python3 scripts/build_studienbuch.py --check
python3 scripts/build_studienbuch.py --full-lab /tmp/ARGESIM_Rechenlabor_v11_1.zip
```

For the first v12.0 edition, use the publication command under
[Six Automated Quality Gates](#six-automated-quality-gates) once from the clean
accepted commit. Set `stage` to an empty directory outside the checkout and
append `--expected-edition v12.0 --publication-stage "$stage"` to that command.
Use `--output-dir "$GATES_DIR"` for its detached report. Gate 5 checks the
finished four PDFs, both ZIPs and the publication manifest before handoff.

Keep the original `publication_report.json` detached from the checkout. For a
one-build handoff, commit the finished manifest, four PDFs and two ZIPs under
`docs/` in a single artifact-only child of the source used by Gate 5. From a
clean checkout of that child, supply the original report with the other gate
reports to W10 via `--gates-dir`. W10 checks the digest authenticated by the
existing signoffs, the producer receipt and the committed and checked-out
artifact bytes. Gates 1-4 and the signoffs still name the child. W10 runs its
final checks there, including W08 page evidence and the M14 and Full ZIP
bindings. A bound publication handoff establishes provenance for Gate 5 only.
Release still requires full W10 acceptance and the release owner's authorization.

### When Studienbuch builds the full candidate

| Event at the selected source | Gate 5 | Required inputs |
|---|---|---|
| Ordinary PR, main push, or manual branch dispatch with both flags off | `NOT_REQUESTED` | Existing source, published-artifact, operator and reference checks keep their own results. |
| Direct dispatch with `produce_candidate=true` on `codex/v12-integration` | First candidate production, currently blocked | Requires independent #132 acceptance and a trusted STARTING reservation. The full `accepted_source_sha` must match the event and checkout. `expected_edition` and the source edition must both be `v12.0`. |
| Manual `release_check=true` or a `book-v*` release tag | Strict verification of existing release bytes | Requires source, published-book and detached acceptance checks. The tag selects the edition. |
| Reusable workflow call | Strict verification by default | `release_check=false` selects ordinary checks on a branch. Book tags always select strict verification. The reusable interface has no production input. |

A production request with both flags set, on a tag, or outside the authorized
branch fails. Once authorized, candidate production uses a single Gate 5
invocation after the operator source checks pass, on the first run attempt.
It stages the four PDFs, Core and Operator ZIPs, bound manifest and publication
report. Ordinary checks exercise the unpacked labs under `labs/`. Strict
verification uses the existing Full ZIP for the packaged offline checks.

Before a live production request, independently review the routing change and
verify the deployed dispatch interface against the selected workflow and ref.
The operator needs current authenticated Astra #132 full source acceptance
for the exact Draft #152 head, base and edition, including the required source
gates and finding disposition. A live authority must implement the existing
atomic STARTING contract, admit only the initial reservation and reconcile it
against the exact observed run. Reuse an existing matching run. An unknown
acknowledgement, ambiguous match or failed run stays on hold. The workflow
blocks production until that authority can verify the dispatch binding.

Strict verification stays blocked until a trusted transport can stage the
exact candidate's detached evidence under `$RUNNER_TEMP/argesim-release-evidence`.
W10 needs `gates/` with the five executed gate reports, `state/` with the
findings state, W08 matrix and W10 signoffs, `renders/` with genuine W08 page
renders, `m14_offline_acceptance.json`, and `ARGESIM_Full_Rechenlabor.zip`.
Provision trusted public keys independently at
`$RUNNER_TEMP/argesim-release-trust-roots.json`. W10 checks the selected checkout
and verifies the signed bindings before the workflow extracts that same Full
archive into a temporary directory outside the checkout. The strict route
requires both W10 and the packaged offline checks to pass.

**Preview an affected figure.** Set `base` and `head` to the two commits being
reviewed. List surviving changed figure assets at the selected head.

```sh
git diff --no-renames --name-only --diff-filter=AM "$base" "$head" -- \
  ':(glob)book/figures/**/*.svg' ':(glob)book/figures/**/*.pdf'
```

View a listed SVG directly. For a listed one-page PDF set `figure` to its
exact path and preview those committed bytes outside the checkout.

```sh
preview=$(mktemp -d)
git show "$head:$figure" > "$preview/figure.pdf" &&
  python3 scripts/render_pdf_pages.py "$preview/figure.pdf" --pages 1 --out-dir "$preview"
```

For generator or data changes, use the W09 impact report, the figure registry
and the actual diff to identify the affected ID. For example, from the reviewed
checkout, regenerate a changed Band III v11 figure with
`python3 book/figures/band3/generate_band3_v11_figures.py --only "$id" --out-dir "$preview"`.
Shared inputs and generators without a per-figure selector require inspection.
For layout in context use the affected volume of the existing
[manual cloud PDF preview and its approval procedure](.github/workflows/README_cloud_pdf.md).
Prose or CI edits alone require no figure regeneration.

For v11.1, Git-backed Core and Full package inputs come from
`HEAD`. Both modes record that source commit in `M14_BUILD.json`.

- **Core** (`--core-lab ZIP`): 7 standard labs + 18 mini-experiments, with the required split field archives.
- **Full** (`--full-lab ZIP`): 20 standard labs + 18 mini-experiments, with all split field archives and expanded legacy field paths.
- `--core-all` extends Core to 20 + 18 and the full split field catalog, without Full's expanded field paths.

The published Bachelor ZIP is the Git-backed Core package. The Operator ZIP
and compatibility archive are separate products, not Core or Full.

- [Bachelor lab ZIP](docs/ARGESIM_Bachelor_Rechenlabor.zip?raw=true) contains core exercises, `pruefen.py`, and QSS, PDES, and cavity labs.
- [Operator comparison ZIP](docs/ARGESIM_Operatoren_Vergleichsstudie.zip?raw=true) contains the standalone Modaloperator and SciML comparison study. It is neither Core nor Full.
- [Laborquellen.zip](docs/lehrbuch/gesamtausgabe/pakete/Laborquellen.zip?raw=true) is a historical compatibility bundle, not an input to Git-backed Core or Full. See the [lab notes](docs/lehrbuch/gesamtausgabe/Labor.md#das-vollstaendige-labor-oeffnen) for checksum scope and run commands.

## Repository Architecture & Verified Components

- `argesim_benchmarks/models/`: implementations for 24 official ARGESIM families; `argesim_benchmarks/catalog.py` and `argesim_benchmarks/runner.py` hold the catalog and task registry.
- `argesim_benchmarks/solvers/`: classical explicit/implicit ODEs (`euler`, `rk4`, `rk23`, `esdirk32`, `rk45`), quantized-state solvers (`qss1`-`qss4`, `bqss1`, `cqss1`, `liqss1`-`3`, `mliqss1`-`3`, `eliqss1`-`3`, `cheqss1`-`3`, `liqss-bdf`), optional residual IDAS and separate native projection/RATTLE helpers (`dae.py`), Brent-ULP event localization (`roots.py`) with the hybrid runtime at `argesim_benchmarks/hybrid.py`, LBM (`lbm.py`), SciML Neural Operators (`sciml/`: `FNO`, `TFNO`, `SFNO`, `UNO`, `UQNO`, `FNOGNO`, `GINO`, `LocalNO`, `CoDA-NO`, modal/physics-structured), and control/ROM (`control/`: POD-Galerkin, Luenberger, Kalman, Offset-free MPC).
- `argesim_benchmarks/kernels/`: 4 C++20 reference kernels (`cavity_d2q9.cpp`, `gruppen_qss34.cpp`, `rhs_vertrag.cpp`, `calendar_bench.cpp`) use `-std=c++20 -O2 -Wall -Wextra -Werror -pedantic` in the C++20 reference harness when a suitable compiler is available.
- `nsa_devs/`: `HyperTime` superdense time, `DesScheduler`, 7 event calendars (`calendars.py`: binary, indexed, d-ary heap, Calendar Queue, Ladder Queue, bucket, hierarchical), and conservative + optimistic Time Warp PDES (`pdes.py`).
- `labs/`: 20 standardized 11-part executable labs (`README.md`, `model.py`, `impl.py`/`impl.cpp`, `config/`, `reference/`, `experiments/`, `results/`, `tests/`, `figures/`, `evaluate.py`, `exercises.md`) plus `labs/_shared/field_loader.py` verifying the ~251 MB multi-part field archives in `Feldpakete.json`.
- `docs/quality/grand_revision/`: persistent revision governance, coverage matrix, finding database, didactic graph, Alt-Neu migration matrix, traceability manifests, and [detached gate report guidance](docs/quality/grand_revision/gates/README.md).
- `docs/quality/didactic_excellence/`: didactic review workflow state and evidence. [Board #114](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/114) coordinates distributable Cloud tasks; it is separate from manual workflow dispatch approval.

## Six Automated Quality Gates

Execute all quality gates via `scripts/run_quality_gates.py`:

```sh
python3 scripts/run_quality_gates.py --gate fast
python3 scripts/run_quality_gates.py --gate numerical
python3 scripts/run_quality_gates.py --gate laboratory
python3 scripts/run_quality_gates.py --gate scientific
python3 scripts/run_quality_gates.py --gate publication
python3 scripts/run_quality_gates.py --gate extended_research
```

The extended gate skips unless `--run-extended` is supplied. Opt-in currently
runs only the C01 definition workload; it does not launch the deferred CP2,
PDES, or operator sweeps. Gate reports belong in detached output, not the
tracked report guidance directory.

| To find | Start here |
|---|---|
| Benchmark coverage, executable scope, and solver matrix | [ARGESIM coverage](ARGESIM_COVERAGE.md) |
| Evidence gates, performance topology, SciML rigor, and quality gates | [Benchmark methodology](METHODOLOGY.md) |
| Documentation index, dated studies, and ADRs | [Documentation index](docs/README.md), [ADRs](docs/adr/) |
| Outstanding discrepancies and input requirements | [Implementation audit](ARGESIM_AUDIT.md) |
| Grand Revision governance, didactic reviews, and Cloud coordination | [Master plan resolution](docs/quality/grand_revision/master_plan_resolution.md), [didactic review state](docs/quality/didactic_excellence/), [Board #114](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/114) |

## Pre-Commit and ASCII Policy

All new and rewritten repository files must contain strictly 7-bit ASCII bytes
(`0x00 <= b <= 0x7F`). Gate 1 (`fast`) runs `scripts/check_ascii.py`, which
allows existing per-path legacy exceptions; these are not a rule for new text.
Run `pre-commit install` once per checkout to check staged Python files with
Ruff before committing, or run `ruff check --no-fix .` manually to match CI.
