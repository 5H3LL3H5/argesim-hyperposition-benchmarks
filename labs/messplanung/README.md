# Lab: `messplanung` -- Experimental Measurement Planning & HyperTime Scheduling Laboratory

- **Book Section(s)**: `II.6, III.1, III.4`
- **Optional Dependencies**: `matplotlib`
- **Field Archives (`Feldpakete.json`)**: `none`

## Mathematical & Algorithmic Summary

Designs measurement schedules, C19R grid/band plans, and parallel DES/DEVS reproducibility checks using canonical argesim_benchmarks and nsa_devs.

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
cd labs/messplanung
python3 evaluate.py
```
