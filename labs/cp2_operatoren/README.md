# Lab: `cp2_operatoren` -- CP2 Operator Surrogates & C++20 Reference Kernel Laboratory

- **Book Section(s)**: `III.5, III.8`
- **Optional Dependencies**: `torch, matplotlib`
- **Field Archives (`Feldpakete.json`)**: `CP2_Operatorfelder.zip`

## Mathematical & Algorithmic Summary

Evaluates hybrid operator surrogates against double-precision C++20 string (Verlet/Newmark) and D2Q9 cavity references across Reynolds sweeps.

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
cd labs/cp2_operatoren
python3 evaluate.py
```
