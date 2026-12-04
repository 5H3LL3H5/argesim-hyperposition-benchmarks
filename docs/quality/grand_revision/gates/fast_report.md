# Quality Gate Report: `fast`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T01:17:06Z`
- **Git Commit**: `c31c76ce1152bb13bb27671dd2ee2b278dbe738f`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`1.46` GiB available)
- **Total Duration**: `23.612s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `compileall` | `PASS` | `0` | 1.917 |  |
| `ruff_check` | `PASS` | `0` | 0.044 |  |
| `check_ascii` | `PASS` | `0` | 2.582 |  |
| `merge_revision_state_check` | `PASS` | `0` | 0.157 |  |
| `build_studienbuch_check` | `PASS` | `0` | 4.062 |  |
| `fast_core_unit_tests` | `PASS` | `0` | 5.678 |  |
| `fast_smoke_benchmarks` | `PASS` | `0` | 9.171 |  |
