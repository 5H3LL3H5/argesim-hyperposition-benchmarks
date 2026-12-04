# Lab: `physik_residual` -- Physics Residual, Exact Rational Goal Certification & Dual Operator Lab

- **Book Section(s)**: `III.8, III.9`
- **Optional Dependencies**: `matplotlib`
- **Field Archives (`Feldpakete.json`)**: `Transfer_und_Vergleichsfelder.zip`

## Mathematical & Algorithmic Summary

Certifies discrete elliptic residual goals via exact rational arithmetic plus dual-operator sensor error bounds on groundwater wells and cavity fields.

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
cd labs/physik_residual
python3 evaluate.py
```
