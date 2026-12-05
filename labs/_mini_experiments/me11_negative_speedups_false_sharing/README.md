# Mini-Experiment `me11_negative_speedups_false_sharing`: Negative Speedups, Granularitaet und False Sharing

- **Band / Kapitel**: Band II, Kapitel II.12 (`ch22_speicher_parallel_performance.tex`) & Band III, Kapitel III.6 (`ch28_parallelisierungsstudien.tex`)
- **Ausfuehrung (isoliert)**:
  ```bash
  env -u PYTHONPATH -u PYTHONHOME python3 -I -B run.py
  ```

## 1. Lernziel (Learning Objective)
Studierende erklaeren analytisch und experimentell, unter welchen Bedingungen Parallelisierung langsamer wird als sequenzielle Ausfuehrung (`Speedup < 1`): durch uebermaessigen Synchronisations-Overhead relativ zur Arbeitsgranularitaet sowie durch False Sharing auf gemeinsamen `64`-Byte-Cachelines.

## 2. Mathematisches Modell (Mathematical Model)
1. **Erweitertes Amdahl-Modell mit Overhead**:
   `S(p, W) = 1 / ((1 - f) + f/p + alpha * p / W)`
   mit Parallelanteil `f = 0.9`, Kernzahl `p = 4`, Overhead-Konstante `alpha = 200` und Arbeitsgranularitaet `W`.
   Kritische Granularitaet fuer `S = 1`: `W_crit = alpha * p / (f * (1 - 1/p)) = 800 / 0.675 = 1185.185...`.
2. **64-Byte-MESI-Cacheline-Modell**:
   Cacheline-Groesse `64` Bytes = `8` Elemente a `8` Bytes (`int64`). Zwei Kerne greifen auf Indizes `i` und `j` mit `i != j` zu; sobald `floor((i*8)/64) == floor((j*8)/64)`, tritt **False Sharing** auf (exklusive Ownership-Invalidierung der gesamten Cacheline).

## 3. Versuchsaufbau und Parameter (Setup)
- Granularitaets-Sweep `W in {100, 1000, 10000, 100000}` fuer `S(4, W)`.
- Reales Python-Microbenchmark (`10000` Operationen): sequenzielle Schleife vs. feingranular per `threading.Lock` synchronisierte Ausfuehrung (demonstriert realen negativen Speedup durch Synchronisationskosten).
- Deterministischer 4-Core-MESI-Simulator (`2000` Inkremente pro Core): `stride = 1` (benachbarte Zaehler) vs. `stride = 8` (`64`-Byte-Padding).

## 4. Ausfuehrbarer Code (Executable Code)
`run.py` berechnet das analytische Overhead-Modell, fuehrt die deterministische Synchronisations-Messung sowie den MESI-Cache-Simulator aus und prueft alle Invarianten.

## 5. Erwartetes Verhalten (Expected Behavior)
- Analytisch: `S(4, 100) < 0.2 < 1` (negativer Speedup), `S(4, 1000) < 1`, erst fuer `W > 1185.19` wird `S > 1`, bei `W = 100000` nahe Amdahl-Limit `1 / (0.1 + 0.225) ~ 3.00`.
- Reales Lock-Experiment: Feingranulare Synchronisation zeigt `Speedup < 0.6` (deutlich langsamer als sequenziell).
- MESI-Simulator: `stride = 1` erzeugt `6000` False-Sharing-Invalidierungen bei `8000` Zugriffen (`75 %` Invalidation-Rate), `stride = 8` erzeugt exakt `0` Invalidierungen.

## 6. Aufgaben fuer Studierende (Tasks)
1. Bestimmen Sie aus `S(p, W)`, ab welchem `p` der Speedup bei festem `W = 5000` ein Maximum durchlaeuft und danach wieder faellt!
2. Rechnen Sie nach, warum im 4-Core-Round-Robin-Zugriff bei `stride = 1` `3` von `4` oder alle `4` Kerne pro Runde ihre gemeinsame Cacheline verlieren.
3. Ueberlegen Sie, warum ein lokaler Akkumulator pro Thread (`acc += val`) mit einmaligem finalem Merge sowohl Lock-Contention als auch False Sharing eliminiert.

## 7. Unabhaengige Referenz (Independent Reference)
- Geschlossene Loesung `W_crit = 800 / 0.675 = 1185.185185...` (Toleranz `< 1e-9`).
- Identische mathematische Endsumme `8000` in unpadded und padded Variante.
- Exakt `0` False-Sharing-Invalidierungen bei `stride = 8`.

## 8. Interpretation (Interpretation)
Skalierbarkeit verlangt sowohl ausreichend grosse Arbeitspakete zwischen Synchronisationspunkten (`W >> W_crit`) als auch speicherkohaerenzbewusste Datenlayouts (Thread-lokale Variablen oder `64`-Byte-Padding).

## 9. Typische Fehlerquellen (Typical Errors)
- Parallelisieren einer inneren Schleife mit nur wenigen Gleitkommaoperationen pro Thread.
- Gemeinsames `counters[thread_id]`-Array ohne Padding in C++/OpenMP.
- Blindes Erhoehen der Thread-Anzahl ueber die physische Kernzahl hinaus bei speicherbandbreitenlimitierten Kernen.

## 10. Loesungshinweise (Solution Guidance)
Die Funktion `g(p) = (1 - f) + f/p + alpha*p/W` hat ihr Minimum bei `dg/dp = -f/p^2 + alpha/W = 0`, also `p_opt = sqrt(f * W / alpha)`. Mehr Threads als `p_opt` verschlechtern den Speedup aktiv.
