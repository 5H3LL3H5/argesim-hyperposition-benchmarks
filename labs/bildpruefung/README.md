# Lab: `bildpruefung` -- Figure Atlas & Quantitative Plot Verification Laboratory

- **Book Section(s)**: `I.1-III.12, Appendix B`
- **Optional Dependencies**: `matplotlib, pymupdf`
- **Field Archives (`Feldpakete.json`)**: `Transfer_und_Vergleichsfelder.zip`

## Mathematical & Algorithmic Summary

Verifies all 100 numbered textbook figures, phase portraits, Dolan-More performance profiles, C05/C09/C12/C19R/C21/CP2 curve data, and SHA-256 consistency between numerical measurements and printed vector figures.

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
cd labs/bildpruefung
python3 evaluate.py
```
