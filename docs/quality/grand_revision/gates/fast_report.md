# Quality Gate Report: `fast`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-03T23:27:00Z`
- **Git Commit**: `da6e0d7f81fa3b070327ece0365cf7fea605d723`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`1.65` GiB available)
- **Total Duration**: `15.642s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `compileall` | `PASS` | `0` | 0.265 |  |
| `ruff_check` | `PASS` | `0` | 0.028 |  |
| `check_ascii` | `PASS` | `0` | 0.770 |  |
| `merge_revision_state_check` | `PASS` | `0` | 0.123 |  |
| `build_studienbuch_check` | `PASS` | `0` | 3.811 |  |
| `fast_core_unit_tests` | `PASS` | `0` | 3.958 |  |
| `fast_smoke_benchmarks` | `PASS` | `0` | 6.685 |  |
