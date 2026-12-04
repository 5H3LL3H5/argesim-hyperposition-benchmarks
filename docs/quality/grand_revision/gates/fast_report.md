# Quality Gate Report: `fast`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T00:22:04Z`
- **Git Commit**: `c9776b0c0af3fffd7c00c222fd8b783c210517ae`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`1.61` GiB available)
- **Total Duration**: `14.469s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `compileall` | `PASS` | `0` | 0.281 |  |
| `ruff_check` | `PASS` | `0` | 0.036 |  |
| `check_ascii` | `PASS` | `0` | 1.864 |  |
| `merge_revision_state_check` | `PASS` | `0` | 0.123 |  |
| `build_studienbuch_check` | `PASS` | `0` | 1.650 |  |
| `fast_core_unit_tests` | `PASS` | `0` | 3.897 |  |
| `fast_smoke_benchmarks` | `PASS` | `0` | 6.618 |  |
