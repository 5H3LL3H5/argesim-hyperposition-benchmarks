# Quality Gate Report: `fast`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-03T23:55:30Z`
- **Git Commit**: `f5a546d82f9696a572936ae5c60b70c142601371`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`1.21` GiB available)
- **Total Duration**: `20.394s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `compileall` | `PASS` | `0` | 0.491 |  |
| `ruff_check` | `PASS` | `0` | 0.031 |  |
| `check_ascii` | `PASS` | `0` | 0.914 |  |
| `merge_revision_state_check` | `PASS` | `0` | 0.142 |  |
| `build_studienbuch_check` | `PASS` | `0` | 3.875 |  |
| `fast_core_unit_tests` | `PASS` | `0` | 5.658 |  |
| `fast_smoke_benchmarks` | `PASS` | `0` | 9.282 |  |
