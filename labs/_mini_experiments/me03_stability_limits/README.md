# Mini-Experiment `me03_stability_limits`: Stabilitaetsgrenzen expliziter und impliziter Integratoren

- **Band / Kapitel**: Band I, Kapitel I.7 (`book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende erarbeiten den Zusammenhang zwischen den Eigenwerten `lambda` der Systemmatrix, der komplexen Stabilitaetszahl `z = h * lambda` und der Verstaerkungsfunktion `R(z)`. Sie beobachten den scharfen Uebergang von gedampfter Stabilitaet zu alternierender Instabilitaet an der Grenze `|R(z)| = 1`.

## 2. Mathematisches Modell (Mathematical Model)
Dahlquist-Testgleichung:
- `y'(t) = lambda * y(t)`, `y(0) = 1.0`
- Reeller Zerfall: `lambda = -10.0 s^-1` (exakt: `y(t) = exp(-10 t) > 0` monoton fallend)
- Oszillatorischer Test: `lambda = 2i` (exakt: `|y(t)| = 1`)

## 3. Versuchsaufbau und Parameter (Setup)
- Sweep ueber Schrittweiten `h in {0.08, 0.15, 0.20, 0.21, 0.25, 0.30}` fuer jeweils `N = 40` Schritte.
- Verglichene Verfahren: Expliziter Euler, klassisches RK4, impliziter Euler.
- Zusatzpruefung auf der imaginaeren Achse (`z = i * 0.5`).

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` berechnet fuer jede Schrittweite alle drei Zeitintegrationsverfahren sowie die exakten Polynom-/Rationalwerte `R(z)^N` und kontrolliert Stabilitaets- und Instabilitaetsgrenzen automatisiert.

## 5. Erwartetes Verhalten (Expected Behavior)
- **Expliziter Euler (`lambda = -10`)**:
  - `h = 0.08` (`z = -0.8`): monoton fallend (`R = +0.2`).
  - `h = 0.15` (`z = -1.5`): stabil, aber alternierend (`R = -0.5`).
  - `h = 0.20` (`z = -2.0`): Grenzfall `|y_n| = 1` mit Vorzeichenwechsel (`R = -1.0`).
  - `h = 0.21` (`z = -2.1`): exponentielle Explosion (`|R| = 1.1`, `|y_40| = 45.26`).
- **RK4 (`lambda = -10`)**:
  - `h = 0.25` (`z = -2.5`): noch stabil (`|R| ~ 0.654 < 1`).
  - `h = 0.30` (`z = -3.0`): instabil (`|R| = 1.375 > 1`, `|y_40| > 3.3e5`).
- **Impliziter Euler**: `|R(z)| < 1` fuer alle `h > 0` (A-stabil und L-stabil).

## 6. Aufgaben fuer Studierende (Tasks)
1. Bestimmen Sie per Bisektion die exakte reelle Stabilitaetsgrenze `z_min` von RK4 aus `1 + z + z^2/2 + z^3/6 + z^4/24 = -1`.
2. Erklaeren Sie, warum `h = 0.15` beim expliziten Euler zwar stabil ist, aber physikalisch unmoegliche negative Konzentrationen oder Temperaturen erzeugen wuerde.
3. Pruefen Sie am imaginaeren Eigenwert `z = 0.5 i`, warum RK4 fuer schwache imaginaere Modi kurzzeitig leicht daempfend bleibt (`|R_RK4(0.5i)| < 1`), waehrend expliziter Euler sofort anwaechst.

## 7. Unabhaengige Referenz (Independent Reference)
Analytische Verstaerkungsfaktoren:
- `R_Euler(z) = 1 + z`
- `R_RK4(z) = 1 + z + z^2/2 + z^3/6 + z^4/24`
- `R_IE(z) = 1 / (1 - z)`
Die Simulationsergebnisse muessen mit `R(h*lambda)^40` bis auf `< 1e-11` uebereinstimmen.

## 8. Interpretation (Interpretation)
Stabilitaetsschranken sind harte Schwellenwerte der Schrittweite: Schon eine Ueberschreitung um `5 %` (`h = 0.21` statt `0.20`) laesst das Ergebnis exponentiell explodieren. Nur implizite Verfahren mit der gesamten linken Halbebene im Stabilitaetsgebiet (A-Stabilitaet) entkoppeln die Schrittweite von grossen negativen Eigenwerten.

## 9. Typische Fehlerquellen (Typical Errors)
- Annahme, dass `h < 2/|lambda|` auch Vorzeichentreue garantiert (dazu ist `h <= 1/|lambda|` noetig!).
- Missachtung der Stabilitaetsgrenze bei RK4 (`2.785/|lambda|`), da man sich durch die 4. Ordnung "sicher" fuehlt.
- Vernachlaessigung komplexer Eigenwerte bei der Wahl eines Verfahrens.

## 10. Loesungshinweise (Solution Guidance)
Die Stabilitaetsfunktion eines expliziten s-stufigen Verfahrens ohne Null-Auswertungen ist immer ein Polynom vom Grad `<= s`; fuer `|z| -> inf` waechst jedes nichtkonstante Polynom ueber alle Grenzen. Kein explizites Runge-Kutta-Verfahren kann daher A-stabil sein.
