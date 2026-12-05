# Mini-Experiment `me05_newton_convergence`: Quadratische Newton-Konvergenz, Globalisierung und Brent-Klammerung

- **Band / Kapitel**: Band I, Kapitel I.3 (`ch03_mathematische_grundlagen.tex`) & Band II, Kapitel II.3 (`ch13_implizit_jacobi_linear.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende messen die quadratische Konvergenzrate des Newton-Verfahrens inklusive der exakten asymptotischen Konstante `|f''(x_*)/(2 f'(x_*))|`, erkennen ein klassisches Divergenzbeispiel ohne Globalisierung und pruefen sowohl Armijo-Backtracking als auch Brent-Klammerung mit sauberer Fehlerbehandlung.

## 2. Mathematisches Modell (Mathematical Model)
1. Wurzelproblem: `f(x) = x^2 - 2 = 0`, `x_* = sqrt(2)`, Konstante `C = |f''(x_*)| / (2 |f'(x_*)|) = 2 / (4 sqrt(2)) = 1 / (2 sqrt(2))`.
2. Nichtlinearer impliziter Zeitschritt (Backward Euler fuer `y' = -10 y^3 - y`): `g(y) = y - y_n - h * (-10 y^3 - y) = 0` mit `y_n = 1.0`, `h = 0.2 s`.
3. Divergenz-Testfunktion: `h_div(x) = arctan(x) = 0` mit Startwert `x_0 = 2.0 > x_crit ~ 1.39175`.

## 3. Versuchsaufbau und Parameter (Setup)
- Newton auf `f(x) = x^2 - 2` ab `x_0 = 1.5` (Erfassung von `|e_k|` und `|e_{k+1}| / |e_k|^2`).
- Newton auf `g(y) = 0` fuer den impliziten ODE-Schritt (Vergleich mit gestoerter/alter Jacobi-Ableitung als modifiziertes Newton).
- Ungedaempftes Newton vs. Armijo-gedaempftes Newton auf `arctan(x)` ab `x_0 = 2.0`.
- Brent-Klammerung auf `[1.0, 2.0]` (`tol = 1e-12`) sowie Negativtest auf `[2.0, 3.0]` (gleiches Vorzeichen muss `ValueError` werfen).

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` enthaelt reine Python-Implementierungen von Newton, modifiziertem Newton, Armijo-Newton und Brent-Dekker-Klammerung.

## 5. Erwartetes Verhalten (Expected Behavior)
- Fuer `x^2 - 2` konvergiert Newton in `4` Iterationen auf `< 1e-14`, das Verhaeltnis `|e_k| / |e_{k-1}|^2` naehert sich `0.35355339`.
- Modifiziertes Newton (eingefrorene Jacobi-Matrix) konvergiert fuer `g(y)` nur linear statt quadratisch.
- Ungedaempftes Newton auf `arctan(x)` divergiert ab `x_0 = 2.0` innerhalb weniger Schritte (`|x| > 1e10`), waehrend Armijo-Newton sicher auf `0` konvergiert.
- Brent erreicht `|x - sqrt(2)| < 2e-12` auf `[1, 2]` und weist `[2, 3]` explizit ab.

## 6. Aufgaben fuer Studierende (Tasks)
1. Berechnen Sie anhand der `run.py`-Ausgabe die Anzahl der korrigierten Nachkommastellen pro Newton-Schritt.
2. Vergleichen Sie die Iterationsanzahl zwischen vollem Newton und modifiziertem Newton beim impliziten Zeitschritt `g(y) = 0`.
3. Begruenden Sie, warum die Abbruchbedingung `|f(x)| < tol` allein bei multiplen Nullstellen nicht genuegt, sondern sowohl Schritt- als auch Residuenkriterium geprueft werden muessen.

## 7. Unabhaengige Referenz (Independent Reference)
- `sqrt(2)` via `math.sqrt(2.0)`, `|x - sqrt(2)| < 2e-12` und `|x^2 - 2| < 1e-11`.
- Asymptotische Fehlerkonstante `1 / (2*sqrt(2))` auf `< 1e-2` in der Uebergangsiteration vor Erreichen der Maschinenpraezision.
- Ablehnung ungultiger Klammerung `[2, 3]` ohne stillen Fallback.

## 8. Interpretation (Interpretation)
Quadratische Konvergenz ist ein lokales Phaenomen. Erst die Kombination aus analytischer/exakter Jacobi-Matrix, gedampfter Schrittweitensteuerung (Armijo) und ggf. geklammerter Absicherung (Brent) macht nichtlineare Solver in Produktionscodes robust.

## 9. Typische Fehlerquellen (Typical Errors)
- Fehlendes Backtracking bei steilem Startgradienten und flachen Auslaeufern (wie `arctan(x)`).
- Division durch fast verschwindende Ableitung `|f'(x)| < eps` ohne Regularisierung.
- Uebersehen der Klammerbedingung `f(a) * f(b) <= 0` in Root-Findern.

## 10. Loesungshinweise (Solution Guidance)
Bei `x_0 = 2.0` fuer `arctan(x)` liefert ein voller Newton-Schritt `x_1 = 2 - (1+4)*arctan(2) ~ -3.536`, was betragsmaessig weiter vom Ursprung entfernt liegt als `x_0`. Durch Armijo-Halbierung (`alpha = 0.25` oder `0.5`) bleibt `|arctan(x + alpha*dx)| < |arctan(x)|` streng erfuellt.
