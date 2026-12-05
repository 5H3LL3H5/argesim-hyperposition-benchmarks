# Mini-Experiment `me18_mpc_receding_horizon`: MPC-Praediktion, KKT-Optimalitaet und Receding Horizon

- **Band / Kapitel**: Band III, Kapitel III.11 (`ch33_mpc_kranregelung_c13.tex`), Leitbeispiel `LB-05`
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende ueberpruefen die exakte Zero-Order-Hold-(ZOH)-Diskretisierung eines Doppelintegrators, loesen ein beschraenktes Finite-Horizon-MPC-Problem gegen ein geschlossenes KKT-Orakel (inklusive aktivem Lagrange-Multiplikator) und erproben die geschlossene Stabilisierung nach dem Receding-Horizon-Prinzip.

## 2. Mathematisches Modell (Mathematical Model)
- Kontinuierlicher Doppelintegrator: `x'(t) = [[0, 1], [0, 0]] * x + [[0], [1]] * u`
- ZOH-Abtastzeit `h = 0.5 s`: `A_d = [[1, 0.5], [0, 1]]`, `B_d = [0.125, 0.5]^T`
- Kostenfunktion (Horizont `N_p = 2`):
  `J(u_0, u_1) = 0.5 * (x_1^T Q x_1 + x_2^T P x_2 + R * (u_0^2 + u_1^2))`
  mit `Q = P = diag(10, 1)`, `R = 0.1`, `x_0 = [-1, 0]^T`, `u_prev = 0`.
- Beschraenkungen: `|u_k| <= 1.5`, `|u_0 - u_prev| <= 1.0`, `|u_1 - u_0| <= 1.0`.

## 3. Versuchsaufbau und Parameter (Setup)
1. **ZOH-Konsistenztest**: Vergleich eines Vollschritts `h = 0.5 s` gegen zwei Halbschritte `h = 0.25 s` bei konstantem Eingang `u = 1.0`.
2. **Beschraenktes 2-Variablen-QP vs. KKT-Orakel & geclippte Fallback-Loesung**: Konvexes QP via dualem Projektions- / Active-Set-Verfahren.
3. **Geschlossener Regelkreis (`20` Schritte)**: Wiederholtes Loesen des Horizont-2-QPs, Anwenden von nur `u_0^*` und Fortschreiben von `u_prev = u_0^*`.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert ZOH-Exponentialreihe, analytische QP-Matrizen, Active-Set-QP-Loeser, KKT-Residuenpruefung und Receding-Horizon-Schleife in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- ZOH-Diskretisierung trifft `A_d, B_d` und die Zweischritt-Komposition bis auf `< 1e-12`.
- Der QP-Loeser liefert `(u_0^*, u_1^*) = (1.0, 85/81) ~ (1.0, 1.0493827)` mit KKT-Stationaritaetsresiduum `< 1e-11` und positivem aktivem Rate-Multiplikator `mu_0 = 26999/12960 ~ 2.08325617`.
- Die naiv abgeschnittene unbeschraenkte Loesung weicht deutlich vom echten Optimum ab und verursacht hoehere Kosten (oder verletzt die Kopplungsrate).
- Im 20-Schritt-Receding-Horizon-Regelkreis sinkt `||x_20||` unter `1e-3`, waehrend `|u_k| <= 1.5` und `|du_k| <= 1.0` strikt eingehalten werden.

## 6. Aufgaben fuer Studierende (Tasks)
1. Rechnen Sie das unbeschraenkte Optimum `(u_0^unconstr, u_1^unconstr)` aus `H u + g = 0` aus und vergleichen Sie `u_1^unconstr` nach Clipping auf `u_0 = 1` mit `85/81`.
2. Ueberpruefen Sie die KKT-Bedingung `nabla J(u*) + mu_0 * [1, 0]^T = 0` mit `mu_0 = 26999 / 12960`.
3. Testen Sie im geschlossenen Regelkreis, was bei Verkuerzung auf Horizont `N_p = 1` oder Verkleinerung von `R` passiert.

## 7. Unabhaengige Referenz (Independent Reference)
- Geschlossene ZOH-Matrix `exp([[A, B], [0, 0]] * h)` (`< 1e-12`).
- Exaktes rationales KKT-Orakel `(u_0^*, u_1^*) = (1, 85/81)`, `mu_0 = 26999/12960` (`< 1e-10`).
- Verifizierte Ueberlegenheit gegenueber geclipptem unbeschraenkten Loeser und geschlossene Stabilitaet `||x_20|| < 1e-3`.

## 8. Interpretation (Interpretation)
Die Stellratenbegrenzung `u_0 <= 1` koppelt die Entscheidungen ueber den gesamten Praediktionshorizont: Da `u_0` gedeckelt ist, nutzt MPC `u_1 = 85/81 > 1` gezielt zum Gegensteuern aus. Genau diese Vorausschau fehlt jedem unbeschraenkten Regler mit nachtraeglichem Saettigungs-Clipping.

## 9. Typische Fehlerquellen (Typical Errors)
- Vergessen der Halbierung `0.5` in `J(u)` bei der KKT-Multiplikator-Skalierung (ergibt Faktor `2` bei `mu_0`).
- Nachtraegliches Clipping der gesamten unbeschraenkten Sequenz statt konvexer Optimierung ueber den gesamten Zulaessigkeitsbereich.
- Anwenden aller geplanten `u_k` im Open-Loop statt nur `u_0` im Receding-Horizon-Feedback.

## 10. Loesungshinweise (Solution Guidance)
Bei nur `2` Entscheidungsvariablen und linearen Box-/Ratenungleichungen bildet das System ein strikt konvexes QP (`H` symmetrisch positiv definit wegen `R > 0`). Prueft man die moeglichen aktiven Mengen (keine aktiv; `u_0 = 1` aktiv; usw.) direkt auf KKT-Zulaessigkeit (`mu >= 0` und alle Ungleichungen erfuellt), ist das globale Optimum durch KKT eindeutig zertifiziert.
