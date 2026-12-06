# Mini-Experiment `me04_stiffness`: Steifheit, getrennte Zeitskalen und L-Stabilitaet

- **Band / Kapitel**: Band I, Kapitel I.7 (`ch07_stabilitaet_steifheit_implizit.tex`) & Band II, Kapitel II.3 (`ch13_implizit_jacobi_linear.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende erkennen Steifheit als Diskrepanz zwischen Stabilitaets- und Genauigkeitsanforderung in Systemen mit weit auseinanderliegenden Eigenwerten und vergleichen explizite, A-stabile (Trapezregel) und L-stabile (impliziter Euler, 2-stufiges Radau IIA) Verfahren.

## 2. Mathematisches Modell (Mathematical Model)
Lineares 2-Zustands-System `y'(t) = A * y(t)` auf `[0, 1] s`:
- Systemmatrix: `A = [[-1000, 999], [1, -2]]`
- Anfangswert: `y(0) = [1.0, 0.0]^T`
- Exakte Eigenwerte: `tr(A) = -1002`, `det(A) = 1001`, Diskriminante `501^2 - 1001 = 250000 = 500^2`, also exakt `lambda_1 = -1001.0`, `lambda_2 = -1.0`!
- Steifheitsverhaeltnis: `|lambda_1| / |lambda_2| = 1001`.

## 3. Versuchsaufbau und Parameter (Setup)
- Expliziter Euler mit `h = 0.0025 s` (`400` Schritte, knapp ueber `h_max = 2/1001 ~ 0.001998 s`).
- Expliziter Euler mit `h = 0.0015 s` (`667` bzw. `1000` Schritte bei `h = 0.001 s`).
- Impliziter Euler mit `h = 0.05 s` (`20` Schritte).
- Trapezregel (`Crank-Nicolson`, A-stabil, `R(-inf) = -1`) mit `h = 0.05 s`.
- 2-stufiges Radau IIA (Ordnung `3`, L-stabil, `R(-inf) = 0`) mit `h = 0.05 s` (`20` Schritte).

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` loest die impliziten linearen Systeme exakt ueber `2x2`/`4x4`-Elimination in reiner Python-Standardbibliothek und vergleicht alle Trajektorien gegen die geschlossene Eigenvektorloesung.

## 5. Erwartetes Verhalten (Expected Behavior)
- Expliziter Euler bei `h = 0.0025 s` explodiert auf `|y(1)| > 1e10`, obwohl `exp(-1001 * t)` bereits bei `t = 0.01 s` unter `1e-4` abgeklungen ist.
- Impliziter Euler bleibt bei `h = 0.05 s` stabil (`Fehler < 2e-2`).
- Die Trapezregel bei `h = 0.05 s` behaelt in der schnellen Mode wegen `z_1 = -50.05` einen Faktor `R = (1 - 25.025)/(1 + 25.025) = -0.923`, was zu nachklingenden Vorzeichenwechseln in der schnellen Komponente fuehrt.
- 2-stufiges Radau IIA liefert in nur `20` Schritten einen Endpunktfehler `< 1e-5` ohne jedes Nachschwingen.

## 6. Aufgaben fuer Studierende (Tasks)
1. Ueberpruefen Sie die exakten Eigenwerte `lambda_1 = -1001` und `lambda_2 = -1` und bestimmen Sie die zugehoerigen Eigenvektoren.
2. Vergleichen Sie den ersten Schritt `y(h)` bei `h = 0.05 s` fuer Trapezregel und Radau IIA: Wie stark daempfen beide Verfahren die schnelle Eigenmode?
3. Erhoehen Sie im Gedankenexperiment die Steifheit auf `-10^6`: Warum waechst der Aufwand expliziter Verfahren linear mit der Steifheit, waehrend Radau IIA bei `20` Schritten bleibt?

## 7. Unabhaengige Referenz (Independent Reference)
Exakte geschlossene Eigenvektorloesung:
- Zu `lambda_2 = -1`: `v_2 = [1, 1]^T`
- Zu `lambda_1 = -1001`: `v_1 = [999, -1]^T`
- Anfangsbedingung `[1, 0]^T = (1/1000) * v_2 + (1/1000) * v_1`
- Exakt: `y_1(t) = (1/1000)*exp(-t) + (999/1000)*exp(-1001*t)`, `y_2(t) = (1/1000)*exp(-t) - (1/1000)*exp(-1001*t)`.

## 8. Interpretation (Interpretation)
Obwohl nach `t = 0.01 s` die schnelle Mode `exp(-1001 t)` praktisch Null ist und die Trajektorie rein durch `exp(-t)` bestimmt wird, zwingt die schnelle Eigenmode jeden expliziten Integrator dauerhaft unter `h < 0.002 s`. L-stabile implizite Verfahren vermeiden dieses Korsett vollstaendig.

## 9. Typische Fehlerquellen (Typical Errors)
- Annahme, nach Abklingen der Transiente koenne man beim expliziten Euler auf `h = 0.05 s` hochschalten (Rundungsfehler regen sofort `v_1` wieder an).
- Gleichsetzung von A-Stabilitaet (Trapezregel) mit Daempfung steifer Moden (`|R(-inf)| = 1` bei Trapezregel!).
- Verwechslung von Steifheit mit schlechter Konditionierung des Anfangswertproblems selbst (hier ist die exakte Loesung voellig glatt!).

## 10. Loesungshinweise (Solution Guidance)
Die exakte Eigenzerlegung `A v_2 = -v_2` (`-1000 + 999 = -1`, `1 - 2 = -1`) und `A v_1 = -1001 v_1` (`-1000*999 - 999 = -1001*999`, `999 + 2 = 1001`) laesst sich per Hand nachrechnen und dient als exaktes Orakel.
