# Mini-Experiment `me12_pde_grid_convergence_mol`: PDE-Gitterkonvergenz, Method of Lines und TVD-Flussbegrenzung

- **Band / Kapitel**: Band I, Kapitel I.10 (`ch10_pde_mol_auswahl.tex`), Band II, Kapitel II.11 (`ch21_pde_lbm_solver.tex`) & Band III, Kapitel III.4 (`ch26_waermeleitung_diffusion_c19r.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende messen die raeumliche Konvergenz zweiter Ordnung (`O(dx^2)`) der Method of Lines (MOL) an der 1D-Waermeleitungsgleichung und erkennen an der 1D-Advektion eines Rechteckpulses, warum zentrale Differenzen zu unphysikalischen Unterschwingern fuehren, waehrend ein TVD-Minmod-Verfahren die Total Variation und Positivitaet exakt erhaelt.

## 2. Mathematisches Modell (Mathematical Model)
1. **1D-Waermeleitung (MOL)**:
   `u_t = kappa * u_xx` auf `[0, 1]`, `kappa = 1`, `u(0, t) = u(1, t) = 0`, `u(x, 0) = sin(pi * x)`.
   Exakte Loesung: `u(x, t) = exp(-pi^2 * t) * sin(pi * x)`, exakte rechte Seite bei `t = 0`: `-pi^2 * sin(pi * x)`.
2. **1D-Advektion (TVD vs. Zentrale Differenz)**:
   `u_t + u_x = 0` auf periodischem `[0, 1]` (`N = 80`, `CFL = 0.5`), Rechteckpuls `u_0(x) = 1` fuer `0.2 <= x <= 0.4`, sonst `0`.

## 3. Versuchsaufbau und Parameter (Setup)
- Gitterverfeinerung der inneren Punkte `N_int in {15, 31, 63}` (`dx = 1/16, 1/32, 1/64`) fuer das raeumliche Laplace-Residuum sowie explizite RK4-MOL-Integration bis `T = 0.05 s` (`dt = 1e-4 s`, innerhalb der parabolischen Stabilitaetsschranke).
- Advektion ueber `40` Zeitschritte (`T = 0.25 s`, halbe Breite verschoben) fuer zentrale Differenz, 1.-Ordnungs-Upwind und 2.-Ordnungs-TVD mit Minmod-Limiter.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert alle MOL-Operatoren und FVM-Flusslimiter in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- Laplace-Residuum: `0.03166797` (`N=15`) -> `0.00792463` (`N=31`) -> `0.00198163` (`N=63`), Konvergenzverhaeltnis `~ 4.00` (`O(dx^2)`).
- MOL-Zeitloesung bei `T = 0.05 s` konvergiert ebenfalls quadratisch in `dx`.
- Advektion: Zentrale Differenz erzeugt negative Konzentrationen (`min(u) < -0.05`) und verletzt `TV(u^{n+1}) <= TV(u^n)`. Upwind und TVD-Minmod bleiben streng in `[0, 1]` mit nichtwachsender Total Variation, wobei TVD deutlich schaerfer als Upwind ist (`L1`-Fehler kleiner).

## 6. Aufgaben fuer Studierende (Tasks)
1. Rechnen Sie die theoretische Vorhersage `(pi^4 / 12) * dx^2` fuer `dx = 1/16` und `1/32` nach und vergleichen Sie sie mit den ausgegebenen Residuen.
2. Erklaeren Sie, warum die Verfeinerung auf `N_int = 63` bei fester expliziter Schrittweite eine Vervierfachung der Zeitschritte erfordert (`dt ~ dx^2`).
3. Pruefen Sie die TVD-Definition `TV(u) = sum |u_{i+1} - u_i|` am Ausgangssignal von zentraler Differenz vs. TVD-Minmod.

## 7. Unabhaengige Referenz (Independent Reference)
- Exakte Rechte Seite `-pi^2 * sin(pi * x)` (`Residuen-Ratio` in `[3.9, 4.1]`, `N=31`-Fehler `< 0.0081`).
- Exakte Zeitloesung `exp(-pi^2 * 0.05) * sin(pi * x)`.
- Exakt verschobener Rechteckpuls `u_0((x - T) mod 1)` und TVD-Ungleichung `TV(u_end) <= TV(u_0) + 1e-12`.

## 8. Interpretation (Interpretation)
Hohe formale Ordnung allein schuetzt nicht vor unphysikalischen Ergebnissen: An Spruengen erzeugt jede lineare Methode >= 2. Ordnung dispersive Oszillationen (Satz von Godunov). Erst nichtlineare TVD-Limiter schalten lokal an Unstetigkeiten auf monotone Daempfung um.

## 9. Typische Fehlerquellen (Typical Errors)
- Wahl von `N_int = 16` statt `15` bei Binaerverfeinerung (dann liegen die inneren Gitterpunkte nicht mehr exakt uebereinander!).
- Verletzung der Stabilitaetsbedingung `dt <= dx^2 / (2*kappa)` beim Wechsel auf ein feineres Gitter.
- Anwendung ungeschuetzter zentraler Differenzen auf Transportprobleme (analog zum C19R-Grundwasserproblem in Band III).

## 10. Loesungshinweise (Solution Guidance)
Bei `N_int = 2^k - 1` liegen genau `2^k` Intervalle der Breite `dx = 2^(-k)` vor. Die inneren Knoten von `N_int = 15` sind eine exakte Teilmenge der inneren Knoten von `N_int = 31` und `63`, sodass `dx` sauber halbiert wird.
