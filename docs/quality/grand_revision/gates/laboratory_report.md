# Quality Gate Report: `laboratory`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T09:03:42Z`
- **Git Commit**: `06a3f49e9d1fa309b4848409906c5200b8d34ee9`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`0.82` GiB available)
- **Total Duration**: `57.413s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `field_archives_verify` | `PASS` | `0` | 1.572 |  |
| `lab_unittest_suite` | `PASS` | `0` | 38.291 |  |
| `lab_sha256sums_verify` | `PASS` | `0` | 0.403 | Verified 733 SHA256SUMS entries across 20 labs |
| `lab_evaluate_bildpruefung` | `PASS` | `0` | 0.349 |  |
| `lab_evaluate_codano` | `PASS` | `0` | 0.117 |  |
| `lab_evaluate_core_bachelor` | `PASS` | `0` | 0.898 |  |
| `lab_evaluate_cp2_feldlabor` | `PASS` | `0` | 0.215 |  |
| `lab_evaluate_cp2_genauigkeit` | `PASS` | `0` | 0.257 |  |
| `lab_evaluate_cp2_operatoren` | `PASS` | `0` | 2.808 |  |
| `lab_evaluate_cp_dynamik` | `PASS` | `0` | 0.228 |  |
| `lab_evaluate_fno_benchmarks` | `PASS` | `0` | 0.185 |  |
| `lab_evaluate_fno_transfer` | `PASS` | `0` | 0.189 |  |
| `lab_evaluate_kavitaet_kleingitter` | `PASS` | `0` | 0.249 |  |
| `lab_evaluate_kavitaet_verlauf` | `PASS` | `0` | 2.162 |  |
| `lab_evaluate_kavitaet_vollgitter` | `PASS` | `0` | 3.497 |  |
| `lab_evaluate_messplanung` | `PASS` | `0` | 0.117 |  |
| `lab_evaluate_modaloperator` | `PASS` | `0` | 1.509 |  |
| `lab_evaluate_operator_vergleich` | `PASS` | `0` | 0.196 |  |
| `lab_evaluate_pdes_partitionierung` | `PASS` | `0` | 2.677 |  |
| `lab_evaluate_physik_residual` | `PASS` | `0` | 0.905 |  |
| `lab_evaluate_qss_pruefung` | `PASS` | `0` | 0.132 |  |
| `lab_evaluate_revisionspruefung` | `PASS` | `0` | 0.194 |  |
| `lab_evaluate_transferatlas` | `PASS` | `0` | 0.246 |  |
