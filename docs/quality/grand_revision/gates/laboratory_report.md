# Quality Gate Report: `laboratory`

- **Status**: `PASS` (exit code `0`)
- **Timestamp (UTC)**: `2026-12-04T08:32:55Z`
- **Git Commit**: `648a37b80e2037bec4abf517888465bee2639a2a`
- **Host**: `2` physical core(s), `4` logical CPU(s), `7.62` GiB RAM (`0.92` GiB available)
- **Total Duration**: `59.168s`

## Steps

| Step | Status | Exit | Duration (s) | Note |
|---|---|---:|---:|---|
| `field_archives_verify` | `PASS` | `0` | 2.146 |  |
| `lab_unittest_suite` | `PASS` | `0` | 38.863 |  |
| `lab_sha256sums_verify` | `PASS` | `0` | 0.242 | Verified 733 SHA256SUMS entries across 20 labs |
| `lab_evaluate_bildpruefung` | `PASS` | `0` | 0.356 |  |
| `lab_evaluate_codano` | `PASS` | `0` | 0.111 |  |
| `lab_evaluate_core_bachelor` | `PASS` | `0` | 0.942 |  |
| `lab_evaluate_cp2_feldlabor` | `PASS` | `0` | 0.235 |  |
| `lab_evaluate_cp2_genauigkeit` | `PASS` | `0` | 0.277 |  |
| `lab_evaluate_cp2_operatoren` | `PASS` | `0` | 3.040 |  |
| `lab_evaluate_cp_dynamik` | `PASS` | `0` | 0.351 |  |
| `lab_evaluate_fno_benchmarks` | `PASS` | `0` | 0.191 |  |
| `lab_evaluate_fno_transfer` | `PASS` | `0` | 0.186 |  |
| `lab_evaluate_kavitaet_kleingitter` | `PASS` | `0` | 0.284 |  |
| `lab_evaluate_kavitaet_verlauf` | `PASS` | `0` | 2.157 |  |
| `lab_evaluate_kavitaet_vollgitter` | `PASS` | `0` | 3.664 |  |
| `lab_evaluate_messplanung` | `PASS` | `0` | 0.137 |  |
| `lab_evaluate_modaloperator` | `PASS` | `0` | 1.588 |  |
| `lab_evaluate_operator_vergleich` | `PASS` | `0` | 0.201 |  |
| `lab_evaluate_pdes_partitionierung` | `PASS` | `0` | 2.667 |  |
| `lab_evaluate_physik_residual` | `PASS` | `0` | 0.903 |  |
| `lab_evaluate_qss_pruefung` | `PASS` | `0` | 0.158 |  |
| `lab_evaluate_revisionspruefung` | `PASS` | `0` | 0.197 |  |
| `lab_evaluate_transferatlas` | `PASS` | `0` | 0.254 |  |
