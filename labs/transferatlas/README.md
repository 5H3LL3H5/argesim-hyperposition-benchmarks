# Lab: `transferatlas` -- Transfer Atlas Across ARGESIM C01-C22, Dining Philosophers & Spectral Kernels

- **Book Section(s)**: `III.3, III.8, III.12`
- **Optional Dependencies**: `torch, matplotlib`
- **Field Archives (`Feldpakete.json`)**: `Transfer_und_Vergleichsfelder.zip`

## Mathematical & Algorithmic Summary

Maps transferability across the full ARGESIM catalog, C04/C10 discrete-event philosopher networks, spectral kernel capacity, and training-time budgets.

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
cd labs/transferatlas
python3 evaluate.py
```
