# Independent M7 Pass 2 Verification Review -- Reviewer D (HPC & Performance Engineer)

- **Reviewer Role**: Reviewer D (HPC & Performance Engineer)
- **Branch / State**: `rev/m7-reviews-and-release` (working tree includes Pass-1 repairs, refreshed `m3_perf_scaling_study.json`, regenerated figures, and rebuilt PDFs/ZIPs)
- **Pass-2 Verdict**: **CONDITIONAL_PASS** (**0 P0, 0 P1 blockers**; 9 of 10 Pass-1 findings **VERIFIED** end-to-end across code, tests, JSON data, `.tex` source, and rebuilt PDFs; `M7-D-008` is **PARTIALLY_VERIFIED** on its primary benchmark-validity fixes with **2 non-blocking P2 follow-ups** recorded in `docs/quality/grand_revision/findings/m7_pass2_D.csv`).

---

## 1. Executive Summary & Unit Test Verification

All P0 (`M7-D-003`) and P1 (`M7-D-001`, `M7-D-002`, `M7-D-004`, `M7-D-005`, `M7-D-006`, `M7-D-010`) defects as well as `M7-D-007` and `M7-D-009` have been substantively repaired, reflected in refreshed `docs/quality/grand_revision/traceability/data/m3_perf_scaling_study.json` (zero-contention run), propagated verbatim into `ch19`, `ch20`, `ch22`, `ch27`, `ch28`, and verified live inside the freshly rebuilt PDFs (`docs/ARGESIM_Band_I_Grundlagen.pdf`, `docs/ARGESIM_Band_II_Solvertechnik.pdf`, `docs/ARGESIM_Band_III_Anwendungen.pdf`, `docs/ARGESIM_SOLVER_STUDY.pdf`, built Dec 4 08:19-08:23 CET).

**Required Unit Test Execution**:
```text
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 -m unittest \
  tests.test_verif_calendars_pdes tests.test_des_scheduler tests.test_parallel_runtime -v
-> Ran 28 tests in 0.771s -- OK (0 failures, 0 skipped)
```
Confirmed key Pass-2 regression tests inside `tests.test_verif_calendars_pdes` (`12` tests):
- `test_conservative_pdes_horizon_accepts_until_microsteps_and_unbounded` (`ok`)
- `test_time_warp_defers_case3_anti_message_and_maintains_parity` (`ok`)
- `test_bucket_calendar_rewindows_long_horizon_and_compacts_reschedules` (`ok`)
- `test_ladder_queue_splits_bottom_when_rungs_exist` (`ok`)
- `test_all_four_cpp20_kernels_compile_and_pass_self_checks` (`ok`)

Note: `tests/test_labs_contract.py` (`ScalingAndTopologyTests.test_topology_worker_mode_and_karp_flatt`, lines 186-195) was also inspected directly and covers both `negative_speedup=False` (`tp=1.25, w=2`) and `negative_speedup=True` (`tp=2.5, w=2`) for `scaling_type="weak"`.

---

## 2. Finding-by-Finding Pass-2 Verification Table (`M7-D-001` .. `M7-D-010`)

| Finding ID | Sev | Pass-2 Status | Evidence Verified (Code, Data, Book, Rebuilt PDF) |
| :--- | :---: | :--- | :--- |
| `M7-D-001` | P1 | **VERIFIED** | `argesim_benchmarks/parallel.py:173-176` uses `tp > worker_count * t1` for `scaling_type == "weak"` (and `tp > t1` for strong). `tests/test_labs_contract.py:186-195` tests weak `negative_speedup`. Refreshed `m3_perf_scaling_study.json:111-157` reports `cp2_weak_scaling_process` with `negative_speedup=false` at `p=2` (`0.027798 s`, `S=1.1262`, `E=0.5631`, `f_e=0.7758`) and `p=4` (`0.050398 s`, `S=1.2424`, `E=0.3106`, `f_e=0.7398`). `ch22` (`alg:II_12_scaling_metrics` & `tab:II_12_m3_scaling`) and Band II PDF match. (Minor non-blocking doc nit: `ch22:379` still cites `tests/test_parallel_scaling.py`, logged as `M7-D-P2-002`.) |
| `M7-D-002` | P1 | **VERIFIED** | `ch28:74,235,250` and `ch22:353-360,390` cleanly separate the AMD EPYC 9V45 CPU-3 load perturbation (`S_4: 2.542 -> 0.633`, `0.270 -> 1.111 s` with 3 busy processes on CPU 3; 1-thread `0.688 -> 0.703 s`), EPYC 4-vs-2 CPU affinity (`2.72 vs 1.48`), EPYC full run (`58.71 -> 23.35 s, S_4=2.510`), and Intel Xeon unpinned slowdown (`296.33 -> 748.52 s, S_4=0.396, 4.49x CPU-s/s`). Verified in rebuilt Band II & Band III PDFs via `pdftotext`. |
| `M7-D-003` | P0 | **VERIFIED** | `ch28:129-145` (`bsp:III_6_mpi_halo`) derives the `257x257` CP2 MPI halo volume using the real `350,000` ticks on `2x4` tiles (`6,140 pops/tick * 8 B * 350,000 = 17,192,000,000 B ~ 17.192 GB`), contrasted directly against `1x8` row stripes (`10,766 * 8 * 350,000 ~ 30.145 GB`), and explains `1,024`-tick row-major cache advantage (`S_8=1.343` vs `1.06/1.13`). Verified in rebuilt Band III PDF. |
| `M7-D-004` | P1 | **VERIFIED** | `ch22:330` attributes `lbm_d2q9_aos_vs_soa` to `argesim_benchmarks/kernels/cavity_d2q9.cpp` (`-std=c++20 -O2`, `n=65, 400` steps) with refreshed values `0.093390 s` / `18.10 MLUPS` (AoS) vs `0.091768 s` / `18.42 MLUPS` (SoA), factor `1.018x`, `max_rho_diff < 1e-12`, and explains scalar boundary branches + L2/L3 residency. Verified in Band II PDF. |
| `M7-D-005` | P1 | **VERIFIED** | `ch19:206-233` changes Python table column header to `Durchsatz [Ops/s]` matching integer values (`64,169`, `51,116`, `48,531`, `34,671`, `30,359`, `24,975`, `24,489`) and updates C++20 `[MOps/s]` table (`7,954`, `7,774`, `7,161`, `6,080`, `5,180`) + exact `Ops/s` caption line. Every number matches `m3_perf_scaling_study.json` and rebuilt Band II PDF. |
| `M7-D-006` | P1 | **VERIFIED** | `nsa_devs/pdes.py:441-446,574-605` sets `cap = HyperTime.at(until_macro + 1)` (accepting all finite microsteps at `until_macro`) and replaces the `10**12` finite sentinel with `None` (`+inf`) channel clocks. `test_conservative_pdes_horizon_accepts_until_microsteps_and_unbounded` verifies `HyperTime(5, 3)` at `until=5` and `far_macro = 10**12 + 50` at `until=None` with full parity. |
| `M7-D-007` | P2 | **VERIFIED** | `nsa_devs/pdes.py:29-38,647-833,914-948` introduces `_clone_value`, single checkpoint clone per event, O(1) `unprocessed_pos_ids`/`cancelled_pos_ids`/`pending_anti`, `bisect`-indexed `processed_keys`, `maybe_compact_unprocessed()`, and Case-3 anti-message deferral until positive partner arrives (`test_time_warp_defers_case3_anti_message_and_maintains_parity` passes). On the `133,472`-event M3 parity study (`checksum=520233620`), Time Warp wall time dropped from ~33 s to `10.3346 s` (aggressive) / `10.8202 s` (lazy) with `12` rollbacks and `22` anti-messages. |
| `M7-D-008` | P2 | **PARTIALLY_VERIFIED** | Primary measurement-validity items in `argesim_benchmarks/experiments/perf_scaling.py` are fixed: `run_pdes_comparison` (`326-341`) now uses `schedule_policy="seeded_random"` (yielding active speculative rollbacks: `12` rollbacks, `22` anti-messages; `tw_lazy` still gets `0 lazy_hits` on the ring topology, honestly reported in `ch20:246`), and `run_worker_scaling` (`451,470`) uses `statistics.median(samples_t)` instead of `min()`. Large-N sweeps are explicitly documented as deferred under `docs/quality/grand_revision/gates/extended_research_report.json` on the 2-core / 7.62 GiB host, and `ch22:330` properly qualifies the `n=65` result. **Residual unfixed sub-items** (`calendar_bench.cpp` fixed `[0,256)` C++ `BucketCalendar` spilling `654,128` comparisons into `overflow_`; `perf_scaling.py` omitting `gruppen_qss34 --bench`; `gruppen_qss34.cpp` dense `O(N^3)` DST-I) are logged as non-blocking P2 `M7-D-P2-001`. |
| `M7-D-009` | P2 | **VERIFIED** | `nsa_devs/calendars.py:565-1364` adds `_slot_count` + `_maybe_compact()` tombstone compaction across `CalendarQueue`, `LadderQueue`, and `BucketCalendar`; `LadderQueue` now splits `_bottom` even when `_rungs` is non-empty; `BucketCalendar` dynamically re-windows `overflow` with sliding quantiles; `CalendarQueue._resize` uses `heapq.nsmallest(25, ...)`. Verified by `test_bucket_calendar_rewindows_long_horizon_and_compacts_reschedules` and `test_ladder_queue_splits_bottom_when_rungs_exist`. `ch28:63,94,214,271,287` explicitly document `qss3` `accepted_steps=0` on `[0, 0.25]` (`20` RHS, `2.35 ms`, `117.5 us/RHS`). |
| `M7-D-010` | P1 | **VERIFIED** | Restored legacy quantitative caveats and completeness across `ch20`, `ch22`, `ch27`, and `ch28`: MPI `2x4` tile (`6,140 pops/step, 32 pairs, S_8=1.06/1.13`) vs `1x8` row stripes (`10,766 pops/step, 14 pairs, S_8=1.343`), CP2 QSS3/4 prefix bounds (`t*=0.000894/0.001850`, no 350k extrapolation, `f_2=-1.59%/-4.86%`, QSS4 `3.750 -> 3.805` plateau, Rank-0 Poisson `42.86->50.04` / `65.37->76.38 MB`, active-cell skew, `31/96/224` & `0/96/224` rollbacks), CP1/C wavefront skew (`99.93%`, `28.77M` vs `4.66M`, `omega=2.6 rad/s`), C19R `297,710` trials / `22,218.91 s`, EPYC affinity (`2.72 vs 1.48`), `--oversubscribe --bind-to none` caveats, QSS_PDES_Studie Lagrange interface-band allocation, and PR #96 `ch27` `0.00739746 U_0` (`k=32,768` handoff, `45-46 CPU-min`, `89x` increment jump) + true cubic Hermite field blending `(1-w)*u_fine + w*u_hankel` (`alg:III_5_d2q9_hermite`). (Minor editorial observation: `ch28:149` `bsp:III_6_rollback` keeps rounded `726,000 / 792,000 = 8.33%` while `ch28:14,76,237` quote exact `726,381 / 791,673`.) |

---

## 3. Before-vs-After Evaluation (1-10 Scale, HPC / Parallel / Performance Methodology)

| Dimension | Pass 1 Score | Pass 2 Score | Evidence & Rationale |
| :--- | :---: | :---: | :--- |
| **Scaling Law & Topology Rigor** | 6 / 10 | **9 / 10** | Fixed Gustafson weak-scaling `negative_speedup` (`parallel.py:173-176`), weak regression tests (`test_labs_contract.py`), median aggregation (`perf_scaling.py:451,470`), refreshed zero-contention `m3_perf_scaling_study.json`, and accurate Band II/III reporting (`ch22`, `ch28`). (-1 only for `OrderedExecutor` `chunksize=1` and stale test filename `ch22:379`.) |
| **Discrete-Event & PDES Correctness / Complexity** | 6 / 10 | **9 / 10** | Fixed `ConservativePdesEngine` superdense `until` horizon & `None` infinity clocks, eliminated `TimeWarpPdesEngine` `O(Q)` pop+heapify & double state clones (~3.2x speedup on 133k events) plus Case-3 deferral, and bounded tombstone compaction across `CalendarQueue`, `LadderQueue`, `BucketCalendar` in Python (`28/28` tests green). (-1 because C++ `BucketCalendar` in `calendar_bench.cpp` still spills into `overflow_`.) |
| **Memory Layout, C++20 Kernels & Numerical Fidelity** | 6 / 10 | **8 / 10** | Corrected `ch22:330` attribution to C++20 `cavity_d2q9.cpp` with exact MLUPS (`18.10` vs `18.42`) and cache/vectorization rationale, restored PR #96 Hermite field blending in `ch27`, and aligned `ch19` calendar units (`[Ops/s]` & `[MOps/s]`). (-2 for `gruppen_qss34 --bench` omission and `O(N^3)` dense DST-I in C++.) |
| **Traceability, Book Sync & Legacy Completeness** | 5 / 10 | **9.5 / 10** | Fixed `bsp:III_6_mpi_halo` (`350,000` ticks, `2x4` tiles, `17.192 GB`), corrected EPYC `2.542 -> 0.633` perturbation vs Xeon `S_4=0.396`, clarified `qss3` `accepted_steps=0`, preserved all Kap. 16 / `QSS_PDES_Studie` / PR #96 caveats across `ch20`, `ch22`, `ch27`, `ch28`, and verified all updates in rebuilt Band I-III & Gesamtausgabe PDFs. |
| **Overall HPC & Performance Engineering** | **5.8 / 10** | **8.9 / 10** | Zero P0/P1 findings remain; release gate criteria are satisfied with transparent documentation of two minor P2 follow-ups (`M7-D-P2-001`, `M7-D-P2-002`). |
