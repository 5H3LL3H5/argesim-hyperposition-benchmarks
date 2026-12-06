# Mini-Experiment `me06_dae_constraint_drift`: Zwangsbedingungs-Drift bei DAEs und RATTLE

- **Band / Kapitel**: Band I, Kapitel I.8 (`ch08_dae_zwangsbedingungen.tex`) & Band II, Kapitel II.4 (`ch14_dae_solver_zwangsbedingungen.tex`), Leitbeispiel `LB-04`
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende erleben den Unterschied zwischen differentieller Indexreduktion (Index 3 -> Index 1) ohne Projektion, Baumgarte-Stabilisierung und dem strukturerhaltenden RATTLE-Verfahren beim mechanischen Pendel in kartesischen Koordinaten.

## 2. Mathematisches Modell (Mathematical Model)
Ebenes mathematisches Pendel (`LB-04`) der Laenge `L = 1.0 m` in kartesischen Koordinaten `q = (x, y)`, `v = (vx, vy)`:
- Positionale Zwangsbedingung: `Phi(q) = 0.5 * (x^2 + y^2 - L^2) = 0`
- Versteckte Geschwindigkeitsbedingung: `q . v = x*vx + y*vy = 0`
- Bewegungsgleichung (Index 3): `q'' = -lambda * q + (0, -g)`

## 3. Versuchsaufbau und Parameter (Setup)
1. **Reversibilitaets- und Kreis-Referenz (`g = 0`)**: Start `q_0 = (1, 0)`, `v_0 = (0, 0.5)`, `64` Vorwaertsschritte und `64` Rueckwaertsschritte mit `h = 1/64 s` per `rattle_circle_step`.
2. **Schwerpendel (`g = 9.81 m/s^2`)**: Start `q_0 = (1, 0)`, `v_0 = (0, 0)`, `T = 4.0 s`, Schrittweite `h = 0.02 s` (`200` Schritte) im Vergleich:
   - Unprojizierte Index-1-ODE (Heun / RK2 auf Index-1-Beschleunigung)
   - Baumgarte-Stabilisierung (`alpha = 10`, `beta = 10`)
   - Symplektisches RATTLE-Verfahren

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert die skalare quadratische Lagrange-Multiplikator-Aufloesung fuer `rattle_circle_step` sowie Index-1- und Baumgarte-Integratoren in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- Beim `g = 0`-Test haelt RATTLE `| ||q|| - 1 | < 5e-12` und `|q . v| < 5e-12` in jedem Schritt und kehrt nach `64` Vorwaerts- plus `64` Rueckwaertsschritten bis auf `< 2e-10` zum exakten Startzustand `(1, 0, 0, 0.5)` zurueck.
- Beim Schwerpendel driftet die unprojizierte Index-1-Integration auf `| ||q|| - 1 | > 1e-2` ab, waehrend RATTLE exakt auf dem Einheitskreis bleibt und beschraenkte Energie ohne saekulare Drift zeigt.

## 6. Aufgaben fuer Studierende (Tasks)
1. Pruefen Sie durch zweimaliges Ableiten von `Phi(q) = 0`, wie die Index-1-Formel fuer `lambda` entsteht.
2. Erklaeren Sie, warum die Baumgarte-Korrektur zwar die Drift begrenzt, aber keine exakte Energieerhaltung liefert.
3. Messen Sie die Drift der Index-1-Integration fuer `h = 0.04 s` vs. `h = 0.02 s`.

## 7. Unabhaengige Referenz (Independent Reference)
- Analytische Kreis-Mannigfaltigkeit `||q|| = 1` und Tangentialitaet `q . v = 0` (Toleranz `< 5e-12`).
- Exakte Zeitreversibilitaet `||state_end - state_0||_inf < 2e-10` bei `g = 0`.
- Gesamtenergie `E(q, v) = 0.5*||v||^2 + g*y` beim Schwerpendel (`|E - E_0| < 5e-4` fuer RATTLE).

## 8. Interpretation (Interpretation)
Eine abdifferenzierte Index-1-Gleichung ueberwacht nur noch `Phi'' = 0`, nicht aber `Phi = 0` oder `Phi' = 0`. Diskrete Zwangsbedingungen im RATTLE-Verfahren schliessen die Mannigfaltigkeit direkt im diskreten Zeitschritt und bewahren Symplektizitaet sowie Zeitumkehrbarkeit.

## 9. Typische Fehlerquellen (Typical Errors)
- Annahme, dass `RK4` auf der Index-1-Gleichung das Driftproblem dauerhaft loest (Drift wird kleiner, waechst ueber lange Zeit aber dennoch quadratisch in `t` an).
- Vergessen des zweiten RATTLE-Schritts (Lagrange-Projektion der Geschwindigkeit auf den neuen Tangentialraum).
- Falsches Vorzeichen bei der Quadratgleichung fuer `lambda_q` im SHAKE-Schritt.

## 10. Loesungshinweise (Solution Guidance)
Setzt man `q_{n+1} = q_tilde - 0.5 * h^2 * lambda_q * q_n` in `||q_{n+1}||^2 = 1` ein, entsteht eine quadratische Gleichung `a * lam^2 + b * lam + c = 0` mit `a = 0.25*h^4*||q_n||^2`, `b = -h^2*(q_tilde . q_n)`, `c = ||q_tilde||^2 - 1`. Man waehlt die physikalische Wurzel nahe `0`, naemlich `(-b - sqrt(b^2 - 4*a*c)) / (2*a)` bzw. stabilisiert `2*c / (-b + sqrt(b^2 - 4*a*c))`.
