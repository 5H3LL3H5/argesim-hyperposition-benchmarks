# Mini-Experiment `me08_quantization_accuracy`: Quantisierungsgenauigkeit und QSS1--QSS3-Skalierung

- **Band / Kapitel**: Band II, Kapitel II.7 (`ch17_qss_hoeherer_ordnung.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende untersuchen systematisch den Zusammenhang zwischen Quantenbreite `dQ`, globalem Integrationsfehler und Ereignisanzahl `N_events` bei `QSS1`, `QSS2` und `QSS3` und erkennen die charakteristische `dQ^(-1/k)`-Ereignisskalierung.

## 2. Mathematisches Modell (Mathematical Model)
1. **Skalierungsbenchmark**: `x'(t) = -x(t)`, `x(0) = 1.0`, `T = 1.0 s`, exakte Loesung `x(1) = exp(-1)`.
   Analytische QSS1-Fehlerschranke: `|x_QSS1(1) - exp(-1)| <= dQ * (1 - exp(-1))`.
2. **Exaktes Polynomsystem**: `s'(t) = 1`, `x'(t) = s(t)`, `s(0) = 0`, `x(0) = 0`, `T = 1.0 s`, exakte Loesung `(s(1), x(1)) = (1.0, 0.5)`.

## 3. Versuchsaufbau und Parameter (Setup)
- Sweep ueber Quanten `dQ in {0.04, 0.02, 0.01, 0.0025}` fuer `QSS1`, `QSS2` und `QSS3` (bis `T = 1.0 s`).
- Ausfuehrung von `QSS3` auf dem Polynomsystem `s' = 1, x' = s` mit `dQ = 0.05`.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert die Taylor-Polynom-Koeffizienten von `QSS1`, `QSS2` und `QSS3` geschlossen fuer das lineare Testproblem sowie fuer die gekoppelte Integratorkette in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- `QSS1` bei `dQ = 0.04` und `0.02` liefert Endpunktfehler `~ 0.012563` bzw. `~ 0.006322` (beide unter `dQ*(1 - exp(-1))`).
- Bei einer Reduktion von `dQ = 0.04` auf `dQ = 0.0025` (Faktor `16` kleineres Quantum) steigt die Ereignisanzahl:
  - `QSS1`: um ca. Faktor `16` (`dQ^-1`)
  - `QSS2`: um ca. Faktor `4` (`dQ^-1/2`)
  - `QSS3`: um ca. Faktor `2.52` (`16^(1/3)`)
- Auf `s' = 1, x' = s` erzielt `QSS3` exaktes `(1.0, 0.5)` mit `< 1e-12` Fehler.

## 6. Aufgaben fuer Studierende (Tasks)
1. Ueberpruefen Sie das Ereignisverhaeltnis `N(0.0025) / N(0.04)` fuer alle drei Ordnungen anhand von `16^1`, `16^(1/2)` und `16^(1/3)`.
2. Bestimmen Sie das Verhaeltnis `|e_QSS1(1)| / dQ`: Warum bleibt es unter `1 - exp(-1) ~ 0.6321`?
3. Zeigen Sie, weshalb der globale Fehler bei allen drei Verfahren proportional zu `dQ` ist (`O(dQ)`), nicht zu `dQ^k`.

## 7. Unabhaengige Referenz (Independent Reference)
- `exp(-1)` sowie die theoretische globale QSS1-Fehlerschranke `dQ * (1 - exp(-1))`.
- Theoretische Skalierungsverhaeltnisse bei `16`-facher Quantenverfeinerung: `~16` (`QSS1`), `~4` (`QSS2`), `~2.52` (`QSS3`).
- Exakte Quadratur `(1.0, 0.5)` fuer `s'=1, x'=s`.

## 8. Interpretation (Interpretation)
Waehrend klassische Zeitdiskretisierer die Ordnung `p` im Zeitschritt `h^p` erhoehen, bleibt der Fehler von QSS immer durch die Quantisierungsbreite `dQ` gesteuert (`|q - x| <= dQ`). Hoehere QSS-Ordnung vergroessert stattdessen die durchschnittliche Lebensdauer jedes Quantenpolynoms und senkt so die Ereigniszahl drastisch.

## 9. Typische Fehlerquellen (Typical Errors)
- Irrglaube, `QSS3` haette einen globalen Fehler `O(dQ^3)` (falsch: der Fehler ist `O(dQ)`, die Schrittweite waechst wie `dQ^(1/3)`).
- Auslassen der Initialisierung der hoeheren Ableitungen `x'', x'''` beim Ereignisstart.
- Verwechslung eines speziellen Polynomtests (`s'=1, x'=s`) mit einem allgemeinen Konvergenzbeweis.

## 10. Loesungshinweise (Solution Guidance)
Bei `x' = -q` gilt sukzessives Differenzieren: `x_1 = -q_0`, `x_2 = -q_1`, `x_3 = -q_2`. Da bei jedem internen Update die Koeffizienten von `q` auf die aktuellen Koeffizienten von `x` bis zum Grad `k-1` gesetzt werden, verbleibt fuer den Fehler `x(tau) - q(tau)` exakt nur der hoechste Term `x_k * tau^k / k!`.
