# Quality Gate Report: `fast`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T09:55:51Z`
- **Git Commit**: `eb7bc09e320fe1a8267b977d82759c3e4cb18c31`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`0.68` GiB available)
- **Total Duration**: `20.517s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `compileall` | `PASS` | `0` | 0.918 |  |
| `ruff_check` | `PASS` | `0` | 0.205 |  |
| `check_ascii` | `PASS` | `0` | 3.233 |  |
| `merge_revision_state_check` | `PASS` | `0` | 0.140 |  |
| `build_studienbuch_check` | `PASS` | `0` | 4.438 |  |
| `fast_core_unit_tests` | `PASS` | `0` | 4.538 |  |
| `fast_smoke_benchmarks` | `PASS` | `0` | 7.042 |  |
