# Mini-Experiment `me10_pdes_synchronization`: Konservative (CMB) und optimistische (Time Warp) PDES-Synchronisation

- **Band / Kapitel**: Band II, Kapitel II.10 (`ch20_pdes_synchronisation.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende vergleichen die beiden fundamentalen Synchronisationsparadigmen der parallelen und verteilten ereignisdiskreten Simulation (PDES):
1. **Konservativ (Chandy-Misra-Bryant, CMB)** mit Deadlock-Nachweis ohne Nullnachrichten und Deadlock-Aufloesung durch Lookahead-Nullnachrichten.
2. **Optimistisch (Time Warp)** mit spekulativer Vorausberechnung, Straggler-Erkennung, Zustands-Rollback, Anti-Messages und GVT-Fortschritt.

## 2. Mathematisches Modell (Mathematical Model)
Geschlossener 3-LP-Ring (`LP0 -> LP1 -> LP2 -> LP0`) bis `T_end = 20.0 s`:
- Bedienzeiten & Lookahead: `tau = [2.0, 3.0, 1.5] s`
- Anfangsereignisse: `Job 0` bei `LP0` (`t = 0.0 s`), `Job 1` bei `LP2` (`t = 1.0 s`)
- Jeder LP verarbeitet reale Job-Ereignisse und leitet den Job nach `tau[lp]` weiter an `(lp + 1) % 3`.

## 3. Versuchsaufbau und Parameter (Setup)
- **Sequenzielles Orakel**: Globaler `heapq`-Ereigniskalender liefert die kausale Gold-Spur `(t, lp_id, job_id)`.
- **CMB ohne Nullnachrichten**: Jeder LP blockiert, solange mindestens ein Eingangskanal leer ist (`EIT` unbekannt) -> Deadlock-Test.
- **CMB mit Nullnachrichten**: Jeder LP propagiert `t_safe + lookahead` als Nullnachricht -> vollstaendiger Fortschritt.
- **Time Warp**: `LP2` und `LP0` spekulieren asynchron vor, sodass `LP1` spekulative Ereignisse vor einem verspaeteten Straggler ausfuehrt, zurueckrollt, Anti-Messages verschickt und am Ende die exakt gueltigen GVT-Ereignisse committet.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` implementiert alle drei Synchronisationsmechanismen deterministisch in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- CMB ohne Nullnachrichten bricht im Deadlock ab (bei `0` oder unvollstaendigen Ereignissen, weil leere Kanaele zyklisch warten).
- CMB mit Nullnachrichten liefert die zu `100 %` identische Ereignisspur wie das sequenzielle Orakel (mit messbarem Nullnachrichten-Overhead).
- Time Warp fuehrt mindestens einen echten Rollback mit Anti-Message-Ausloeschung durch und liefert nach GVT-Abschluss ebenfalls die exakt identische Ereignisspur wie das sequenzielle Orakel.

## 6. Aufgaben fuer Studierende (Tasks)
1. Bestimmen Sie fuer den gegebenen Ring die minimale Zirkulationszeit eines Jobs sowie das Lookahead-zu-Nullnachrichten-Verhaeltnis.
2. Erklaeren Sie, warum ein nicht strikt positives Lookahead (`lookahead = 0`) bei CMB trotz Nullnachrichten zu einem Zeno-artigen Deadlock fuehrt.
3. Begruenden Sie anhand der Time-Warp-Spur, wie GVT bestimmt wird und warum Ereignisse mit `t < GVT` niemals mehr zurueckgerollt werden koennen.

## 7. Unabhaengige Referenz (Independent Reference)
Sequenzielle globale Ereigniskalender-Referenz: Die festgeschriebenen `(t, lp_id, job_id)`-Tupel von CMB-mit-Nullnachrichten und Time Warp muessen exakt mit der sequenziellen Spur uebereinstimmen.

## 8. Interpretation (Interpretation)
Kausalitaetsfehler entstehen immer dann, wenn ein LP ein lokales Ereignis zur Zeit `t_2` ausfuehrt, bevor alle moeglichen Fremdnachrichten mit `t_1 < t_2` eingetroffen sind. CMB verhindert diese Verletzung proaktiv durch Warten auf sichere Untergrenzen; Time Warp korrigiert sie reaktiv durch Rollbacks und Anti-Messages.

## 9. Typische Fehlerquellen (Typical Errors)
- Blockieren auf leeren Kanaelen ohne Nullnachrichten (klassischer CMB-Deadlock).
- Rollback des lokalen LP-Zustands ohne Versand von Anti-Messages fuer bereits emittierte Sekundaernachrichten ("Geisternachrichten" in Nachbar-LPs!).
- Zu fruehes Freigeben von State-Checkpoints oberhalb des aktuellen GVT.

## 10. Loesungshinweise (Solution Guidance)
Beim Eintreffen eines Stragglers mit Zeitstempel `t_s < LVT` bei `LP_i` werden alle ausgefuehrten Ereignisse mit `t > t_s` rueckgaengig gemacht, der Zustand aus dem juengsten Checkpoint `<= t_s` geladen und fuer jede zuvor gesendete Ausgangsnachricht mit Sendezeit `>= t_s` eine passende Anti-Message in die Ausgangsqueue gelegt.
