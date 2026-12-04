# Quality Gate Report: `laboratory`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T09:56:44Z`
- **Git Commit**: `eb7bc09e320fe1a8267b977d82759c3e4cb18c31`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`0.64` GiB available)
- **Total Duration**: `70.653s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `field_archives_verify` | `PASS` | `0` | 2.656 |  |
| `lab_unittest_suite` | `PASS` | `0` | 44.466 |  |
| `lab_sha256sums_verify` | `PASS` | `0` | 0.597 | Verified 733 SHA256SUMS entries across 20 labs |
| `lab_evaluate_bildpruefung` | `PASS` | `0` | 0.580 |  |
| `lab_evaluate_codano` | `PASS` | `0` | 0.127 |  |
| `lab_evaluate_core_bachelor` | `PASS` | `0` | 1.189 |  |
| `lab_evaluate_cp2_feldlabor` | `PASS` | `0` | 0.259 |  |
| `lab_evaluate_cp2_genauigkeit` | `PASS` | `0` | 0.302 |  |
| `lab_evaluate_cp2_operatoren` | `PASS` | `0` | 3.721 |  |
| `lab_evaluate_cp_dynamik` | `PASS` | `0` | 0.432 |  |
| `lab_evaluate_fno_benchmarks` | `PASS` | `0` | 0.227 |  |
| `lab_evaluate_fno_transfer` | `PASS` | `0` | 0.217 |  |
| `lab_evaluate_kavitaet_kleingitter` | `PASS` | `0` | 0.234 |  |
| `lab_evaluate_kavitaet_verlauf` | `PASS` | `0` | 2.995 |  |
| `lab_evaluate_kavitaet_vollgitter` | `PASS` | `0` | 4.398 |  |
| `lab_evaluate_messplanung` | `PASS` | `0` | 0.124 |  |
| `lab_evaluate_modaloperator` | `PASS` | `0` | 2.075 |  |
| `lab_evaluate_operator_vergleich` | `PASS` | `0` | 0.322 |  |
| `lab_evaluate_pdes_partitionierung` | `PASS` | `0` | 3.452 |  |
| `lab_evaluate_physik_residual` | `PASS` | `0` | 1.522 |  |
| `lab_evaluate_qss_pruefung` | `PASS` | `0` | 0.180 |  |
| `lab_evaluate_revisionspruefung` | `PASS` | `0` | 0.253 |  |
| `lab_evaluate_transferatlas` | `PASS` | `0` | 0.314 |  |
