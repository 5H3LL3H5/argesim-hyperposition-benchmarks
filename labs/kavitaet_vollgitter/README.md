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

## Optionale Vertiefung: 2D- und 3D-Kavitaet

Siehe [CP2-inspirierten 3D-Pilot](experiments/vertiefung_3d/README.md) zu
Band III.5. Er vergleicht D2Q9, periodisches D3Q19 und D3Q19 mit festen
Stirnwaenden bei Re=24 auf einem groben Gitter. Er ersetzt weder
die offizielle 2D-CP2-Aufgabe noch das Vollgitter-Experiment und wird
nicht automatisch von evaluate.py gestartet. Der isolierte Pilot
benoetigt NumPy; Konfiguration, gespeicherte Felder und Nachpruefung
stehen im Unterordner. Kein automatischer Download.
Der [Vergleichsfilm (MP4)](experiments/vertiefung_3d/film/CP2-LBM-2D-3D-Vergleich.mp4)
liegt im Full-Rechenlabor und ist offline abspielbar.

## Quick Verification

```bash
cd labs/kavitaet_vollgitter
python3 evaluate.py
```
