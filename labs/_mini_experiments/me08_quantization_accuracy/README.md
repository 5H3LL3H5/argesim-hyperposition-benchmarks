# Mini-Experiment `me08_quantization_accuracy`: Quantisierungsgenauigkeit und QSS1--QSS3-Skalierung

- **Band / Kapitel**: Band II, Kapitel II.7 (`ch17_qss_hoeherer_ordnung.tex`, Abschnitt `subsec:II_7_me08_neustart`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende untersuchen am skalaren Zerfallsmodell den Zusammenhang zwischen Quantenbreite `dQ`, konsistentem Taylor-Neustart, Bandinvarianz `|x(t) - q(t)| <= dQ`, globaler Fehlerschranke und asymptotischer Ereignisskalierung `N(dQ) ~ dQ^(-1/p)` fuer `QSS1`, `QSS2` und `QSS3`. Gleichzeitig lernen sie die Abgrenzung dieses skalaren Spezialfalls von allgemeinen gekoppelten/nichtlinearen QSS-Solvern (`argesim_benchmarks/solvers/advanced_qss.py`) sowie von steifen `LIQSS`/`eLIQSS`-Verfahren.

## 2. Mathematisches Modell (Mathematical Model)
1. **Skalarer Zerfall (Hauptbenchmark)**: `x'(t) = -a * q(t)` mit `a = 1`, `x(0) = 1.0`, exakte Loesung `y(t) = exp(-t)`.
   Am eigenen Ereignis `t_k` mit Zustand `x_k` wird das Meldepolynom `q(tau) = sum_{j=0}^{p-1} b_j tau^j` konsistent mit der neuen rechten Seite neu initialisiert: `b_0 = x_k`, `b_j = (-a / j) * b_{j-1}` (`j = 1, ..., p-1`). Damit gilt `x(tau) - q(tau) = x_k * (-a * tau)^p / p!` und `tau_* = (p! * dQ / |x_k|)^(1/p) / a`.
   Aus `|x(t) - q(t)| <= dQ` folgt fuer **alle drei Ordnungen** (`p = 1, 2, 3`) die globale obere Fehlerschranke `|x(t) - y(t)| <= dQ * (1 - exp(-a * t))` (`O(dQ)`, keine Behauptung exakter Proportionalitaet und kein `O(dQ^p)`).
2. **Integratorkette (exakter analytischer Spezialfall)**: `s'(t) = 1`, `x'(t) = s(t)`, `s(0) = 0`, `x(0) = 0` auf `[0, 1] s` (exakt `q_s(t) = t`, `q_x(t) = t^2 / 2`, Endwert `(1.0, 0.5)`). Beide Differenzpolynome verschwinden identisch -> **0 interne Quantisierungsereignisse**; die Endauswertung bei `t = T` ist kein Quantisierungsereignis und ersetzt keine allgemeine Solver-Validierung.

## 3. Versuchsaufbau und Parameter (Setup)
- **Haupt-Skalierungssweep (`T = 3.0 s`, 64-fache Quantenverfeinerung)**: `dQ in {0.01, 0.0025, 0.000625, 0.00015625}` (jeweils Viertelung) fuer `QSS1`, `QSS2` und `QSS3` mit Segment-Trace-Verifikation (`iter_qss_decay_segments`).
- **Separate `QSS1`-Kontrollpunkte (`T = 1.0 s`)**: `dQ in {0.04, 0.02}` gegen `exp(-1)` und `dQ * (1 - exp(-1))`.
- **Integratorkette (`T = 1.0 s`, `dQ = 0.05`)**: `QSS3` auf `s' = 1, x' = s` mit `0` internen Ereignissen und getrennter Endauswertung.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert die konsistente skalare Taylor-Neustartvariante fuer `QSS1`--`QSS3` ueber den Segment-Generator `iter_qss_decay_segments(...)` (in reiner Python-Standardbibliothek), prueft explizit Stetigkeit, RHS-Konsistenz, Termausloeschung, Bandinvarianz, Schwellen-Restfehler, globale Fehlerschranke und lehnt ungueltige Parameter, fehlenden Zeitfortschritt (`ArithmeticError`) sowie Budgeterschoepfung (`RuntimeError`) hart ab.

## 5. Erwartetes Verhalten (Expected Behavior)
- **Separate `QSS1`-Kontrollpunkte (`T = 1.0 s`):**
  - `dQ = 0.04`: `16` interne Ereignisse, `|e(1)| = 1.256e-2 <= 2.528e-2`.
  - `dQ = 0.02`: `31` interne Ereignisse, `|e(1)| = 6.322e-3 <= 1.264e-2`.
- **Haupt-Sweep (`T = 3.0 s`, `a = 1`, `x(0) = 1`):**
  - `dQ = 0.01`: `N = (95, 11, 5)`, `|e(3)| = (4.585e-3, 2.916e-3, 2.173e-3)`
  - `dQ = 0.0025`: `N = (380, 22, 8)`, `|e(3)| = (1.178e-3, 7.521e-4, 6.120e-4)`
  - `dQ = 0.000625`: `N = (1520, 44, 12)`, `|e(3)| = (2.967e-4, 1.921e-4, 1.343e-4)`
  - `dQ = 0.00015625`: `N = (6081, 88, 19)`, `|e(3)| = (7.422e-5, 4.864e-5, 3.640e-5)`
- **64-fache Quantenverfeinerung (`dQ = 0.01 -> 0.00015625`):**
  - `QSS1`: Quotient `64.0105` (Exponent `1.00004` vs. Theorie `1`)
  - `QSS2`: Quotient `8.0000` (Exponent `0.50000` vs. Theorie `1/2`)
  - `QSS3`: Quotient `3.8000` (Exponent `0.32100` vs. Theorie `1/3`)
- **Schwellenrest & Integratorkette:** Maximaler interner Schwellenrest `< 2e-14` (gemessen `~1.02e-16`). Auf `s' = 1, x' = s` erzielt `QSS3` exakt `(1.0, 0.5)` mit **0 internen Ereignissen** (getrennte Endauswertung).

## 6. Aufgaben fuer Studierende (Tasks)
1. Pruefen Sie am `T = 3`-Sweep (Faktor `64`) die gemessenen Quotienten `N(0.00015625) / N(0.01)` und Exponenten `log(Quotient) / log(64)` gegen die Theorie `1`, `1/2`, `1/3` (sowie den asymptotischen Vorfaktor `p * (1 - exp(-T/p)) / (p!)^(1/p)`).
2. Verifizieren Sie fuer alle drei Ordnungen die obere Fehlerschranke `|e(t)| <= dQ * (1 - exp(-t))` und begruenden Sie, warum die Ereigniszahl weder Laufzeitmessung noch Speedup ist.
3. Rechnen Sie das QSS2-Gegenbeispiel (`dQ = 0.01`) mit veralteter Steigung aus dem vorigen Segment nach (`|r_alt(h_2^alt)| = 0.0084737525` statt `0.01`) und erklaeren Sie, warum identische Ereigniszahlen allein keinen korrekten Taylor-Neustart beweisen.
4. Begruenden Sie, warum `s' = 1, x' = s` bei `QSS3` genau `0` interne Quantisierungsereignisse besitzt und keinen Ersatz fuer Tests allgemeiner gekoppelter/nichtlinearer QSS-Solver darstellt.

## 7. Unabhaengige Referenz (Independent Reference)
- Analytische Loesung `exp(-t)` und globale obere Fehlerschranke `dQ * (1 - exp(-t))` fuer `p = 1, 2, 3`.
- Asymptotischer Skalierungssatz `N(dQ) * dQ^(1/p) -> p * (1 - exp(-T/p)) / (p!)^(1/p)` bei 64-facher Quantenverfeinerung (`64`, `8`, `4`).
- Exakter analytischer Spezialfall `(s(1), x(1)) = (1.0, 0.5)` mit `0` internen Ereignissen fuer `s' = 1, x' = s`.
- Unabhaengige Segment-Oracle-Testsuite `tests/test_me08_qss_invariants.py`.

## 8. Interpretation (Interpretation)
Waehrend klassische Zeitschrittverfahren die Ordnung `p` im Zeitschritt `h^p` erhoehen, bleibt der globale Fehler bei QSS durch die Quantisierungsbreite `dQ` nach oben beschraenkt (`|e(t)| <= dQ * (1 - exp(-a * t))`, also `O(dQ)`). Hoehere QSS-Ordnung verlaengert stattdessen die lokale Segmentdauer wie `dQ^(1/p)` und reduziert damit die Anzahl interner Quantisierungsereignisse deutlich. Fuer allgemeine gekoppelte oder nichtlineare Systeme muss jedoch die frueheste positive Wurzel des vollstaendigen Differenzpolynoms bestimmt werden (`advanced_qss.py`).

## 9. Typische Fehlerquellen (Typical Errors)
- Verwechslung der globalen Fehlerschranke `O(dQ)` mit einem vermeintlichen Fehler `O(dQ^p)` oder exakter Proportionalitaet.
- Uebernahme der alten Segmentableitungen nach einem eigenen Ereignis statt konsistentem Neustart mit der neuen rechten Seite (fuehrt bei QSS2 zu `0.00847` statt `0.01` und bei QSS3 zu `37 %` Bandueberschreitung, obwohl die Ereigniszahlen unveraendert bleiben).
- Zaehlung der terminalen Auswertung bei `t = T` als internes Quantisierungsereignis oder stille Rueckgabe einer Teiltrajektorie bei Budgeterschoepfung.
- Gleichsetzung des skalaren Zerfallscodes oder der exakten Integratorkette mit einem allgemeinen Solver-Nachweis.

## 10. Loesungshinweise (Solution Guidance)
Fuer `x' = -a * q` liefert Koeffizientenvergleich `c_0 = b_0 = x_k` und `c_{j+1} = -a * b_j / (j+1)`. Setzt man rekursiv `b_j = -a * b_{j-1} / j` (`j = 1, ..., p-1`), so gilt `b_j = c_j = x_k * (-a)^j / j!` fuer alle `j < p`; saemtliche niederen Terme in `x(tau) - q(tau)` heben sich exakt auf, sodass allein das Monom `x_k * (-a * tau)^p / p!` verbleibt und die geschlossene Formel `tau_* = (p! * dQ / |x_k|)^(1/p) / a` streng gueltig ist.
