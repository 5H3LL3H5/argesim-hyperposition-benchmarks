# Mini-Experiment `me17_kalman_estimation`: Beobachtbarkeit, Kalman-Filter und Kovarianzkollaps

- **Band / Kapitel**: Band III, Kapitel III.10--III.11 (`ch32_modellreduktion_zustandsschaetzung.tex`, `ch33_mpc_kranregelung_c13.tex`), Leitbeispiel `LB-01`
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py --seed 42
  ```

## 1. Lernziel (Learning Objective)
Studierende ueberpruefen die Beobachtbarkeit eines teilweise gemessenen Schwingers, verfolgen die Konvergenz der diskreten Riccati-Gleichung im Kalman-Filter bis zur Rekonstruktion der ungemessenen Geschwindigkeit und diagnostizieren Filter-Divergenz durch zu kleines Prozessrauschen `Q` mittels NEES.

## 2. Mathematisches Modell (Mathematical Model)
Diskretisierter gedaempfter Feder-Masse-Schwinger (`LB-01`):
- Parameter: `m = 2.0 kg`, `c = 1.5 Ns/m`, `k = 8.0 N/m`, Abtastzeit `h = 0.05 s`.
- Zustandsvektor: `x_k = [q_k, v_k]^T`, Modell `x_{k+1} = A_d * x_k + w_k`, `w_k ~ N(0, Q)`.
- Positionsmessung: `y_k = [1, 0] * x_k + v_k`, `v_k ~ N(0, R)` mit `R = 0.01` (`sigma_v = 0.10 m`).
- Beobachtbarkeitsmatrix: `O = [C; C * A_d]`.

## 3. Versuchsaufbau und Parameter (Setup)
- `120` Zeitschritte (`T = 6.0 s`) mit deterministischem PRNG (`--seed 42`).
- Wahrer Startzustand `x_0 = [1.0, 0.0]^T`, Filterschaetzung startet bei `x_hat_0 = [0.0, 0.0]^T`, `P_0 = diag(1.0, 1.0)`.
- Vergleich:
  1. Gut eingestellter Kalman-Filter (`Q = diag(1e-5, 1e-3)`).
  2. Ueberkonfidenter Filter (`Q_smug = 1e-12 * I`) unter geringer Steifigkeits-Fehlanpassung (`k_true = 8.8` statt `8.0`).

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` diskretisiert per RK4 exakt auf `A_d`, prueft die Beobachtbarkeit, nutzt das symmetrieerhaltende Joseph-Update fuer `P_k` und berechnet RMSE sowie den mittleren Normalized Estimation Error Squared (`NEES = e_k^T P_k^-1 e_k`).

## 5. Erwartetes Verhalten (Expected Behavior)
- `|det(O)| > 0.04` (voller Rang `2`).
- `||P_120 - P_119||_F < 1e-6` (stationaere Riccati-Kovarianz erreicht).
- `RMSE_q < 0.06` (klar besser als das rohe Messrauschen `0.10 m`), und ungemessenes `v` wird mit `RMSE_v < 0.16 m/s` rekonstruiert.
- Konsistenter NEES-Mittelwert in `[0.4, 4.5]` (theoretischer Erwartungswert `n = 2`).
- Bei `Q_smug = 1e-12 * I` und `k_true = 8.8` bricht der Kalman-Gain zusammen und der mittlere NEES explodiert ueber `25.0`.

## 6. Aufgaben fuer Studierende (Tasks)
1. Zeigen Sie, weshalb der Kalman-Gain `K_k` nach dem Einschwingen konstant wird (`K_inf`).
2. Erklaeren Sie die Bedeutung des Erwartungswerts `E[NEES] = dim(x) = 2` fuer einen statistisch konsistenten Schaetzer.
3. Variieren Sie `R` von `0.01` auf `0.25`: Wie veraendert sich die Einschwungzeit von `x_hat_0 = (0, 0)`?

## 7. Unabhaengige Referenz (Independent Reference)
- Analytischer Beobachtbarkeitsnachweis (`det(O) = A_d[0][1] > 0`).
- Konvergenz gegen den stationaeren Riccati-Fixpunkt (`||P_k - P_{k-1}||_F < 1e-6`).
- Fehlerreduktion unterhalb der Sensor-Standardabweichung `sigma_v = 0.10` und NEES-Konsistenztest.

## 8. Interpretation (Interpretation)
Ein Kalman-Filter ist nur so zuverlaessig wie seine Rauschkovarianzen `Q` und `R`: Zu kleines `Q` erzeugt Illusionen falscher Sicherheit (`P_k -> 0`), sodass reale Modellfehler nicht mehr ueber Messungen korrigiert werden koennen.

## 9. Typische Fehlerquellen (Typical Errors)
- Setzen von `Q = 0` bei reduzierten oder leicht ungenauen Modellen.
- Verwendung von `P = (I - K C) P` ohne Symmetrisierung (kann durch Rundungsfehler negative Eigenwerte bekommen).
- Ungeprueftes Weglassen des Beobachtbarkeitstests bei verdeckten Zustaenden.

## 10. Loesungshinweise (Solution Guidance)
Die Joseph-Updateformel `P = (I - KC) P_pred (I - KC)^T + K R K^T` ist eine Summe zweier symmetrisch-positiv-semidefiniter Matrizen und bleibt daher auch in endlicher Gleitkommaarithmetik stets positiv definit.
