# Mini-Experiment `me07_qss_event_sequences`: Gekoppelte QSS-Ereignissequenzen und steifes Chattering

- **Band / Kapitel**: Band II, Kapitel II.7--II.8 (`ch17_qss_hoeherer_ordnung.tex`, `ch18_liqss_stiff_qss.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende verfolgen interne und externe Ereignisse im Ereigniskalender eines gekoppelten QSS1-Systems Schritt fuer Schritt und beobachten am steifen Gegentest den Unterschied zwischen explizitem QSS1-Chattering und linear-implizitem LIQSS1.

## 2. Mathematisches Modell (Mathematical Model)
1. **Gekoppeltes 2-Zustands-System**:
   `x1'(t) = -x1(t) + 0.5 * x2(t)`, `x2'(t) = -2 * x2(t)`
   Startwerte: `x1(0) = 1.0`, `x2(0) = 1.0`, Intervall `[0, 2] s`, Quantum `dQ = 0.05`.
   Exakte Loesung: `x2(t) = exp(-2t)`, `x1(t) = 1.5*exp(-t) - 0.5*exp(-2t)`.
2. **Steifer Skalar**:
   `x'(t) = -100 * (x(t) - 0.02)`, `x(0) = 1.0`, `T = 0.1 s`, `dQ = 0.01`.
   Exakte Loesung: `x(t) = 0.02 + 0.98 * exp(-100 t)`.

## 3. Versuchsaufbau und Parameter (Setup)
- Ereignisgetriebene QSS1-Implementierung mit Hysteresebreite `dQ` und kausaler Ereignisschleife fuer das 2-Zustands-System.
- Vergleich von explizitem `QSS1` und linear-implizitem `LIQSS1` (mit exakter Diagonal-Jacobi `a = -100`) am steifen Skalar.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert einen kompakten QSS1-Kalender (ohne externe Abhaengigkeiten) sowie `liqss1_scalar`, zaehlt interne vs. externe Ereignisse und prueft Endfehler sowie Ereignismengen.

## 5. Erwartetes Verhalten (Expected Behavior)
- Im gekoppelten System finden ca. `30--45` Quanten-Ereignisse statt; jedes Ereignis von `x2` loest ein externes Eingangsereignis bei `x1` aus. Alle Ereigniszeiten sind monoton nichtfallend, und der Endpunktfehler bleibt im Quantisierungsband.
- Am steifen Skalar benoetigt explizites QSS1 ueber `100` Chattering-Schritte (Zyklus um `0.02`), waehrend LIQSS1 innerhalb von ca. `95--105` akzeptierten Schritten auf `x ~ 0.02..0.03` ohne Nachschwingen zur Ruhe kommt (Endpunktfehler `<= 2 * dQ`).

## 6. Aufgaben fuer Studierende (Tasks)
1. Rechnen Sie die ersten drei Ereigniszeitpunkte `t_1, t_2, t_3` des gekoppelten 2-Zustands-Systems von Hand aus `x_i(t) = x_i(t_0) + d_i * (t - t_0)` nach.
2. Erklaeren Sie, warum ein Ereignis von `x1` umgekehrt in diesem Dreieckssystem kein externes Ereignis bei `x2` ausloest (einseitige Kopplung).
3. Verifizieren Sie die QSS1-Chattering-Frequenz am Gleichgewicht fuer `a = 100`.

## 7. Unabhaengige Referenz (Independent Reference)
- Geschlossene Loesungen `x2(t) = exp(-2t)` und `x1(t) = 1.5*exp(-t) - 0.5*exp(-2t)` (Endpunktfehler `< 0.06` bei `dQ = 0.05`).
- Geschlossene steife Loesung `0.02 + 0.98 * exp(-10)` (LIQSS1-Abweichung `<= 2 * dQ = 0.02`).

## 8. Interpretation (Interpretation)
Asynchrone Ereignisplanung erlaubt es langsamen Zustandskomponenten, grosse Zeitspruenge zu machen, waehrend schnelle Komponenten haeufiger feuern. Bei steifen Rueckkopplungen stabilisiert erst die implizite Wahl des naechsten Quantisierungsniveaus (LIQSS) das Gleichgewicht.

## 9. Typische Fehlerquellen (Typical Errors)
- Vergessen des Re-Schedulings abhaengiger Empfaenger-Zustaende bei externen Quantenspruengen.
- Fehlen der Hysterese `+/- dQ` (fuehrt bei Vorzeichenumkehr sofort zu Endlosschleifen bei gleicher Zeit).
- Erwartung, LIQSS1 muesse das exakte Gleichgewicht auf Maschinenpraezision statt innerhalb des Quantisierungsbandes `+/- 2 dQ` treffen.

## 10. Loesungshinweise (Solution Guidance)
Beim ersten Schritt des gekoppelten Systems gilt `d_1(0) = -1 + 0.5 = -0.5` und `d_2(0) = -2.0`. Damit erreicht `x2` zuerst `1 - 0.05 = 0.95` bei `t_1 = 0.05 / 2 = 0.025 s`, waehrend `x1` ohne Stoerung erst bei `0.05 / 0.5 = 0.10 s` geschaltet haette.
