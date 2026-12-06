# Mini-Experiment `me16_pod_model_reduction`: Proper Orthogonal Decomposition (POD) und Galerkin-ROM

- **Band / Kapitel**: Band III, Kapitel III.10 (`ch32_modellreduktion_zustandsschaetzung.tex`), Leitbeispiel `LB-07`
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende berechnen eine POD-Basis aus Simulationsergebnissen mittels Eigenwertzerlegung der Korrelationsmatrix, verifizieren den Satz von Eckart-Young zur optimalen Unterraum-Approximation und reduzieren eine 24-dimensionale Waermeleitungs-ODE durch Galerkin-Projektion auf ein 3-Moden-ROM.

## 2. Mathematisches Modell (Mathematical Model)
1D-Waermeleitung (`LB-07`) auf `[0, 1]` (`N_x = 24` innere Punkte, `dx = 1/25`):
- Vollmodell (FOM): `du/dt = L * u` mit diskretem Dirichlet-Laplace `L in R^(24 x 24)`.
- Anfangswert: `u_0(x) = sin(pi*x) + 0.4*sin(2*pi*x) + 0.15*sin(3*pi*x)` (exakte Ueberlagerung dreier diskreter Eigenmoden!).
- Schnappschussmatrix `X in R^(24 x 20)` auf `[0, 0.2] s`.
- POD-Korrelationsmatrix: `C = X * X^T`, Eigenwerte `lambda_k = sigma_k^2`.
- Reduziertes Galerkin-Modell: `da_r/dt = (Phi_r^T * L * Phi_r) * a_r`, `a_r(0) = Phi_r^T * u_0`.

## 3. Versuchsaufbau und Parameter (Setup)
- Exakte Integration des 24D-Vollmodells (Implizite Mittelpunktsregel / Crank-Nicolson, `dt = 0.002 s`, `100` Schritte) zur Erzeugung von `20` Schnappschuessen.
- Symmetrischer Jacobi-Eigenloeser fuer `C = X * X^T` in reiner Python-Standardbibliothek.
- Auswertung von `RIC(r)` und Frobenius-Projektionsfehlern fuer `r in {1, 2, 3, 4}` sowie Zeitvergleich FOM vs. 3-Moden-Galerkin-ROM.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` enthaelt FOM-Integrator, Jacobi-Eigenloeser, POD-Projektion, Eckart-Young-Orakel und Galerkin-ROM vollstaendig in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- Die POD-Eigenwerte zeigen exakt drei signifikante Energietraeger (`lambda_1 > lambda_2 > lambda_3 >> 1`, `lambda_4 < 1e-10`).
- `RIC(1) < 0.96`, `RIC(3) > 0.999999`.
- Fuer jedes `r` stimmt der gemessene Projektionsfehler `||X - Phi_r Phi_r^T X||_F^2` bis auf `< 1e-10` mit der Summe der abgeschnittenen Eigenwerte `sum_{k>r} lambda_k` ueberein.
- Das 3-Moden-Galerkin-ROM reproduziert das 24D-Vollmodell ueber `[0, 0.2] s` auf `< 1e-5`.

## 6. Aufgaben fuer Studierende (Tasks)
1. Begruenden Sie, warum die lineare Waermeleitung mit 3 angeregten Anfangsmoden exakt einen 3-dimensionalen Loesungsunterraum aufspannt.
2. Erklaeren Sie die Methode der Snapshots (`X^T * X in R^(N_t x N_t)` statt `X * X^T in R^(N_x x N_x)`) fuer den Fall `N_x = 10000 >> N_t = 50`.
3. Ueberlegen Sie, welche nichtlinearen Terme (z. B. `u^2` bei Burgers) trotz kleinem `r` teure Auswertungen der Dimension `N_x` erzwingen und wie DEIM/Hyperreduktion abhilft.

## 7. Unabhaengige Referenz (Independent Reference)
- Orthonormalitaet `||Phi^T Phi - I||_F < 1e-12`.
- Satz von Eckart-Young: `| ||X - Phi_r Phi_r^T X||_F^2 - sum_{k>r} lambda_k | < 1e-10`.
- Galerkin-ROM-Fehler `||u_FOM(T) - Phi_3 a_3(T)||_inf < 1e-4`.

## 8. Interpretation (Interpretation)
POD extrahiert automatisch die energetisch dominanten Ortsmoden eines Feldes und erlaubt bei parabolischen Problemen gewaltige Dimensionsreduktionen ohne Genauigkeitsverlust. Fuer nicht-lineare oder advektionsdominierte Systeme stossen rein lineare Unterraeume dagegen an ihre Grenzen (Kolmogorov-n-Weite).

## 9. Typische Fehlerquellen (Typical Errors)
- Verwechslung von `sigma_k` und `lambda_k = sigma_k^2` im Zaehler/Nenner von `RIC(r)`!
- Aufbau von `C` ohne vorheriges Pruefen der Matrix-Symmetrie oder ohne Sortierung der Eigenwerte in absteigender Reihenfolge.
- Annahme, ein auf `[0, 0.2] s` trainiertes POD-ROM generalisiere automatisch auf beliebige andere Randbedingungen oder Anregungsfrequenzen.

## 10. Loesungshinweise (Solution Guidance)
Die Eigenwerte von `C = X X^T` sind Quadrate der Singulaerwerte `sigma_k^2` von `X`. Der relative Informationsgehalt lautet daher `RIC(r) = sum_{k=1}^r lambda_k / sum_{k=1}^{N_x} lambda_k` (mit `lambda_k`, NICHT `sqrt(lambda_k)`!).
