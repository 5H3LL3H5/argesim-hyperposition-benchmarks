# Independent M7 Pass 1 Review -- Reviewer D (HPC & Performance Engineer)

- **Reviewer Role**: Reviewer D (HPC & Performance Engineer)
- **Review Scope**:
  - Performance & scaling harness: `argesim_benchmarks/parallel.py`, `argesim_benchmarks/performance.py`, `argesim_benchmarks/experiments/perf_scaling.py`
  - C++20 kernels: `argesim_benchmarks/kernels/{cavity_d2q9,gruppen_qss34,calendar_bench}.cpp`, `build_kernels.py`
  - Discrete-event & PDES engines: `nsa_devs/calendars.py`, `nsa_devs/pdes.py`
  - Traceability dataset: `docs/quality/grand_revision/traceability/data/m3_perf_scaling_study.json`
  - Canonical book chapters: `book/canonical/band2/{ch19_ereigniskalender_scheduler,ch20_pdes_synchronisation,ch21_pde_lbm_solver,ch22_speicher_parallel_performance}.tex`, `book/canonical/band3/{ch27_stroemung_kavitaet_cp2,ch28_parallelisierungsstudien}.tex`
  - Legacy baseline: `docs/lehrbuch/QSS_PDES_Studie.md` and `docs/lehrbuch/gesamtausgabe/lehrbuch_numerische_simulation.md` (`Kapitel 6, 8, 16`, including PR #95/#96)
- **Overall Verdict**: **CONDITIONAL / REVISIONS REQUIRED** (1 P0, 6 P1, 3 P2 findings logged in `docs/quality/grand_revision/findings/m7_pass1_D.csv`).

---

## 1. Executive Summary

The M3/M6 performance engineering stack establishes a clean host-topology-aware benchmarking foundation (`HostTopology`, physical-core vs SMT classification, Karp-Flatt `f_e`, 7-way deterministic event calendars, conservative CMB and optimistic Time Warp PDES parity, and self-contained C++20 `-Wall -Wextra -Werror` reference kernels) and preserves many quantitative metrics across `ch19..ch22` and `ch28`.

However, rigorous cross-checking against source code, `m3_perf_scaling_study.json`, and the legacy `lehrbuch_numerische_simulation.md` baseline uncovered **10 concrete defects** across code, data, and book prose:

1. **P0 (`M7-D-003`)**: `ch28` worked example `bsp:III_6_mpi_halo` fabricates `N_ticks = 200,000` on row stripes (`86.35 kB/tick`) to falsely reproduce `17.19 GB` (`17.27 GB`), whereas the real CP2 MPI run used `350,000` ticks on `2 x 4` tiles (`6,140 pops/step * 8 B * 350,000 = 17.192 GB`; row stripes over `350,000` ticks would be `30.14 GB`).
2. **P1 (`M7-D-001`)**: `argesim_benchmarks/parallel.py:173` sets `negative_speedup = bool(worker_count > 1 and tp > t1)` even for `scaling_type="weak"`, corrupting `m3_perf_scaling_study.json` (`cp2_weak_scaling_process` falsely flagged `negative_speedup: true` at `S_weak = 1.990` and `1.963`) while `ch22:186` prints corrected pseudocode (`parallel_s > workers * baseline_s`) labeled as matching `parallel.py`.
3. **P1 (`M7-D-002`)**: `ch28:74,216` completely inverts the legacy EPYC 9V45 contention perturbation (`0,633 -> 2,542` labeled `"EPYC-Fix"` / `"Effizienz"`), whereas in `lehrbuch_numerische_simulation.md:8851` three busy processes pinned onto CPU 3 *dropped* the paired speedup from `2.542` down to `0.633`. `ch22:324` further misattributes `2,54 -> 0,63` onto the Intel Xeon row.
4. **P1 (`M7-D-004`)**: `ch22:301` mislabels the `m3_perf_scaling_study.json` `lbm_d2q9_aos_vs_soa` timings (`20.221` vs `19.973` MLUPS) as `"Python/NumPy-LBM-Kernel"` instead of the compiled C++20 `cavity_d2q9.cpp` binary (`ch28:65` correctly states C++20).
5. **P1 (`M7-D-005`)**: `ch19:206-214` prints raw Python calendar `Ops/s` integers (`69,831`, `52,232`, ...) under the column unit `[kOps/s]`, creating a 1,000x unit error.
6. **P1 (`M7-D-006`)**: `ConservativePdesEngine.run(until=...)` (`nsa_devs/pdes.py:549,574`) caps `eot` at `(until_macro, 1)` (`after_epsilon(1)`), causing a deadlock (`RuntimeError`) whenever a valid event occurs at `HyperTime(until_macro, micro >= 1)` even though `DesScheduler` and `TimeWarpPdesEngine` accept all `micro` at `macro == until_macro`.
7. **P1 (`M7-D-010`)**: Several high-value legacy MPI/Xeon/EPYC/PDES/QSS/PR #96 findings from `lehrbuch_numerische_simulation.md` (`Kapitel 6, 8, 16`) and `QSS_PDES_Studie.md` are omitted or distorted (e.g., `2x4` tile vs 1D row-stripe `S_8 = 1.06/1.13` vs `1.343`, QSS3/4 prefix completeness caveats & `p=4 -> 8` plateau, CP1/C `99.93%` single-LP load skew, EPYC affinity `2.72` vs `1.48`, and `ch27` `alg:III_5_d2q9_hermite` turning Hermite field blending into a lid-velocity ramp starting at `k=32,768`).
8. **P2 (`M7-D-007`, `M7-D-008`, `M7-D-009`)**: Algorithmic and benchmark-design weaknesses in `TimeWarpPdesEngine` ($O(Q)$ `pop+heapify` per annihilation, double `deepcopy` per event, unhandled Case-3 anti-message head), `perf_scaling.py` (Time Warp `round_robin` produces `0` rollbacks in M3 JSON; `min()` instead of median; `gruppen_qss34` omitted; `cavity_d2q9` only L2/L3-resident `n=65` without OpenMP/SIMD; `BucketCalendar` spills 95% of `calendar_bench.cpp` QSS workload into `overflow_`), and `calendars.py` unbounded tombstones under repeated `reschedule()`.

---

## 2. Detailed Audit by Area

### 2.1 AoS vs SoA, Cache Locality, Thread/Process Overhead, Physical Cores vs SMT, Karp-Flatt, and `m3_perf_scaling_study.json`

1. **`cavity_d2q9.cpp` (`argesim_benchmarks/kernels/cavity_d2q9.cpp`)**:
   - `AoSBuffer` (`(y*n + x)*9 + k`, stride 9 spatially, stride 1 across `k`) and `SoABuffer` (`k*plane + y*n + x`, stride 1 spatially, stride `n^2` across `k`) are cleanly parameterized via `template <typename Buffer> step_d2q9(...)` and verified layout-invariant (`max |rho_AoS - rho_SoA| < 1e-12`).
   - Minor dead-code/redundant check at lines 148-158: top corners (`y == n - 1 && (x == 0 || x == n - 1)`) re-execute the exact same `sx < 0 || sx >= n || sy < 0 || sy >= n` bounce-back loop already executed at lines 129-139.
   - **HPC Cache/Vectorization Analysis**: At `n = 65` (`m3_perf_scaling_study.json`), one lattice buffer is `65 * 65 * 9 * 8 B = 304.2 KiB` (`608.4 KiB` for double-buffering), fitting inside the i5-3340M 3 MiB L3 cache. Because `step_d2q9` places boundary conditionals inside the inner `x` and `k` loops and is compiled at `-O2` without `-march=native` or `#pragma omp simd`, GCC does not vectorize the inner `x` loop. Under scalar cell-by-cell traversal, `SoABuffer` scatters accesses across 9 planes spaced by `33.8 KiB` (close to 32 KiB L1D / 8-way set associativity), explaining why `AoS` (`20.221 MLUPS`, `0.08358 s`) slightly edges `SoA` (`19.973 MLUPS`, `0.08462 s`, `soa_over_aos_speedup = 0.9877`).
   - **Misattribution (`M7-D-004`)**: `ch22:301` falsely calls this C++20 `cavity_d2q9.cpp` measurement `"AoS vs. SoA im Python/NumPy-LBM-Kernel"` (contradicting `ch28:65` and `perf_scaling.py:153-184`).
   - **Scope gap (`M7-D-008`)**: `cavity_d2q9.cpp` has no OpenMP support, and `perf_scaling.py` neither sweeps out-of-cache `n >= 512` grids nor repeats `--bench` for median/IQR statistics.

2. **`gruppen_qss34.cpp` (`argesim_benchmarks/kernels/gruppen_qss34.cpp`)**:
   - `SoAQssSolver` uses separate contiguous `n*n` arrays (`z[k]`, `psi[k]`, `zx[k]`, `zy[k]`, `u[k]`, `v[k]`), whereas `AoSQssSolver` packs 25 doubles (`200 B` `CellJet`) per cell and pays extra gather/scatter loops (`z_scratch`, `psi_scratch`) on every Taylor layer `k`.
   - `DiscretePoissonSolver::solve_poisson` uses 4 dense $m \times m$ matrix multiplies ($O(m^3) = O(n^3)$ per Poisson solve), rather than $O(N^2 \log N)$ FFT-based DST-I described in `ch21:76`. Appropriate for small self-check grids (`n = 13..33`), but an $O(N^3)$ bottleneck at `n = 257`.
   - `gruppen_qss34 --bench` is not invoked by `perf_scaling.py`, leaving AoS vs SoA QSS3/4 layout data absent from `m3_perf_scaling_study.json`.

3. **`parallel.py`, `performance.py`, `perf_scaling.py`, and `m3_perf_scaling_study.json`**:
   - `HostTopology` (`parallel.py:47-87`) cleanly extracts `physical_cores = 2`, `logical_cpus = 4`, `smt_threads = 2`, and pins `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1` in `perf_scaling.py:620-626`. (Note: calling `run_scaling_suite()` directly from Python bypasses `main()`'s env overrides.)
   - **Weak-scaling `negative_speedup` bug (`M7-D-001`)**: `parallel.py:173` uses `tp > t1` unconditionally for both `"strong"` and `"weak"`, flagging `cp2_weak_scaling_process` as `"negative_speedup": true` at `p=2` (`S_weak = 1.9897`, `E_weak = 99.49%`) and `p=4` (`S_weak = 1.9632`, `E_weak = 49.08%`). `ch22:186` shows the corrected formula `parallel_s > workers * baseline_s` while claiming `(nach argesim_benchmarks/parallel.py)`.
   - **Worker scaling & benchmark design (`M7-D-008`)**:
     - `OrderedExecutor.map` uses default `chunksize=1` (`parallel.py:213`), amplifying IPC overhead on short ~0.44 ms `_cp2_mc_sample` tasks (`28.5 ms` serial total for 64 tasks).
     - `perf_scaling.py:440,459` records `min(samples_t)` rather than median (`ch28:83` specifies median over `>= 5` runs after warmup; `performance.py` and `ParallelRun` use median).
     - `run_pdes_comparison` (`perf_scaling.py:325,329`) runs `TimeWarpPdesEngine` with default `schedule_policy="round_robin"`, producing `rollbacks = 0, anti_messages_sent = 0, lazy_hits = 0` in `m3_perf_scaling_study.json`, so aggressive vs lazy cancellation is unexercised in the M3 study file.
   - **Karp-Flatt `f_e` & physical-vs-SMT numbers**: All `strong` and `weak` `karp_flatt_fe`, `speedup`, and `efficiency` numerical values in `m3_perf_scaling_study.json` are mathematically consistent with `T_1`, `T_p`, and `p`:
     - `cp1_task_b_thread` (`p=2`): `0.037251 s -> 0.671202 s`, `S = 0.05550`, `E = 0.02775`, `f_e = 35.0363` (GIL thrashing).
     - `cp2_strong_scaling` process: `p=1: 0.028460 s`; `p=2 (phys): 0.024629 s, S = 1.1555, E = 0.5778, f_e = 0.7308`; `p=4 (smt): 0.068710 s, S = 0.4142, E = 0.1036, f_e = 2.8857`.
     - `cp2_strong_scaling` thread: `p=1: 0.029535 s`; `p=2: 0.055266 s, S = 0.5344, f_e = 2.7424`; `p=4: 0.031532 s, S = 0.9367, f_e = 1.0902`.
     - `cp2_weak_scaling_process`: `p=1: 0.032578 s`; `p=2: 0.032747 s, S = 1.9897, E = 0.9949, f_e = 0.00517`; `p=4: 0.066377 s, S = 1.9632, E = 0.4908, f_e = 0.3458`.

---

### 2.2 `nsa_devs/pdes.py` and `nsa_devs/calendars.py`

1. **7 EventCalendar implementations (`nsa_devs/calendars.py`)**:
   - All 7 classes (`BinaryHeapCalendar`, `IndexedHeapCalendar`, `DaryHeapCalendar(d=4)`, `CalendarQueue`, `LadderQueue`, `BucketCalendar`, `HierarchicalCalendar`) enforce identical deterministic ordering `(HyperTime, priority, sequence)` and idempotent `cancel`.
   - `BinaryHeapCalendar` properly compacts when `len(_heap) > max(64, int(compact_ratio * _live_count) + 32)`, achieving amortized $O(\log M)$ push/pop/reschedule and $O(1)$ amortized compaction.
   - `IndexedHeapCalendar` and `DaryHeapCalendar` perform true in-place `cancel` and `reschedule` (`_sift_up` + `_sift_down`) with `stale_skips = 0`. In Python, `_pos[id(entry)]` dict updates double per-swap overhead (`25.80` / `26.13 kOps/s` vs `BinaryHeap` `34.49 kOps/s`), whereas in C++20 (`calendar_bench.cpp`) flat `std::vector<Node>` indexing puts `DaryHeap4` first (`7.745 MOps/s`, `5796 KiB` RSS).
   - **Defects/Limits (`M7-D-008`, `M7-D-009`)**:
     - `CalendarQueue`, `BucketCalendar`, and `LadderQueue` (when `_rungs` is non-empty) lack tombstone compaction during pure `reschedule` loops where `_live_count` remains constant.
     - `CalendarQueue._resize` sorts all $N$ live items in $O(N \log N)$ rather than $O(N)$ / 25-sample partial sort.
     - `LadderQueue._insert_slot` (`calendars.py:962`) only splits `_bottom` when `not self._rungs`, allowing `_bottom` to grow as an unpartitioned $O(\log N)$ heap if events arrive before `r_start` while rungs exist.
     - `BucketCalendar` defaults (`[0, 256)` in Python, `[0, 256)` with `width=0.5, nbuckets=512` in `calendar_bench.cpp`) cause `calendar_bench.cpp --workload qss` (`t -> ~5000`) to spill ~95% of events into the `overflow_` binary heap (`654,128` comparisons vs `BinaryHeap`'s `685,823`, identical `4501` stale skips).

2. **`ConservativePdesEngine` (`nsa_devs/pdes.py:408-602`)**:
   - Pre-run Tarjan SCC check (`find_zero_lookahead_cycle`) correctly detects self-loops and multi-LP cycles with zero lookahead in $O(V + E)$.
   - Dynamic lookahead (`lookahead_fn`) is validated against static lower bounds (`dyn_la >= static_la`).
   - **Correctness bug (`M7-D-006`)**: At lines 549 and 574, `cap = HyperTime.at(until_macro).after_epsilon(1)` caps `eot` at `(until_macro, 1)`. Since line 494 requires `ev_time < lbts` while lines 467/496/527 allow events with `ev_time.macro <= until_macro` and arbitrary `micro >= 1`, any event at `HyperTime(until_macro, micro >= 1)` cannot satisfy `ev_time < (until_macro, 1)` and deadlocks `ConservativePdesEngine` (`RuntimeError`). Additionally, line 563 uses a magic `HyperTime.at(10**12)` ceiling for empty-inbox source LPs when `until=None`.
   - Complexity: `_lp_lbts` recomputes `min(in_clocks.values())` on every popped event ($O(\text{in\_degree})$).

3. **`TimeWarpPdesEngine` (`nsa_devs/pdes.py:632-976`)**:
   - **GVT & Fossil Collection**: `compute_gvt_and_fossil_collect` (lines 800-838) correctly accounts for `in_transit`, `lp.unprocessed[0]`, and `lp.lazy_pending` timestamps (`HyperTime`) and only fossil-collects `t < min_t`.
   - **Rollback & Cancellation (`M7-D-007`)**:
     - Annihilations in `deliver_message` (lines 753-781) perform $O(Q)$ linear search + `list.pop(i)` + $O(Q)$ `heapq.heapify(lp.unprocessed)`, and `processed` searches (`rollback_lp`, Case-2 anti-message) are linear $O(C)$.
     - Two `copy.deepcopy(lp.state)` calls per event (`lines 895, 897`) plus `deepcopy` in fossil collection (`line 828`) create ~4.6x overhead over sequential even with 0 rollbacks.
     - Lines 853 & 882-885 assume an unmatched Case-3 anti-message can never sit at the head of `lp.unprocessed` when an LP is scheduled, raising `RuntimeError` rather than skipping/deferring that LP until its positive partner arrives.

---

### 2.3 Book Parity (`ch19..ch22`, `ch27`, `ch28`) vs `m3_perf_scaling_study.json` and Legacy Baseline (`lehrbuch_numerische_simulation.md`, `QSS_PDES_Studie.md`)

1. **Traceability to `m3_perf_scaling_study.json`**:
   - **Exact matches**: `ch19` Python/C++20 calendar numbers (aside from the `1000x` `[kOps/s]` header bug `M7-D-005`), `ch20` 133,472-event / checksum `37,084,572` PDES timings, `ch21` `n=65, steps=400` LBM diagnostics (`4225 -> 4226.488719`, `3.524e-4`, `ke=1.040233`, `(-0.010888, 0.000761)`), `ch22` `tab:II_12_m3_scaling` CP1/CP2 strong & weak scaling numbers, and `ch28` `tab:III_6_summary` / `fig_III_06` numbers all match `m3_perf_scaling_study.json` accurately.
   - **Discrepancies**:
     - `ch19:206` `[kOps/s]` header vs raw `Ops/s` values (`M7-D-005`).
     - `ch22:186` prints fixed weak-scaling `neg_speedup` logic that `parallel.py:173` does not implement (`M7-D-001`).
     - `ch22:301` misattributes C++20 `cavity_d2q9.cpp` (`20.221` / `19.973` MLUPS) to `"Python/NumPy-LBM-Kernel"` (`M7-D-004`).
     - `ch28:63,260` discusses `qss3` on `N=20` diffusion (`20` RHS, `3.97 ms`) without noting `accepted_steps = 0` (`M7-D-009`).

2. **Legacy MPI / Xeon / EPYC / PDES / QSS / PR #96 Fidelity (`lehrbuch_numerische_simulation.md` Kap. 6, 8, 16 & `QSS_PDES_Studie.md`)**:
   - **Errors / Inversions**:
     - `ch28:123-127` (`bsp:III_6_mpi_halo`) invents `N_ticks = 200,000` for row stripes to fake-match `17.19 GB` (`M7-D-003`).
     - `ch28:74,216` inverts EPYC `2.542 -> 0.633` load-perturbation speedup drop into `"EPYC-Fix: 0,633 -> 2,542"` `"Effizienz"`, and `ch22:324` puts `2,54 -> 0,63` onto Xeon (`M7-D-002`).
     - `ch27:14,83,90,250` misattributes the `0.007397 U_0` jump (abrupt `k=32,768` coarse handoff in PR #96) to `n=0` impulsive lid start, and `alg:III_5_d2q9_hermite` implements a lid-velocity ramp (`u_lid=0` for `n <= 32,768`) instead of Hermite field blending `(1-w) u_fine + w u_Hankel` (`M7-D-010`).
   - **Omitted Legacy Findings (`M7-D-010`)**:
     - MPI `2 x 4` tiles (`6,140 pops/step`, `32` pairs, `S_8 = 1.06/1.13`) vs 1D row stripes (`10,766 pops/step`, `14` pairs, `S_8 = 1.343`) over 1,024 ticks (`lehrbuch:8861`).
     - CP2 componentwise QSS3/4 prefix limitations: 8-interval `t* = 0.000894 / 0.001850`, serial continuations (`111.29 / 42.88` and `258.34 / 103.17` ticks), `p=2` superlinear `f_2 = -1.59% / -4.86%`, QSS4 `p=4 -> 8` overlapping plateau, Rank-0 Poisson payload scaling (`42.86 -> 50.04 MB`, `65.37 -> 76.38 MB`), active-cell concentration (`all 8 QSS3 contacts in last row stripe; 4:3:1 on LPs 4,5,7`), and `8/32`-interval partition rollback table (`lehrbuch:8651,8758-8781,8826-8839`).
     - CP1/C wavefront skew (`99.93%` on 1 of 4 LPs, `75.79%` on 1 of 8 LPs, `28.77M` discarded vs `4.66M` committed, `omega = 2.6 rad/s` `S_8 = 0.615 / 0.121`), C19R `297,710` probe events / `11,556` releases, double-pulse `S_8 = 0.087 / 0.069`, and `22,218.91 s` idle-cell spread at `864,000 s` (`lehrbuch:3557,3596,8861-8865`).
     - Cluster topology/affinity caveats (`EPYC S_4 = 2.72 vs 1.48`, `--oversubscribe --bind-to none`, missing `lscpu -e` / sibling lists, Xeon `170.5 -> 365.5 s` with I/O) and `QSS_PDES_Studie.md` interface band-allocation optimization ($B_{kj}(T)$, $d_j \propto \sqrt{V_j/w_j}$).
     - PR #96 `45-46 CPU-min` offline prep cost and `206%` relative 4-tick increment error at ramp end (`lehrbuch:9018,9036`).

---

## 3. Finding Register (`m7_pass1_D.csv`)

| ID | Severity | Dimension | Target | Summary |
|---|---|---|---|---|
| `M7-D-001` | P1 | `dim_03_algo` | `parallel.py:173`, `m3_perf_scaling_study.json`, `ch22:186` | `negative_speedup` uses `tp > t1` for `weak` scaling |
| `M7-D-002` | P1 | `dim_04_sci_rigor` | `ch28:74,216`, `ch22:324` | EPYC `2.542 -> 0.633` perturbation inverted & misattributed |
| `M7-D-003` | P0 | `dim_01_math` | `ch28:123-127` | Fabricated `200,000` ticks on row stripes to fake `17.19 GB` |
| `M7-D-004` | P1 | `dim_14_impl_link` | `ch22:301` | C++20 `cavity_d2q9.cpp` mislabeled as Python/NumPy kernel |
| `M7-D-005` | P1 | `dim_10_notation` | `ch19:206-214` | 1,000x unit mismatch (`[kOps/s]` header with `Ops/s` values) |
| `M7-D-006` | P1 | `dim_03_algo` | `nsa_devs/pdes.py:549,574` | `ConservativePdesEngine` deadlocks on `HyperTime(until, micro >= 1)` |
| `M7-D-007` | P2 | `dim_03_algo` | `nsa_devs/pdes.py:753-897` | `TimeWarpPdesEngine` $O(Q)$ annihilation `heapify`, 2x `deepcopy`, Case-3 crash |
| `M7-D-008` | P2 | `dim_04_sci_rigor` | `perf_scaling.py`, `kernels/*.cpp` | `round_robin` yields 0 TW rollbacks; `min()` vs median; missing `gruppen_qss34` / large-N LBM; `BucketCalendar` overflow spill |
| `M7-D-009` | P2 | `dim_03_algo` | `calendars.py`, `ch28:63,260` | Unbounded tombstones on `reschedule()` in CQ/Bucket/Ladder; `qss3` `accepted_steps=0` unmentioned |
| `M7-D-010` | P1 | `dim_05_completeness` | `ch20`, `ch22`, `ch27`, `ch28` | Missing legacy MPI tile vs stripe, QSS3/4 prefix caveats, CP1/C skew, EPYC affinity, PR #96 prep cost & `alg:III_5_d2q9_hermite` error |
