# Quality Gate Report: `publication`

- **Status**: `FAIL` (exit code `1`)
- **Timestamp (UTC)**: `2026-12-04T02:31:58Z`
- **Git Commit**: `f4139bb533e8abfcc1867a006e5fe1bbf2ca3e71`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`1.35` GiB available)
- **Total Duration**: `940.630s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `verify_published_pdf_docker` | `PASS` | `0` | 2.685 |  |
| `canonical_book_build` | `FAIL` | `1` | 300.100 | Timed out after 300s |
| `pdf_visual_text_check_ARGESIM_Band_I_Grundlagen` | `PASS` | `0` | 100.423 |  |
| `pdf_visual_text_check_ARGESIM_Band_II_Solvertechnik` | `PASS` | `0` | 137.523 |  |
| `pdf_visual_text_check_ARGESIM_Band_III_Anwendungen` | `PASS` | `0` | 159.790 |  |
| `pdf_visual_text_check_ARGESIM_SOLVER_STUDY` | `FAIL` | `1` | 240.104 | Timed out after 240s |
