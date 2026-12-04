# Lab: `qss_pruefung` -- QSS1-4, LIQSS, eLIQSS, CheQSS & Contact Replay Audit Laboratory

- **Book Section(s)**: `II.7, II.8, III.2, III.3`
- **Optional Dependencies**: `matplotlib`
- **Field Archives (`Feldpakete.json`)**: `none`

## Mathematical & Algorithmic Summary

Audits 1,513 QSS/RK23 configurations across baseline, extension, and selection suites, verifying contact root-bracketing and replay checksums.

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
cd labs/qss_pruefung
python3 evaluate.py
```
