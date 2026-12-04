# Lab: `kavitaet_kleingitter` -- CP2 Cavity Small-Grid (9x9 & 17x17) QSS vs Classical Matrix

- **Book Section(s)**: `II.7, II.8, III.5`
- **Optional Dependencies**: `casadi, matplotlib`
- **Field Archives (`Feldpakete.json`)**: `Kavitaet_Kleingitter_Felder.zip`

## Mathematical & Algorithmic Summary

Systematic evaluation of 19 quantized-state methods and 9 classical ODE solvers plus IDAS DAE on 9x9 and 17x17 lid-driven cavity vorticity/D2Q9 systems.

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
cd labs/kavitaet_kleingitter
python3 evaluate.py
```
