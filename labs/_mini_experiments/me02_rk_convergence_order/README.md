# Mini-Experiment `me02_rk_convergence_order`: Konvergenzordnung von Runge-Kutta-Verfahren

- **Band / Kapitel**: Band I, Kapitel I.5--I.6 (`book/canonical/band1/ch05_ode_explizit.tex`, `ch06_rk_adaptiv.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende messen durch systematische Schrittweitenhalbierung die globale Konvergenzordnung `p` von explizitem Euler (`p=1`), Heun (`p=2`) und klassischem RK4 (`p=4`) sowohl an einer linearen als auch an einer nichtlinearen Differentialgleichung und erkennen experimentell, wie ein Fehler in den Butcher-Gewichten zum sofortigen Ordnungsabfall fuehrt.

## 2. Mathematisches Modell (Mathematical Model)
1. Lineares Zerfallsmodell: `y'(t) = -y(t)`, `y(0) = 1.0`, `T = 1.0`, exakte Loesung `y(1) = exp(-1)`.
2. Nichtlineares Riccati-Testmodell: `y'(t) = -y(t)^2`, `y(0) = 1.0`, `T = 1.0`, exakte Loesung `y(1) = 1 / (1 + T) = 0.5`.

## 3. Versuchsaufbau und Parameter (Setup)
- Schrittweiten: `h = 0.20, 0.10, 0.05, 0.025` (exakte Teilung von `T = 1.0`).
- Verfahren:
  - Expliziter Euler (`1` Stufe, Ordnung `1`)
  - Heun-Verfahren (`2` Stufen, Ordnung `2`)
  - Klassisches RK4 (`4` Stufen, Gewichte `(1/6, 2/6, 2/6, 1/6)`, Ordnung `4`)
  - Fehlgewichtetes RK4-Negativbeispiel (Ordnungsabfall auf `p = 1`)

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert alle vier Integratoren in reiner Python-Standardbibliothek, berechnet die Fehlerverhaeltnisse sowie die beobachtete Konvergenzordnung `p_obs = log2(|e(2h)| / |e(h)|)` und validiert alle Schranken.

## 5. Erwartetes Verhalten (Expected Behavior)
- Euler (`h=0.10 -> 0.05`): Fehlerverhaeltnis ca. `2.044`, beobachtete Ordnung `p_obs ~ 1.03`.
- Heun (`h=0.10 -> 0.05`): Fehlerverhaeltnis ca. `4.08`, beobachtete Ordnung `p_obs ~ 2.03`.
- RK4 (`h=0.20 -> 0.10`): Fehlerverhaeltnis ca. `17.396`, beobachtete Ordnung `p_obs ~ 4.12`, absoluter Fehler bei `h=0.10` unter `4e-7`.
- Fehlgewichtetes RK4 faellt trotz vier Stufen auf `p_obs ~ 1.0`.

## 6. Aufgaben fuer Studierende (Tasks)
1. Ueberpruefen Sie anhand der Ausgabe von `run.py`, wie viele Auswertungen `f(t, y)` Euler bei `h = 0.001` gegenueber RK4 bei `h = 0.10` fuer vergleichbare Genauigkeit benoetigt.
2. Erklaeren Sie, warum ein nichtlineares Testproblem (`y' = -y^2`) zusaetzlich zur linearen Testgleichung fuer den Ordnungsnachweis notwendig ist.
3. Identifizieren Sie am negativen Kontrollfall, welche Ordnungsbedingung verletzt wurde.

## 7. Unabhaengige Referenz (Independent Reference)
- Analytisch `exp(-1)` und `0.5` aus Trennung der Veraenderlichen.
- Erwartete Verhaeltnisse: `[1.9, 2.2]` fuer Euler (`0.10 -> 0.05`), `[3.8, 4.25]` fuer Heun, `[14.0, 19.0]` fuer RK4 (`0.20 -> 0.10`) mit Feingitterfehler `< 4e-7`.

## 8. Interpretation (Interpretation)
Ordnung 4 bedeutet, dass eine Halbierung der Schrittweite den globalen Fehler um den Faktor `2^4 = 16` verringert. Fuer glatte, nicht-steife Systeme ist RK4 daher um Groessenordnungen effizienter als Euler oder Heun.

## 9. Typische Fehlerquellen (Typical Errors)
- Verwechslung von `O(h^(p+1))` (lokaler Abschneidefehler pro Schritt) mit `O(h^p)` (globaler Fehler am Endzeitpunkt).
- Zu kleine Schrittweiten fuer RK4 (`h = 1e-4`), bei denen der Gleitkomma-Rundungsfehler den Diskretisierungsfehler ueberdeckt.
- Falsche Schrittanzahl, wenn `T / h` nicht exakt ganzzahlig ist (`round` vs `int`).

## 10. Loesungshinweise (Solution Guidance)
Die globale Fehlerschranke ergibt sich durch Summation ueber `N = T/h` Schritte: `N * C * h^(p+1) = (T * C) * h^p`. Auf der nichtlinearen Gleichung `y' = -y^2` prueft man zugleich die nichtlinearen Ordnungsbedingungen (wie `sum(b_i * c_i^2) = 1/3`), die bei rein linearen Problemen degenerieren koennen.
