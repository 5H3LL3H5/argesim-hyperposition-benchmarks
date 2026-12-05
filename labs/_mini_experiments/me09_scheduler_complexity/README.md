# Mini-Experiment `me09_scheduler_complexity`: Komplexitaet von Ereigniskalendern und Scheduler-Kausalitaet

- **Band / Kapitel**: Band II, Kapitel II.9 (`ch19_ereigniskalender_scheduler.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py --seed 42
  ```

## 1. Lernziel (Learning Objective)
Studierende messen die tatsaechlichen Schluesselvergleiche pro Hold-Operation fuer eine lineare Liste (`O(N)`), einen binaeren Min-Heap (`O(log N)`) und eine zyklische Bucket-/Calendar-Queue (`O(1)` amortisiert) und verifizieren deterministisches Tie-Breaking, Stornierung und Retrograd-Schutz.

## 2. Mathematisches Modell (Mathematical Model)
Hold-Modell mit konstanter Kalenderfuellung `N`:
- Initiale Ereigniszeiten `t_i ~ Uniform(0, 1)` fuer `i = 0 .. N-1`.
- Pro Hold-Schritt (`M = 400` Zyklen): Entnahme von `t_min`, anschliessend Einfuegen von `t_min + delta_t` mit `delta_t ~ Uniform(0, 1)`.
- Gemessene Groesse: exakte Schluesselvergleiche `C(N)` pro Hold-Schritt.

## 3. Versuchsaufbau und Parameter (Setup)
- Kalenderfuellungen `N in {100, 200, 400, 800, 1600}` (deterministischer PRNG `--seed`, Standard `42`).
- Vergleich aller drei Scheduler-Klassen auf identischer Zufallsfolge.
- Zusaetzlicher Kausalitaetstest (`PartitionedCalendar`) mit Eigentuemern `[0, 1, 0]`, Stornierung von Knoten `2` vor `(1, 0)` und anschliessendem Einplanen bei `(1, 1)` sowie Retrograd-Ablehnung.

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` enthaelt Instrumentierungen mit Vergleichszaehler fuer `LinearListQueue`, `BinaryMinHeap` und `CalendarQueue` sowie `PartitionedCalendar` in reiner Python-Standardbibliothek.

## 5. Erwartetes Verhalten (Expected Behavior)
- `LinearListQueue`: `N - 1` Vergleiche pro Entnahme (`1599` bei `N = 1600`), log-log-Steigung exakt `1.0`.
- `BinaryMinHeap`: ca. `15--22` Vergleiche pro Hold-Zyklus bei `N = 1600` (`O(log N)`).
- `CalendarQueue`: ca. `1--5` Vergleiche pro Hold-Zyklus unabhaengig von `N` (`O(1)` amortisiert).
- Alle drei liefern identische Zeitstempel-Summen; `PartitionedCalendar` liefert zuerst Bag `((1, 0), (0, 1))`, dann `((1, 1), (2,))`, und lehnt nachtraegliches `(1, 0)` mit `ValueError` ab.

## 6. Aufgaben fuer Studierende (Tasks)
1. Berechnen Sie den Beschleunigungsfaktor (in Schluesselvergleichen) von `CalendarQueue` gegenueber `LinearListQueue` bei `N = 1600`.
2. Erklaeren Sie, wie ein deterministischer Tie-Breaker `(time, node_id)` die Parallel- und Sequenziell-Aequivalenz sichert.
3. Konstruieren Sie eine Eingabefolge, bei der eine Calendar Queue ohne Re-Bucketing langsam wird.

## 7. Unabhaengige Referenz (Independent Reference)
- Exakte Vergleichsanzahl der linearen Suche: `(N - 1)` pro Entnahme.
- Identische entnommene Zeitstempelfolge (`|sum_t_heap - sum_t_linear| < 1e-12`, `|sum_t_cal - sum_t_linear| < 1e-12`).
- Exakte Bag-Ausgabe und Retrograd-Ablehnung im `PartitionedCalendar`.

## 8. Interpretation (Interpretation)
Ein ungeeigneter Ereigniskalender macht grosse ereignisdiskrete Simulationen unbrauchbar langsam. Der Min-Heap ist die robuste Standardwahl fuer beliebige Zeitverteilungen, waehrend Calendar Queues bei gut skalierter Bucket-Breite konstante Zugriffszeiten ermoeglichen.

## 9. Typische Fehlerquellen (Typical Errors)
- Vergleich von Laufzeiten im Mikrosekundenbereich statt exakter Vergleichszaehler unter starkem Rauschen.
- Fehlendes lazy-delete / Version-Tag beim Stornieren von Heap-Eintraegen.
- Stilles Einsortieren eines verspaeteten Ereignisses mit `t < t_global` (Kausalitaetsbruch!).

## 10. Loesungshinweise (Solution Guidance)
Beim `BinaryMinHeap` kostet ein `heappop` ca. `log2(N)` bis `2*log2(N)` Vergleiche und ein `heappush` meist `O(1)` bis `log2(N)` Vergleiche. Bei der `CalendarQueue` mit `B = N` Buckets und Breite `w = 1 / N` oder `w = 0.5 / sqrt(N)` enthaelt ein Bucket im Mittel `< 2` Elemente.
