# Lab: `bildpruefung` -- Figure Atlas & Quantitative Plot Verification Laboratory

- **Book Section(s)**: `I.1-III.12, Appendix B`
- **Optional Dependencies**: `matplotlib, pymupdf`
- **Field Archives (`Feldpakete.json`)**: `Transfer_und_Vergleichsfelder.zip`

## Mathematical & Algorithmic Summary

The historical atlas covers the 100 numbered figures of the v9.22 print edition. The lab includes phase portraits, Dolan-More performance profiles, C05/C09/C12/C19R/C21/CP2 curve data and SHA-256 checks. A separate repository test checks the 127 figure captions in the combined v12.0 PDF.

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

See [the edition-specific instructions](experiments/README.md) for the required PDFs and commands. The quick check below runs the lab tests independently of the book PDF.

## Quick Verification

```bash
cd labs/bildpruefung
python3 evaluate.py
```
