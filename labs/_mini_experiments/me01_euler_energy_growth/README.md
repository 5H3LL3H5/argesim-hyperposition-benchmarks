# Mini-Experiment `me01_euler_energy_growth`: Kunstlicher Energiezuwachs beim expliziten Euler-Verfahren

- **Band / Kapitel**: Band I, Kapitel I.5 (`book/canonical/band1/ch05_ode_explizit.tex`), Leitbeispiel `LB-01`
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende sollen mathematisch herleiten und numerisch beobachten, warum das explizite Euler-Verfahren bei einem ungedaempften harmonischen Schwinger in jedem Zeitschritt systematisch Energie erzeugt, waehrend strukturerhaltende Integratoren (Velocity-Verlet und implizite Mittelpunktsregel) das Phasenraumvolumen bzw. die Energie bewahren.

## 2. Mathematisches Modell (Mathematical Model)
Betrachtet wird der ungedaempfte Feder-Masse-Schwinger (`LB-01`):
- Differentialgleichung zweiter Ordnung: `m * q''(t) + k * q(t) = 0`
- Zustandsraumform: `q'(t) = v(t)`, `v'(t) = -(k/m) * q(t)`
- Parameter: `m = 2.0 kg`, `k = 8.0 N/m`, Eigenfrequenz `omega_0 = sqrt(k/m) = 2.0 rad/s`
- Anfangswerte: `q(0) = 0.25 m`, `v(0) = 0.0 m/s`
- Mechanische Gesamtenergie: `E(q, v) = 0.5 * k * q^2 + 0.5 * m * v^2 = 0.25 J`

## 3. Versuchsaufbau und Parameter (Setup)
- Integrationsintervall: `[0, 1] s`
- Binaer exakte Schrittweite: `h = 1/16 s` (`N = 16` Zeitschritte)
- Verglichene Verfahren:
  1. Expliziter Euler
  2. Symplektischer Euler
  3. Velocity-Verlet (inkl. exakter rationaler Kontrolle bei `h = 1/20 s`)
  4. Implizite Mittelpunktsregel

## 4. Ausfuehrbarer Code (Executable Code)
Das Skript `run.py` benoetigt ausschliesslich die Python-Standardbibliothek (`math`, `fractions`, `json`, `argparse`, `time`). Es berechnet alle vier Trajektorien, prueft die Energien gegen analytische und exakte rationale Referenzen und gibt ein JSON-Protokoll aus.

## 5. Erwartetes Verhalten (Expected Behavior)
- Expliziter Euler zeigt ein streng monotones Anwachsen von `E_n` auf `E_16 = 0.25 * (65/64)^16 = 0.32040378 J` (+28.16 %).
- Die implizite Mittelpunktsregel erhaelt `E_n = 0.25 J` mit Abweichung `< 1e-14 J`.
- Velocity-Verlet oszilliert beschraenkt um `0.25 J` und erhaelt die modifizierte Energie `E_mod = 0.5*k*(1 - h^2*omega_0^2/4)*q^2 + 0.5*m*v^2` exakt.

## 6. Aufgaben fuer Studierende (Tasks)
1. Zeigen Sie algebraisch durch Einsetzen in `E(q_{n+1}, v_{n+1})`, dass `E_{n+1} = (1 + omega_0^2 * h^2) * E_n` gilt.
2. Starten Sie `run.py` und lesen Sie die maximale Abweichung zur exakten geometrischen Wachstumsreihe ab.
3. Erklaeren Sie anhand des Modells, warum eine Halbierung von `h` die prozentuale Energiedrift nach `T = 1 s` ungefaehr halbiert, aber niemals auf Null reduziert.

## 7. Unabhaengige Referenz (Independent Reference)
- Geschlossene Formel fuer expliziten Euler: `E_n = E_0 * (1 + omega_0^2 * h^2)^n` (`|E_n - E_ref| < 2e-12 J`).
- Exakte rationale Kontrollrechnung fuer Velocity-Verlet bei `h = 1/20 s`: `E_1 = 15999601/64000000 J` und exakte Erhaltung der modifizierten Invariante `b * 0.5 * k * q^2 + 0.5 * m * v^2` mit `b = 1 - h^2 * omega_0^2 / 4`.
- Exakte Energieerhaltung der impliziten Mittelpunktsregel: `|E_n - 0.25| < 1e-14 J`.

## 8. Interpretation (Interpretation)
Die Verstaerkungsmatrix des expliziten Eulers besitzt die Eigenwerte `1 +/- i * omega_0 * h` mit Betrag `sqrt(1 + omega_0^2 * h^2) > 1`. Damit liegt das Stabilitaetsgebiet des expliziten Eulers vollstaendig links der imaginaeren Achse; jede rein oszillatorische Eigenmode wird kuenstlich angefacht.

## 9. Typische Fehlerquellen (Typical Errors)
- Annahme, die Konsistenzordnung 1 garantiere qualitativ korrektes Langzeitverhalten bei kleinen Schrittweiten.
- Verwechslung von numerischer Daempfung mit numerischer Anfachung (expliziter Euler facht Schwingungen an, impliziter Euler daempft sie).
- Verwendung von Fliesskomma- statt exakter Brucharithmetik bei der Ueberpruefung modifizierter Invarianten auf `O(1e-16)`-Niveau.

## 10. Loesungshinweise (Solution Guidance)
Beim Einsetzen von `q_{n+1} = q_n + h*v_n` und `v_{n+1} = v_n - h*omega_0^2*q_n` in `0.5*k*q_{n+1}^2 + 0.5*m*v_{n+1}^2` heben sich die gemischten Terme `+k*h*q_n*v_n` und `-m*h*omega_0^2*q_n*v_n` wegen `k = m*omega_0^2` gegenseitig auf, sodass exakt `(1 + omega_0^2*h^2)*E_n` verbleibt.
