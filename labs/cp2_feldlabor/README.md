# Lab: `cp2_feldlabor` -- CP2 Field Laboratory (Swinging Rope & D2Q9 Lid-Driven Cavity)

- **Book Section(s)**: `III.5, III.8`
- **Optional Dependencies**: `none (NumPy/stdlib)`
- **Field Archives (`Feldpakete.json`)**: `none`

## Mathematical & Algorithmic Summary

NumPy-only verification of FNO and Newmark predictions against exact d'Alembert rope waves (65 and 501 nodes) and 17x17 D2Q9 cavity fields.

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
cd labs/cp2_feldlabor
python3 evaluate.py
```
