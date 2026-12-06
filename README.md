# ARGESIM and NSA-DEVS Reference Suite & Three-Volume Textbook

Run the ARGESIM benchmarks (`C01`-`C22`, `CP1`, `CP2`), execute the 20
standardized calculation laboratories (`labs/`), verify numerical solvers and
C++20 kernels, evaluate Neural Operators and MPC studies, or build the canonical
three-volume textbook ("Numerische Simulation dynamischer Systeme").
Python 3.10 or later is required. The core packages (`argesim_benchmarks` and
`nsa_devs`) depend solely on the Python standard library; optional extras unlock
SciPy/IDAS differential checks, PyTorch/`neuralop` SciML studies, and XeLaTeX
publication builds.

## Quick Start from a Checkout

List benchmark families, inspect a task contract, and run C01:

```sh
python3 -m argesim_benchmarks list
python3 -m argesim_benchmarks describe C01
python3 -m argesim_benchmarks run C01 C
```

Run all 75 registered tasks under the `smoke` profile or run unit tests:

```sh
python3 -m argesim_benchmarks run-suite --profile smoke
python3 -m argesim_benchmarks run-suite --profile smoke --benchmark C19R --benchmark C22
python3 -m unittest discover -s tests -v
```

For installed `argesim` and `argesim-cifasis-oracle` console entrypoints, run
`python3 -m pip install -e .` in a virtual environment. The `definition` profile
executes full registered workloads, including CP2's 350,000-iteration cavity
calculation. For C18, supply training and validation CSVs to `run C18 all`; its
smoke task selects the digitized Figure 1 trace reconstruction
([C18 provenance](docs/C18_FIGURE_RECONSTRUCTION.md)).

## Three-Volume Textbook and Gesamtausgabe

This checkout contains the v11.0 textbook revision candidate. The four published
PDFs and two release lab ZIPs below are v10.0 artifacts recorded in the
[publication manifest](docs/ARGESIM_Buchstand.json). The
[v9.22 Gesamtausgabe and lab notes](docs/lehrbuch/gesamtausgabe/Labor.md)
document the earlier single-volume edition.

The canonical LaTeX sources are under `book/canonical/` and `book/masters/`.
Build them with `book/build/build_books.py` or `scripts/build_studienbuch.py`
inside `argesim-book-toolchain:trixie`.

| Volume | Scope | Canonical Source | Output PDF |
|---|---|---|---|
| **Band I -- Grundlagen** | Chapters `I.1`..`I.10`: modeling, floating-point, ODEs, adaptive RK, stiff/implicit solvers, DAEs/RATTLE, hybrid systems, MOL/PDEs | `book/masters/band1_grundlagen.tex` | [Band I PDF](docs/ARGESIM_Band_I_Grundlagen.pdf) |
| **Band II -- Solvertechnik** | Chapters `II.1`..`II.12`: solver architecture, ODE/DAE/hybrid implementation, DES/DEVS, QSS1-QSS4, LIQSS/mLIQSS, 7 event calendars, PDES, D2Q9 LBM, AoS/SoA & scaling | `book/masters/band2_solvertechnik.tex` | [Band II PDF](docs/ARGESIM_Band_II_Solvertechnik.pdf) |
| **Band III -- Anwendungen** | Chapters `III.1`..`III.12`: benchmark methodology, C01-C22/CP1/CP2 studies, SciML & 10 Neural Operators, OOD/UQ/hybrid solvers, POD-ROM, Kalman, Offset-free MPC | `book/masters/band3_anwendungen.tex` | [Band III PDF](docs/ARGESIM_Band_III_Anwendungen.pdf) |
| **Gesamtausgabe** | All 34 chapters (`I.1`..`III.12`), Appendices `A`..`F`, verified BibTeX, and embedded lab attachments | `book/masters/gesamtausgabe.tex` | [Gesamtausgabe PDF](docs/ARGESIM_SOLVER_STUDY.pdf) |

Use a checkout of the v10.0 publication revision to check its recorded source
and artifact hashes.

```sh
python3 scripts/build_studienbuch.py --check
python3 scripts/build_studienbuch.py --full-lab /tmp/ARGESIM_Rechenlabor_v10_0.zip
```

Build and verify the candidate sources in a separate output directory. The
current build script still writes v10.0 in its manifest.

```sh
python3 scripts/build_studienbuch.py --volume all --output-dir /tmp/argesim-book-candidate
python3 scripts/build_studienbuch.py --verify-pdf --output-dir /tmp/argesim-book-candidate
```

For the v11.0 candidate, Git-backed Core and Full package inputs come from
`HEAD`. Both modes record that source commit in `M14_BUILD.json`.

- **Core** (`--core-lab ZIP`): 7 standard labs + 18 mini-experiments, with the required split field archives.
- **Full** (`--full-lab ZIP`): 20 standard labs + 18 mini-experiments, with all split field archives and expanded legacy field paths.
- `--core-all` extends Core to 20 + 18 and the full split field catalog, without Full's expanded field paths.

The repository downloads below are historical v10.0 ZIPs or compatibility
material, not candidate Core/Full artifacts.

- [Bachelor lab ZIP](docs/ARGESIM_Bachelor_Rechenlabor.zip?raw=true) contains core exercises, `pruefen.py`, and QSS, PDES, and cavity labs.
- [Operator comparison ZIP](docs/ARGESIM_Operatoren_Vergleichsstudie.zip?raw=true) contains the standalone Modaloperator and SciML comparison study. It is neither Core nor Full.
- [Laborquellen.zip](docs/lehrbuch/gesamtausgabe/pakete/Laborquellen.zip?raw=true) is a historical compatibility bundle, not an input to Git-backed Core or Full. See the [lab notes](docs/lehrbuch/gesamtausgabe/Labor.md#das-vollstaendige-labor-oeffnen) for checksum scope and run commands.

## Repository Architecture & Verified Components

- `argesim_benchmarks/models/`: 24 official ARGESIM families (`C01`-`C22`, `CP1`, `CP2`) and `catalog.py`.
- `argesim_benchmarks/solvers/`: classical explicit/implicit ODEs (`euler`, `rk4`, `rk23`, `esdirk32`, `rk45`), quantized-state solvers (`qss1`-`qss4`, `bqss1`, `cqss1`, `liqss1`-`3`, `mliqss1`-`3`, `eliqss1`-`3`, `cheqss1`-`3`, `liqss-bdf`), DAE/projection/RATTLE (`dae.py`), hybrid/Brent-ULP event localization (`roots.py`, `hybrid.py`), LBM (`lbm.py`), SciML Neural Operators (`sciml/`: `FNO`, `TFNO`, `SFNO`, `UNO`, `UQNO`, `FNOGNO`, `GINO`, `LocalNO`, `CoDA-NO`, modal/physics-structured), and control/ROM (`control/`: POD-Galerkin, Luenberger, Kalman, Offset-free MPC).
- `argesim_benchmarks/kernels/`: 4 C++20 reference kernels (`cavity_d2q9.cpp`, `gruppen_qss34.cpp`, `rhs_vertrag.cpp`, `calendar_bench.cpp`) compiled with `-std=c++20 -O2 -Wall -Wextra -Werror`.
- `nsa_devs/`: `HyperTime` superdense time, `DesScheduler`, 7 event calendars (`calendars.py`: binary, indexed, d-ary heap, Calendar Queue, Ladder Queue, bucket, hierarchical), and conservative + optimistic Time Warp PDES (`pdes.py`).
- `labs/`: 20 standardized 11-part executable labs (`README.md`, `model.py`, `impl.py`/`impl.cpp`, `config/`, `reference/`, `experiments/`, `results/`, `tests/`, `figures/`, `evaluate.py`, `exercises.md`) plus `labs/_shared/field_loader.py` verifying the ~251 MB multi-part field archives in `Feldpakete.json`.
- `docs/quality/grand_revision/`: persistent revision governance, coverage matrix, finding database, didactic graph, Alt-Neu migration matrix, traceability manifests, and gate reports.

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

| To find | Start here |
|---|---|
| Benchmark coverage, executable scope, and solver matrix | [ARGESIM coverage](ARGESIM_COVERAGE.md) |
| Evidence gates, performance topology, SciML rigor, and quality gates | [Benchmark methodology](METHODOLOGY.md) |
| Documentation index, dated studies, and ADRs | [Documentation index](docs/README.md), [ADRs](docs/adr/) |
| Outstanding discrepancies and input requirements | [Implementation audit](ARGESIM_AUDIT.md) |
| Grand Revision governance, findings, and traceability | [Master plan resolution](docs/quality/grand_revision/master_plan_resolution.md) |

## Pre-Commit and ASCII Policy

All new and rewritten repository files must contain strictly 7-bit ASCII bytes
(`0x00 <= b <= 0x7F`), enforced by `scripts/check_ascii.py` in Gate 1 (`fast`).
Run `pre-commit install` once per checkout to check staged Python files with
Ruff before committing, or run `ruff check --no-fix .` manually to match CI.
