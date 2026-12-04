# Lab: `modaloperator` -- Modal, Generator & Strang-Split Physics-Structured Operator Laboratory

- **Book Section(s)**: `III.8, III.9`
- **Optional Dependencies**: `torch, neuralop`
- **Field Archives (`Feldpakete.json`)**: `none`

## Mathematical & Algorithmic Summary

Compares Modal24, Strang-R24, and Generator3 physics-structured operators against FNO, UNO, and CoDA-NO on 2-field PDEs under OOD modes and noise.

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
cd labs/modaloperator
python3 evaluate.py
```
