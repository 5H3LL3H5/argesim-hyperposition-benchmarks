# Quality Gate Report: `extended_research`

- **Status**: `SKIPPED_EXTENDED` (exit code `3`)
- **Timestamp (UTC)**: `2026-12-03T23:23:16Z`
- **Git Commit**: `f9b70c0ec7e8f3ba08205fbd101b3764c58caaab`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`1.74` GiB available)
- **Total Duration**: `0.000s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `extended_research_policy` | `SKIPPED_EXTENDED` | `3` | 0.000 | Non-blocking extended research gate skipped on local 2-core / 7.62 GiB host; pass --run-extended to execute bounded sweeps. |

## Deferred Extended Workloads

- cp2-qss-langlauf (full 350,000-step D2Q9 + QSS3/4 cavity run)
- large-N PDES C19R/string distributed scaling sweep
- extended Neural Operator hyperparameter & OOD grid sweep
