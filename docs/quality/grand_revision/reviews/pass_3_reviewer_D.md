# Independent M7 Pass 3 Final Signoff Review -- Reviewer D (HPC & Performance Engineer)

- **Reviewer Role**: Reviewer D (HPC & Performance Engineer)
- **Commit / Branch / PR**: `06a3f49` (`rev/m7-reviews-and-release`, PR #105)
- **Pass-3 Verdict**: **PASS** (**0 open findings** across `M7-D-001..010` and `M7-D-P2-001..002`; all 5 blocking quality gates green; all C++20 kernels and Python unit suites passing cleanly).

---

## 1. Executive Summary & Verification Commands

Commit `06a3f49` cleanly resolves both remaining Pass-2 P2 follow-ups (`M7-D-P2-001`, `M7-D-P2-002`) alongside external Codex P2 threads `PR#100-5` (`OrderPath` causality under same-time self-emission) and `PR#101-3,4` (topology-derived worker counts & git dirty provenance tracking). All **12** Reviewer D findings (`10` Pass-1 + `2` Pass-2) now have `status=verified` in `docs/quality/grand_revision/findings_db.csv` (`0` non-verified).

### Commands Executed (Read-Only Verification, No Docker)
1. **C++20 Kernel Suite**:
   ```text
   make -C argesim_benchmarks/kernels test
   ```
   - `cavity_d2q9 --verify --n 21 --steps 50`: `aos_soa_max_rho_diff=0`, `mass_rel_err=0.000252175`.
   - `gruppen_qss34 --self-check --n 13 --t-end 0.05`: `max_poisson_res=3.924378184e-15` (QSS3) and `3.747002708e-15` (QSS4), `qss3_aos_soa_max_diff=0`, `qss4_aos_soa_max_diff=0`.
   - `rhs_vertrag --self-check`: `rhs_vertrag_self_check=PASS allocs=0 ode_ok=1 dae_ok=1`.
   - `calendar_bench --self-check --events 2000`: `calendar_bench_self_check=PASS events=2000`; `BucketCalendar` executes `14,956` comparisons vs `49,749` for `BinaryHeap` (`resizes=6`, `stale_skips=449`, `ops_per_s=7,280,049`).

2. **Python PDES, Calendar & Parallel Runtime Tests**:
   ```text
   OMP_NUM_THREADS=1 python3 -m unittest tests.test_verif_calendars_pdes tests.test_parallel_runtime -v
   -> Ran 17 tests in 0.416s -- OK (0 failures, 0 skipped)
   ```
   Confirmed new Pass-3 regression coverage:
   - `test_time_warp_preserves_causality_for_same_time_lower_priority_self_emission` (`ok`)
   - `test_topology_derived_worker_counts_and_git_source_provenance` (`ok`)
   - `test_all_four_cpp20_kernels_compile_and_pass_self_checks` (`ok`, including `gruppen_qss34 --n 17` power-of-2 DST-I and `calendar_bench --workload uniform --events 4000` BucketCalendar resize check)

3. **Findings Closure & Gate Reports Check**:
   - `docs/quality/grand_revision/findings_db.csv`: `D_total: 12`, `D_non_verified: 0`.
   - `docs/quality/grand_revision/gates/`: `fast=PASS`, `laboratory=PASS`, `numerical=PASS`, `publication=PASS`, `scientific=PASS` (`extended_research=SKIPPED_EXTENDED` as policy).

---

## 2. Pass-3 Verification Details (`M7-D-P2-001..002`, `PR#100-5`, `PR#101-3,4`)

| Scope Item | Status | Verified Implementation & Evidence |
| :--- | :--- | :--- |
| **`M7-D-P2-001` (`calendar_bench.cpp` `BucketCalendar`)** | **VERIFIED** | `argesim_benchmarks/kernels/calendar_bench.cpp:659-1030` adds `slot_count_`, `rebalance_overflow()` (sliding window using 95th-percentile span), `maybe_rebalance_dense_bucket()` (shrinking `width_` when `candidate_w < 0.25 * width_` and bucket exceeds `max(256, live_/4)`), and `maybe_compact()` tombstone compaction (`slot_count_ > max(128, 2*live_ + 64)`). `BucketCalendar` comparison count on self-check drops from ~95% binary-heap spill to `14,956` (`3.33x` fewer than `BinaryHeap`). |
| **`M7-D-P2-001` (`gruppen_qss34.cpp` `FastDst1`)** | **VERIFIED** | `argesim_benchmarks/kernels/gruppen_qss34.cpp:18-260` replaces the $O(N^3)$ dense DST-I matmul with `FastDst1`: exact radix-2 FFT when `2*(m+1)` is a power of 2 (pairing two real rows per complex FFT) and Bluestein chirp-z $O(N \log N)$ convolution for arbitrary `m`, achieving $O(N^2 \log N)$ per 2D Poisson solve with `max_poisson_res ~ 3.9e-15` and `0` AoS/SoA discrepancy on both `n=13` (non-pow2) and `n=17` (pow2 `M=16`). |
| **`M7-D-P2-001` (`perf_scaling.py` `--profile extended`)** | **VERIFIED** | `argesim_benchmarks/experiments/perf_scaling.py:94-111,241-265,678-690,765-774` compiles `gruppen_qss34` alongside `cavity_d2q9` & `calendar_bench`, adds `--profile extended` (supporting `--mode` alias), wires `run_lbm_sweep` (`lbm_sweep_sizes=[65, 256, 512]`, `steps=50`) and `run_gruppen_qss_aos_vs_soa` (`n=65, order=3`), and stays decoupled from fast CI smoke runs. |
| **`M7-D-P2-002` (`ch22:379` real test paths)** | **VERIFIED** | `book/canonical/band2/ch22_speicher_parallel_performance.tex:379` replaces the stale filename `tests/test_parallel_scaling.py` with the actual verified modules: `tests/test_labs_contract.py [ScalingAndTopologyTests]`, `tests/test_parallel_runtime.py`, `tests/test_performance.py`, and `tests/test_verif_calendars_pdes.py`. |
| **`PR#100-5` (`TimeWarpPdesEngine` causal `OrderPath`)** | **VERIFIED** | `nsa_devs/pdes.py:60-80,426-650,750-873` introduces `OrderPath` / `OrderKey = (HyperTime, OrderPath)` and `_next_order_path()`, cutting off parent path elements `< item` at equal `HyperTime` so a handler self-emitting at the same `HyperTime` with numerically lower priority executes cleanly without self-rollback loops. Verified across `earliest_lvt`, `round_robin`, and `seeded_random` and both `aggressive`/`lazy` modes (`test_time_warp_preserves_causality_for_same_time_lower_priority_self_emission`). |
| **`PR#101-3,4` (`select_scaling_worker_counts` & `_git_source_metadata`)** | **VERIFIED** | `argesim_benchmarks/experiments/perf_scaling.py:138-184,542-551,705-748` derives worker tiers dynamically from `HostTopology` (`{1, 2 if physical_cores>=4, physical_cores, logical_cpus}`) and records `git_commit`, `source_dirty`, and `dirty_paths` across `argesim_benchmarks`, `nsa_devs`, and `pyproject.toml` into `report["source_provenance"]` and the traceability manifest (`test_topology_derived_worker_counts_and_git_source_provenance` passes). |

---

## 3. Final Closure & HPC Score Trajectory (Pass 1 -> Pass 2 -> Pass 3)

- **Reviewer D Finding Closure**: `M7-D-001` through `M7-D-010` (`10` findings) + `M7-D-P2-001` through `M7-D-P2-002` (`2` findings) = **12/12 `verified`, 0 `open`**.

| Dimension | Pass 1 | Pass 2 | Pass 3 (Final) | Summary of Pass-3 Closure |
| :--- | :---: | :---: | :---: | :--- |
| **Scaling Law & Topology Rigor** | 6.0 / 10 | 9.0 / 10 | **9.5 / 10** | Weak-scaling `negative_speedup`, median repeats, dynamic `select_scaling_worker_counts`, dirty-tree provenance tracking, and accurate Band II/III doc links (`ch22:379`). |
| **Discrete-Event & PDES Correctness / Complexity** | 6.0 / 10 | 9.0 / 10 | **9.8 / 10** | Superdense `until` cap + `None` infinity clocks, `O(1)` Time Warp cancellation + Case-3 deferral + causal `OrderPath`, and sliding-window/compacted Python AND C++20 `BucketCalendar`. |
| **Memory Layout, C++20 Kernels & Numerical Fidelity** | 6.0 / 10 | 8.0 / 10 | **9.3 / 10** | Correct `cavity_d2q9.cpp` AoS/SoA attribution, `O(N^2 log N)` `FastDst1` (radix-2 + Bluestein) in `gruppen_qss34.cpp`, and `--profile extended` `n=512` LBM + `gruppen_qss34 --bench`. |
| **Traceability, Book Sync & Legacy Completeness** | 5.0 / 10 | 9.5 / 10 | **9.6 / 10** | Full sync with `m3_perf_scaling_study.json`, `350k`-tick `2x4` MPI halo, EPYC CPU-3 perturbation, `qss3` `accepted_steps=0`, PR #96 Hermite blending, and all 5 blocking gates `PASS`. |
| **Overall HPC & Performance Engineering** | **5.8 / 10** | **8.9 / 10** | **9.6 / 10** | **PASS (Signed off for M7 release on `06a3f49`).** |
