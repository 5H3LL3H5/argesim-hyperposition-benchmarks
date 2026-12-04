# Lab: `pdes_partitionierung` -- PDES Partitioning, Lookahead & OpenMP/MPI Cavity Scaling Laboratory

- **Book Section(s)**: `II.10, II.12, III.6`
- **Optional Dependencies**: `matplotlib`
- **Field Archives (`Feldpakete.json`)**: `none`

## Mathematical & Algorithmic Summary

Verifies C19R conservative vs optimistic Time Warp scaling, Karp-Flatt serial fraction f_e, Group-QSS3/4 prefix traces, and 257x257 D2Q9 parity.

## 11-Part Directory Layout

1. `README.md` -- Overview and run instructions
2. `model.py` -- Mathematical model specification (`LabModelSpec`)
3. `impl.cpp` + `impl.py` -- Verified implementation and checks
4. `config/` -- Deterministic parameters (`lab_config.json`)
5. `reference/` -- Analytical/published reference metadata (`Feldpakete.json` pointers)
6. `experiments/` -- Reproducible experiment scripts
7. `results/` -- Checked-in outputs and `SHA256SUMS`
8. `tests/` -- Automated unit and regression tests
9. `figures/` -- Reproducible plotting scripts
10. `evaluate.py` -- Standalone verification harness (`python3 evaluate.py`)
11. `exercises.md` -- Tiered Bachelor / Transfer / Research tasks

## Quick Verification

```bash
cd labs/pdes_partitionierung
python3 evaluate.py
```
