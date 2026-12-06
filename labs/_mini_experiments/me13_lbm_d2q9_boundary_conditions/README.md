# Mini-Experiment `me13_lbm_d2q9_boundary_conditions`: D2Q9-Lattice-Boltzmann-Randbedingungen

- **Band / Kapitel**: Band II, Kapitel II.11 (`ch21_pde_lbm_solver.tex`) & Band III, Kapitel III.5 (`ch27_stroemung_kavitaet_cp2.tex`), Leitbeispiel `LB-08`
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende untersuchen den Einfluss mikroskopischer D2Q9-Randregeln auf das makroskopische Stroemungsfeld: Sie pruefen Massenerhaltung und die effektive Halfway-Bounce-Back-Wandlage `y = 0.5` anhand der analytischen Poiseuille-Parabel, grenzen sie gegen Free-Slip-Spiegelung ab und verifizieren die Momentenerhaltung einer Zou-He-Geschwindigkeitsrandbedingung.

## 2. Mathematisches Modell (Mathematical Model)
- D2Q9-Gittergeschwindigkeiten `c_i` (`i = 0..8`), Gewichte `w_0 = 4/9`, `w_{1..4} = 1/9`, `w_{5..8} = 1/36`, Schallgeschwindigkeit `c_s^2 = 1/3`.
- BGK-Kollision mit Relaxationszeit `tau = 0.8`, kinematische Viskositaet `nu = c_s^2 * (tau - 0.5) = 0.1`.
- Poiseuille-Kanal (`Nx = 3, Ny = 17`): Feste Waende bei `y = 0` und `y = 16`, Fluidzeilen `y = 1..15`, effektive Haftwaende bei `y = 0.5` und `y = 15.5` (`H = 15.0`), Volumenkraft `g_x = 1e-5` (Guo-Kraftterm `F_i`).

## 3. Versuchsaufbau und Parameter (Setup)
- `1500` BGK-Zeitschritte fuer (1) Halfway Bounce-Back und `400` Schritte fuer (2) falsche spiegelnde Free-Slip-Wand.
- Zusaetzliche Verifikation des Zou-He-West-Einlasses (`u_in = (0.05, 0.0)`) ueber exakte Dichte- und Impulsmomente.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert D2Q9-Kollision, Guo-Forcing, Streaming, Halfway Bounce-Back, Free-Slip und Zou-He vollstaendig in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- Halfway Bounce-Back reproduziert das parabolische Poiseuille-Profil mit `< 2 %` relativem `L2`-Fehler (`u_max ~ 0.00281`, `Ma ~ 0.0049 << 0.1`) und exakt erhaltener Gesamtmasse (`|dM|/M_0 < 1e-12`).
- Die falsche Free-Slip-Randbedingung erzeugt keine Haftung und laesst die Stroemung ungebremst anwachsen (`u_wall >> u_max_poiseuille`).
- Zou-He stellt die vorgegebene Einlassgeschwindigkeit `(u_x, u_y) = (0.05, 0.0)` bis auf Maschinenpraezision `< 1e-14` her.

## 6. Aufgaben fuer Studierende (Tasks)
1. Berechnen Sie die effektive Kanalbreite `H` aus dem gemessenen `u_max` und vergleichen Sie `H = 15.0` gegen `14.0` und `16.0`.
2. Begruenden Sie, warum die Halfway-Bounce-Back-Anordnung mit `y_wall = 0.5` fuer `H = 15.0` symmetrische Randknoten bei `y = 1` und `y = 15` liefert.
3. Leiten Sie die Zou-He-Korrektur `f_5 = f_7 - 0.5*(f_2 - f_4) + ...` aus den drei Momentengleichungen her.

## 7. Unabhaengige Referenz (Independent Reference)
- Analytisches Poiseuille-Profil `u_x(y) = (g_x / (2 * nu)) * (y - 0.5) * (15.5 - y)` (`rel L2 < 0.025`).
- Exakte globale Massenerhaltung (`|M_end - M_0| / M_0 < 1e-12`).
- Exakte Makroskopische Momente am Zou-He-Randknoten (`< 1e-14`).

## 8. Interpretation (Interpretation)
In LBM sind Randbedingungen kein Nebenthema, sondern bestimmen unmittelbar Viskositaets- und Haftfehler: Eine falsch gewaehlte Spiegelung zerstoert den Wandimpulsverlust, und ein falscher Wandabstand halbiert die raeumliche Konvergenzordnung.

## 9. Typische Fehlerquellen (Typical Errors)
- Verwechslung von Halfway Bounce-Back (Streu-Schritt auf Fluidknoten) mit Full-Way Bounce-Back (Wandlage verschoben).
- Vergessen des `1 - 1/(2*tau)`-Faktors im Guo-Forcing bei der Berechnung der makroskopischen Geschwindigkeit `u = (sum f_i c_i + 0.5*F) / rho`.
- Verletzung der niedrigen Machzahl (`Ma > 0.1`).

## 10. Loesungshinweise (Solution Guidance)
Die makroskopische Geschwindigkeit nach Guo-Forcing lautet `u_x = (sum_i f_i c_{ix} + 0.5 * rho * g_x) / rho`. Durch diesen `0.5 * F`-Shift zwischen Kollision und Streaming ergibt sich im Chapman-Enskog-Limes exakt die inkompressible Navier-Stokes-Gleichung ohne diskreten Zeitschrittfehler.
