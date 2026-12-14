# Lab: `fno_benchmarks` -- Neural Operator Benchmarks on C18 & C19R

- **Book Section(s)**: `III.4, III.7, III.8`
- **Optional Dependencies**: `matplotlib`
- **Field Archives (`Feldpakete.json`)**: `Transfer_und_Vergleichsfelder.zip`

## Mathematical & Algorithmic Summary

Evaluates FNO, linear, and projection surrogates on dimensionless C18-SYNTHETIC-v1 identification traces and C19R groundwater advection-dispersion.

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
cd labs/fno_benchmarks
python3 evaluate.py
```
