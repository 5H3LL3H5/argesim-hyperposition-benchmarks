# Quality Gate Report: `fast`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T09:03:00Z`
- **Git Commit**: `06a3f49e9d1fa309b4848409906c5200b8d34ee9`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`0.85` GiB available)
- **Total Duration**: `18.891s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `compileall` | `PASS` | `0` | 1.014 |  |
| `ruff_check` | `PASS` | `0` | 0.066 |  |
| `check_ascii` | `PASS` | `0` | 2.746 |  |
| `merge_revision_state_check` | `PASS` | `0` | 0.138 |  |
| `build_studienbuch_check` | `PASS` | `0` | 3.005 |  |
| `fast_core_unit_tests` | `PASS` | `0` | 4.742 |  |
| `fast_smoke_benchmarks` | `PASS` | `0` | 7.179 |  |
