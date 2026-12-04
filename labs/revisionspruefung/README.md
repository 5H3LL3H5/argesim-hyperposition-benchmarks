# Lab: `revisionspruefung` -- Revision Audit, C05 Static Quanta, C21 DAE & Transport Consistency Lab

- **Book Section(s)**: `II.4, II.5, III.1-III.4`
- **Optional Dependencies**: `casadi, fitz, matplotlib`
- **Field Archives (`Feldpakete.json`)**: `Transfer_und_Vergleichsfelder.zip`

## Mathematical & Algorithmic Summary

Audits C05 LIQSS-BDF static quantum sweeps, C21 DAE index-1 references, C19R boundary projection bands, and 57-method Dolan-More proof-sheet checks.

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
cd labs/revisionspruefung
python3 evaluate.py
```
