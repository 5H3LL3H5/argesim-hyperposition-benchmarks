# Lab: `cp_dynamik` -- CP1/B & CP2/2 Dynamical Transform-Kernel Laboratory

- **Book Section(s)**: `III.6, III.8`
- **Optional Dependencies**: `matplotlib`
- **Field Archives (`Feldpakete.json`)**: `CP_Dynamikfelder.zip`

## Mathematical & Algorithmic Summary

Compares 7 integral-transform kernel readouts (Fourier, Laplace, Wavelet, Hankel, 1D Radon, Wavelet-Laplace, Fourier-Mellin) with POD and RBF/Volterra models on CP1/B predator-prey trajectories and CP2/2 piecewise-constant lid drives.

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
cd labs/cp_dynamik
python3 evaluate.py
```
