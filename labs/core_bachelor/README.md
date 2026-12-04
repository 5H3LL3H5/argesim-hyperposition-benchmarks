# Lab: `core_bachelor` -- Core Bachelor Computational Laboratory (Chapters 1-18 Examples & Contracts)

- **Book Section(s)**: `I.1-I.10, II.1-II.5`
- **Optional Dependencies**: `none (NumPy/stdlib)`
- **Field Archives (`Feldpakete.json`)**: `none`

## Mathematical & Algorithmic Summary

Covers core ODE initial-value problems, RK4 step-size error budgets, adaptive DP5(4), implicit Radau IIA and BDF, DAE pendulum constraints, Brent root-bracketing and hybrid saltation events, method-of-lines PDEs, QSS/DEVS quantization, and pure-Python D2Q9 LBM verification.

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
cd labs/core_bachelor
python3 evaluate.py
```
