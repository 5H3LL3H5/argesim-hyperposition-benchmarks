# Mini-Experiment `me15_elementary_neural_operator`: Elementare Implementierung eines Fourier Neural Operators (1D-FNO)

- **Band / Kapitel**: Band III, Kapitel III.8 (`ch30_neural_operators.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende implementieren eine vollstaendige 1D-Fourier-Neural-Operator-(FNO)-Schicht aus den ersten Prinzipien (Lifting `P`, Fourier-Transformation, Moden-Truncation `k <= k_max`, komplexe Spektral-Tensor-Kontraktion `R_k`, inverse Transformation, lokaler Bypass `W`, Projektion `Q`) und pruefen exakt deren Diskretisierungsinvarianz zwischen `N = 32` und `N = 64`.

## 2. Mathematisches Modell (Mathematical Model)
FNO-Schicht ueber `N` Gitterpunkten `x_j = 2*pi*j / N` mit Kanalbreite `d_v = 2` und Moden-Cutoff `k_max = 4`:
1. **Lifting**: `v_0(x) = P([a(x), x]) in R^(N x d_v)`
2. **Spektrale Faltung**: `z_hat[k, c] = sum_{d=0}^{d_v-1} R[k, c, d] * (F v_0)[k, d]` fuer `|k| <= k_max`, sonst `0`
3. **Residuenpfad + Aktivierung**: `v_1(x) = sigma(W * v_0(x) + F^(-1)(z_hat)(x))`
4. **Projektion**: `u(x) = Q(v_1(x)) in R^N`

Als exakt verifizierbarer Zieloperator dient der 1D-Helmholtz-Glaetter `(I - alpha * d^2/dx^2) u = a` (`alpha = 0.25`) mit Fourier-Symbol `1 / (1 + alpha * k^2)`.

## 3. Versuchsaufbau und Parameter (Setup)
- Bandbegrenztes Testfeld `a(x) = sin(x) + 0.5*cos(2*x) + 0.25*sin(3*x)` auf zwei Aufloesungen `N = 32` und `N = 64`.
- Ausfuehrung mit exakt kalibrierter linearer FNO-Schicht, Vergleich gegen den Fall `R = 0` (nur lokales `W`), sowie Durchlauf einer nichtlinearen `tanh`-FNO-Schicht zur Pruefung von Aktivierungs- und Aufloesungseigenschaften.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` benoetigt nur Python-Standardbibliothek (`cmath`, `math`, `json`) und bildet jeden Tensor-Schritt explizit mit klaren Schleifen ab.

## 5. Erwartetes Verhalten (Expected Behavior)
- Die kalibrierte FNO-Schicht trifft die analytische Helmholtz-Loesung auf `N = 32` und `N = 64` bis auf `< 1e-12`.
- **Diskretisierungsinvarianz**: Die auf den gemeinsamen Punkten `x_{2j}` ausgewertete `N=64`-Loesung stimmt mit der `N=32`-Loesung bis auf `< 1e-12` ueberein -- mit exakt denselben Gewichten `R`!
- Die Ablation `R = 0` (nur punktweises `W`) verfehlt das raeumliche Glaettungsverhalten (`Fehler > 0.1`).

## 6. Aufgaben fuer Studierende (Tasks)
1. Zaehlen Sie die trainierbaren Parameter einer FNO-Schicht (`P`, `W`, `R`, `Q`) und weisen Sie nach, dass die Parameterzahl von `N` vollstaendig unabhaengig ist.
2. Pruefen Sie das Verhalten bei einem Input mit hochfrequentem Anteil `0.3 * sin(6*x)` (`k = 6 > k_max = 4`): Warum hilft hier ein nichtverschwindendes `W`?
3. Erklaeren Sie den Zusammenhang zwischen `R_k` und einem periodischen Faltungskern `K(x - y)`.

## 7. Unabhaengige Referenz (Independent Reference)
- Analytisches Fourier-Symbol `u_exact(x) = sin(x)/(1+alpha) + 0.5*cos(2*x)/(1+4*alpha) + 0.25*sin(3*x)/(1+9*alpha)` (`Fehler < 1e-12`).
- Aufloesungsinvarianz `max |u_64[2*j] - u_32[j]| < 1e-12` fuer lineare und nichtlineare FNO-Schicht.

## 8. Interpretation (Interpretation)
Weil `R` im Frequenzraum direkt auf niedrigen Wellenzahlen `k <= k_max` operiert, lernt die FNO eine aufloesungsunabhaengige Integraltransformation statt einer gittergebundenen Matrixmultiplikation. Das unterscheidet Neural Operators fundamental von Standard-MLPs oder reinen Gitter-CNNs.

## 9. Typische Fehlerquellen (Typical Errors)
- Kopplung von `k_max` an `N` oder Verwendung fester Vektorlaengen in `P`/`Q`.
- Fehlerhafte Konjugation der negativen Moden `R[N - k] = conj(R[k])` bei vollstaendiger DFT statt `rfft`.
- Weglassen des lokalen Pfads `W`, wodurch hohe Frequenzen `k > k_max` und nicht-periodische Randanteile vollstaendig verloren gehen.

## 10. Loesungshinweise (Solution Guidance)
Bei reellwertiger `rfft` speichert man nur `k = 0 .. k_max`. In einer vollen komplexen DFT muessen die negativen Moden `N - k` mit `conj(R[k])` multipliziert werden (oder nach `idft` wird die symmetrische Konjugation erzwungen), damit das Ausgangssignal reellwertig bleibt.
