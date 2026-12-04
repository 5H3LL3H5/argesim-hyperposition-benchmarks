# Lab: `kavitaet_vollgitter` -- CP2 Full-Grid (257x257, Re=1000) QSS, Group-QSS & D2Q9 Laboratory

- **Book Section(s)**: `II.7, II.8, III.5`
- **Optional Dependencies**: `matplotlib`
- **Field Archives (`Feldpakete.json`)**: `Kavitaet_Vollgitter_Felder.zip, Kavitaet_Referenz_und_Galerkinbasis.zip, Kavitaet_Operatorfelder_direkt.zip, Kavitaet_Operatorfelder_Korrektur.zip, Kavitaet_basis_direkt.zip, Kavitaet_basis_korrektur.zip`

## Mathematical & Algorithmic Summary

Full 65,025-node vorticity and 594,441-population D2Q9 comparison over 350,000 ticks against Ghia benchmarks, Galerkin ROMs, and 14 operator models.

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
cd labs/kavitaet_vollgitter
python3 evaluate.py
```
