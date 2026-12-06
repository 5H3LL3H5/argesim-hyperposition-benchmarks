# Mini-Experiment `me14_fourier_spectral_truncation`: Fourier-Transformation, Spektralabschneidung, Gibbs und Aliasing

- **Band / Kapitel**: Band III, Kapitel III.7--III.8 (`ch29_sciml_grundlagen_c18.tex`, `ch30_neural_operators.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende ueberpruefen die Parseval-Energieerhaltung der DFT, vergleichen exponentielle Spektralkonvergenz auf glatten Funktionen mit dem persistenten Gibbs-Ueberschwinger an Spruengen und beobachten diskretes Aliasing unterhalb der Nyquist-Rate.

## 2. Mathematisches Modell (Mathematical Model)
Diskrete Fourier-Transformation auf `N` aequidistanten Punkten `x_j = 2*pi*j / N`:
- `f_hat[k] = sum_{j=0}^{N-1} f[j] * exp(-2*pi*i*j*k / N)`
- Testfunktionen auf `N = 64`:
  1. Glatt periodisch: `f_smooth(x) = exp(cos(x))` (`C^infty`)
  2. Sprungfunktion: `f_step(x) = +1` fuer `x in [0, pi)`, `-1` fuer `x in [pi, 2*pi)` (Sprunghoehe `2`)
- Aliasing-Test auf `N = 32`: `g(x) = cos(20 * x)` (Nyquist-Grenze `k_nyq = 16`, Alias bei `k = 12`).

## 3. Versuchsaufbau und Parameter (Setup)
- Spektrale Bandbreitenabschneidung `|k| <= K` fuer `K in {4, 8, 16, 24}` (symmetrische DFT-Moden `k <= K` und `k >= N - K`).
- Auswertung von `L2`- und `L_inf`-Fehlern, Parseval-Residuum und maximalem Aliasing-Peak.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert DFT, inverse DFT und Modenabschneidung direkt mit `cmath` in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- Parseval-Residuum `< 1e-12`.
- `f_smooth`: `L_inf`-Fehler faellt von `K = 4` ueber `K = 8` auf `< 1e-10` bei `K = 16` (exponentielle Konvergenz).
- `f_step`: Obwohl der `L2`-Fehler mit `K` abnimmt, bleibt `L_inf`-Ueberschwinger `> 0.16` (ca. `8.95 %` der Sprunghoehe `2`) fuer jedes getestete `K` bestehen.
- Aliasing: `cos(20 * x)` auf `N = 32` erzeugt alle Energie exakt bei den Moden `k = 12` und `k = 20 = 32 - 12` (`|f_hat[12]| = N/2 = 16`).

## 6. Aufgaben fuer Studierende (Tasks)
1. Begruenden Sie, warum die Abschneidung auf `k_max = 12..16` in Fourier Neural Operators fuer Diffusionsfelder ausreicht, aber bei Stosswellen versagt.
2. Ueberpruefen Sie das Verhaeltnis `err(K=8) / err(K=16)` bei `f_smooth` und bei `f_step`.
3. Zeigen Sie analytisch, wie man Aliasing bei nichtlinearen Produkten (z. B. `u^2` in Burgers-Gleichung) mittels 3/2-Padding verhindert.

## 7. Unabhaengige Referenz (Independent Reference)
- Parseval-Gleichung `sum |f_j|^2 = (1/N) * sum |f_hat_k|^2` (`< 1e-12`).
- Exakte Alias-Identitaet `cos(20*x_j) == cos(12*x_j)` auf `N = 32`.
- Exponentielle Konvergenz `< 1e-10` bei `K = 16` fuer `exp(cos(x))` vs. persistenter Gibbs-Ueberschwinger `> 0.15` bei `f_step`.

## 8. Interpretation (Interpretation)
Die Guete einer Niedrigmoden-Approximation haengt direkt von der Regularitaet der Loesung ab: `C^infty`-Funktionen komprimieren sich in wenigen Fourier-Moden, waehrend Spruenge ein breites `O(1/k)`-Spektrum erzeugen.

## 9. Typische Fehlerquellen (Typical Errors)
- Unsymmetrisches Abschneiden der negativen Frequenzen `N - K .. N - 1`, wodurch die Ruecktransformation komplexe Imaginaeranteile behaelt!
- Vergessen der `1/N`-Normierung in der Parseval-Summe.
- Falsche Auswertung von Unstetigkeiten genau auf Sprungpunkten `x_j = 0, pi`.

## 10. Loesungshinweise (Solution Guidance)
Fuer reellwertige Signale gilt konjugierte Symmetrie `f_hat[N - k] = conj(f_hat[k])`. Ein Tiefpassfilter bis Bandbreite `K` muss daher genau `k in {0..K} union {N-K..N-1}` behalten, damit `IDFT` exakt reellwertig bleibt.
