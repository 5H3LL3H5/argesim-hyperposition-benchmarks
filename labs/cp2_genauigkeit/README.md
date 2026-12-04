# Lab: `cp2_genauigkeit` -- CP2 Modal & Spectral Accuracy Verification Laboratory

- **Book Section(s)**: `III.5, III.8`
- **Optional Dependencies**: `none (NumPy/stdlib)`
- **Field Archives (`Feldpakete.json`)**: `none`

## Mathematical & Algorithmic Summary

Verifies modal Fourier-cosine propagator accuracy on the 501-node string (truncation bound for mode 193), diode time-grid, and 257x257 Ghia profiles.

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
cd labs/cp2_genauigkeit
python3 evaluate.py
```
