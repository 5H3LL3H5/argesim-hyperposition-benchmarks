# Quality Gate Report: `fast`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T08:32:14Z`
- **Git Commit**: `648a37b80e2037bec4abf517888465bee2639a2a`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`0.94` GiB available)
- **Total Duration**: `17.775s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `compileall` | `PASS` | `0` | 0.943 |  |
| `ruff_check` | `PASS` | `0` | 0.208 |  |
| `check_ascii` | `PASS` | `0` | 2.244 |  |
| `merge_revision_state_check` | `PASS` | `0` | 0.155 |  |
| `build_studienbuch_check` | `PASS` | `0` | 3.155 |  |
| `fast_core_unit_tests` | `PASS` | `0` | 4.263 |  |
| `fast_smoke_benchmarks` | `PASS` | `0` | 6.805 |  |
