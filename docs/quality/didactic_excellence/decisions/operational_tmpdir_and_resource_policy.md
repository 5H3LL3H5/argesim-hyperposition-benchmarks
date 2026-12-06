# Binding Operational Policy: Disk-Backed TMPDIR and Resource Backpressure

- **Status**: `ACTIVE_BINDING`
- **Mission**: ARGESIM v11.0 (M8-M14)
- **Effective Date (UTC)**: `2026-12-04`
- **Applies To**: All orchestrators, subagents, `agy` headless dispatches, Python workflows (`W01`--`W10`), test runners, and build/verification scripts.

---

## 1. Host Filesystem Telemetry & Rationale

Empirical host verification (`findmnt /tmp` and `df -h /home/lstenzel/.cache`) shows:

- `/tmp` is mounted on RAM-backed `tmpfs` (`size=3996028k` / ~`3.81 GiB`), sharing physical memory with process heaps and page cache. Writing large build intermediates, PDF renders, test caches, or Python temp artifacts to `/tmp` directly reduces `MemAvailable` and risks pushing `resource_controller.py` into `ORANGE`/`RED` or triggering host OOM kills.
- `/home/lstenzel/.cache` resides on disk-backed `/dev/sda2` (`915G` total, `167G` available), providing ample persistent storage without consuming RAM.

---

## 2. Mandatory Disk-Backed `TMPDIR` Rule

1. **Canonical Base Directory**: `/home/lstenzel/.cache/argesim-tmp` (outside the git repository tree).
2. **Per-Worker / Per-Task Isolation**:
   - Create an isolated task directory with owner-only permissions before invoking commands:
     `mkdir -p -m 0700 /home/lstenzel/.cache/argesim-tmp/<run_id>/<worker_or_task>`
3. **Environment Propagation**:
   - Export and pass `TMPDIR`, `TMP`, and `TEMP` pointing to the disk-backed task directory for every shell command, Python script, `agy` worker, and subprocess call.
   - For `pytest`, explicitly pass `--basetemp=/home/lstenzel/.cache/argesim-tmp/<run_id>/<worker_or_task>/pytest`.
   - In Python `tempfile` callers and subprocess wrappers (`tools/review_workflows/common.py` / `resource_controller.py`), propagate `TMPDIR`, `TMP`, and `TEMP` into child environments whenever configured or defaulted to disk-backed storage, and never hardcode `/tmp` for heavy scratch outputs.
4. **Pre-Flight Capacity & Mount Checks**:
   - Verify `/tmp` filesystem type (`findmnt /tmp`) and disk headroom (`df -h /home/lstenzel/.cache`) before heavy tasks or multi-step runs.
   - Clean up ephemeral worker scratch subdirectories when a task completes.

---

## 3. `/tmp` `tmpfs` Telemetry & Conservative `>= 120 s` Hysteresis

1. **Telemetry Integration (`WP-M10-AGY-01`)**:
   - `tools/review_workflows/resource_controller.py` SHALL expose `/tmp` `tmpfs` usage telemetry, `/home/lstenzel/.cache` disk capacity telemetry, and persistent hysteresis timestamps across CLI/process restarts.
   - `tests/test_resource_controller.py` SHALL cover persistent hysteresis, `/tmp` `tmpfs` + disk capacity telemetry, and `TMPDIR`/`TMP`/`TEMP` subprocess propagation.
2. **Conservative Admission & Hysteresis**:
   - **Immediate Downgrade**: Any degradation in `MemAvailable`, PSI memory/IO pressure, active swap thrashing, or `oom_kill_delta` downgrades `effective_state` immediately without waiting, while draining existing active slots gracefully.
   - **Upward Recovery Hysteresis (`>= 120 s`)**: Upward transitions (`RED -> ORANGE -> YELLOW -> GREEN`) require continuous observation of a strictly safer `raw_state` for at least `120.0` seconds and advance by at most `+1` tier per evaluation cycle.
   - **Heavy-Task Deferral Gate**: While `max_heavy_tasks == 0` (`YELLOW`, `ORANGE`, or `RED`), heavy operations (Docker XeLaTeX PDF rebuilds, full `unittest discover`, multi-page `pdftoppm` batches) MUST remain deferred and explicitly tracked as open gates in `progress.json` and `findings_db_v11.json`.
