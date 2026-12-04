# Lab: `fno_transfer` -- Cross-Benchmark Operator Transfer & Hybrid Event Laboratory

- **Book Section(s)**: `III.8, III.9`
- **Optional Dependencies**: `matplotlib`
- **Field Archives (`Feldpakete.json`)**: `Transfer_und_Vergleichsfelder.zip`

## Mathematical & Algorithmic Summary

Tests Fourier-layer and linear operator transfer across C05, C07, C09, C13, C15, and CP1 including hybrid event crossing sensitivity.

## 11-Part Directory Layout

1. `README.md` -- Overview and run instructions
2. `model.py` -- Mathematical model specification (`LabModelSpec`)
3. `impl.py` -- Verified implementation and checks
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
cd labs/fno_transfer
python3 evaluate.py
```
