# Quality Gate Report: `fast`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T00:21:26Z`
- **Git Commit**: `ccbe7024daa4677dbe07bb6b1308a1bcbf90458e`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`1.69` GiB available)
- **Total Duration**: `17.866s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `compileall` | `PASS` | `0` | 1.191 |  |
| `ruff_check` | `PASS` | `0` | 0.146 |  |
| `check_ascii` | `PASS` | `0` | 2.667 |  |
| `merge_revision_state_check` | `PASS` | `0` | 0.141 |  |
| `build_studienbuch_check` | `PASS` | `0` | 2.404 |  |
| `fast_core_unit_tests` | `PASS` | `0` | 4.634 |  |
| `fast_smoke_benchmarks` | `PASS` | `0` | 6.683 |  |
