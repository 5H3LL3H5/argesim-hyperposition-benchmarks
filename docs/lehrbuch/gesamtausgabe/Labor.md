# Archiviertes Rechenlabor zur Gesamtausgabe v9.22

Diese Seite dokumentiert die historische Gesamtausgabe v9.22 und ihre Messreihen. Die publizierten PDFs und Labor-ZIPs sind im [Buchstand v10.0](../../ARGESIM_Buchstand.json) erfasst. Der v11.0-Kandidat und seine Bauanleitung stehen in der [Projekt-README](../../../README.md#three-volume-textbook-and-gesamtausgabe).

Die Studie zu zwei Diffusionsfeldern vergleicht Modaloperator, FNO, UNO, CoDA-NO, Hybridmodelle und D2Q5-LBM. [Kapitel 9.44](kapitel/09.md#druck-modal-studie) / [Studienlabor, Trainingszustaende und Laufbefehle](rechenlabor/modaloperator/README.md) / [Gemessene Gesamtzeiten mit LBM](rechenlabor/modaloperator/results/runtime/total_jobs.csv) / [Eigenstaendig ausfuehrbares Operatorenlabor als ZIP](../../ARGESIM_Operatoren_Vergleichsstudie.zip?raw=true)

Das Operatoren-ZIP enthaelt die vollstaendige Studie mit 42 Netzzustaenden und beiden LBM-Kernen. Nach dem Entpacken beginnt der Versuch in `rechenlabor/modaloperator/README.md`. Fuer die historische Kombination mit dem Bachelor-Rechenlabor beide ZIP-Dateien in dasselbe Verzeichnis entpacken.

Im entpackten Operatoren-ZIP im Verzeichnis `rechenlabor/modaloperator/` ausfuehren. Die Python-Abhaengigkeiten stehen in der [Versuchsanleitung](rechenlabor/modaloperator/README.md). Die Laufzeitmessung benoetigt zusaetzlich einen C++17-Compiler.

```sh
python3 neural.py --models Strang-FNO --cases n8 --epochs 2 --output smoke-weights
python3 -m runtime_benchmark.measure --out repeat/runtime
```

Der erste Aufruf trainiert den Hybrid fuer zwei Epochen. Der zweite misst alle 16 Vergleiche einschliesslich beider LBM-Kerne (D2Q5 und D2Q9).

**Acht-Faelle-Matrix, jeweils 456 Einstellungen:** [Historische Vorauflage (222 bestanden)](../../evidence/qss-extension.csv), [Vergleich v9.18 (209 bestanden)](rechenlabor/qss_pruefung/messung/extension.csv), [Buchmatrix v9.19 (224 bestanden)](rechenlabor/qss_pruefung/messung/kontakt_v919/extension.csv). Die vier Primaerdateien liegen unter `rechenlabor/qss_pruefung/messung/kontakt_v919/`. Die Zwischenprobe `c635504` (227 bestanden) ist davon getrennt.

[Neue Skalierungsdaten](rechenlabor/pdes_partitionierung/Skalierung_Messdaten.zip) / [Wiederaufnahme der komponentenweisen QSS-Laeufe](rechenlabor/pdes_partitionierung/QSS34_Fortsetzung.zip)

[PDES und CP2-Vollgitter](rechenlabor/pdes_partitionierung/README.md) enthaelt die gemessenen 1/4/8-Prozessvergleiche, die Quelltexte und die neuen Volllaeufe mit AB2, DOP853, D2Q9 und Gruppen-QSS.

**QSS3/4-Nachtrag:** Der [Vorher-Nachher-Vergleich](rechenlabor/qss_pruefung/messung/taylor_kontakt/README.md) enthaelt die neu gemessenen 120 Konfigurationen. Die urspruenglichen Tabellen und Vollgitterberichte gehoeren weiterhin zum publizierten Messstand v9.19. Zum Nachrechnen des alten Stands den dort genannten Git-Commit auschecken.

Die vier Primaerdateien und der zeilenweise Vergleich mit `c635504` liegen in [kontakt_v919](rechenlabor/qss_pruefung/messung/kontakt_v919). Fuer alle 19 nativen Verfahren sind Mechanismus, Verfahrenseinstieg, zugehoerige Abbildung und analytische Proben im [Methodenregister](rechenlabor/qss_pruefung/messung/kontakt_v919/methodenregister.csv) aufgefuehrt. Fuer die logarithmischen und gruppierten Varianten gibt es eigene Zeilen. Die beiden CSV-Anlagen `qss-extension.csv` und `rk23-devs.csv` in der PDF gehoeren zum damaligen Messstand. Anlagen mit Praefix `Archiv_` und die Uebungen im Wurzelverzeichnis des kompakten Bachelor-Labors dokumentieren fruehere Ausgaben.


## Das vollstaendige Labor oeffnen

Der Workflow **Studienbuch** verwendet fuer das vollstaendige Offline-Labor den Dateinamen `ARGESIM_Rechenlabor_v10_0.zip`. Die folgenden Befehle gelten fuer einen Checkout der publizierten v10.0-Revision mit passendem Buchstand.

```bash
python3 scripts/build_studienbuch.py --check
python3 scripts/build_studienbuch.py --full-lab ARGESIM_Rechenlabor_v10_0.zip
python3 -m zipfile -e ARGESIM_Rechenlabor_v10_0.zip labor
cd labor
python3 pruefen.py
```

[Laborquellen.zip](pakete/Laborquellen.zip?raw=true) liefert Bausteine fuer dieses Offline-Labor. Seine eingebettete Datei `rechenlabor/modaloperator/SHA256SUMS` stammt aus der eigenstaendigen Operatorenstudie. In `Laborquellen.zip` fehlen einige der gelisteten Pfade oder enthalten andere Daten. Fuer die Pruefung der 143 Eintraege das eigenstaendige Operatoren-ZIP entpacken und in `rechenlabor/modaloperator/` den Befehl `sha256sum -c SHA256SUMS` ausfuehren.

Die zehn Feldarchive liegen im Repository unter `pakete/` in nummerierten Teilen. Der Aufbau prueft den SHA-256-Wert jedes zusammengesetzten Archivs. Die Tabellen, Abbildungen und Programme behalten im entpackten Labor ihre urspruenglichen relativen Pfade. Die Python- und C++-Programme, die optionale Bibliotheken oder einen Compiler benoetigen, sind in den jeweiligen Versuchsanleitungen beschrieben.

### Git-Pakete des v11.0-Kandidaten

Die obigen v10.0-Befehle gelten nicht fuer die Kandidatenpakete. Core und Full
verwenden Paketquellen aus `HEAD` und nennen den Quellcommit in `M14_BUILD.json`.

- Core (`--core-lab ZIP`): 7 Standardlabore + 18 Mini-Experimente, mit den benoetigten Feldarchivteilen.
- Full (`--full-lab ZIP`): 20 Standardlabore + 18 Mini-Experimente, mit allen Feldarchivteilen und entpackten historischen Feldpfaden.
- Das Operatoren-ZIP ist die eigenstaendige Vergleichsstudie, weder Core noch Full.

## Kalenderfehler nachvollziehen

Der kleinste positive Binaer64-Wert ist `u = math.ulp(0.0)`. Das Polynom mit den Koeffizienten `[2*u, -3*u, u]` hat die erste positive Nullstelle bei 1. Vor dem Fix meldete der Kalender bei einem Suchhorizont von 3 den Zeitpunkt 1,5. Die stets positive Variante `[3*u, -3*u, u]` hat keinen Meldetermin.

```bash
cd rechenlabor/qss_pruefung
PYTHONPATH=quellen:programme python3 -m unittest -v test_qss_calendar_regressions
```

Im historischen Skalierungsvergleich ergeben die 82 ergaenzenden Vertragsproben dieselbe Ergebnistabelle vor und nach dem Skalierungsfix. Fuer C03, C05, C12, C13 und C21 stimmen in den zwoelf direkten Gegenlaeufen Status, numerischer Score sowie die aufgezeichneten Schritt- und RHS-Zaehler ueberein. Die Laufzeiten stehen separat im jeweiligen Protokoll.

## CoDA-NO: Zwei gekoppelte Diffusionsfelder

Der [Mehrfeldversuch zu Kapitel 9](rechenlabor/codano/README.md) vergleicht FNO und CoDA-NO am selben analytischen Referenzproblem. Das optionale Training laeuft auf der CPU; die Messdaten liegen im vollstaendigen Labor.

## Kavitaet ueber den gesamten Anfahrverlauf

Die [Anleitung](rechenlabor/kavitaet_verlauf/README.md) fuehrt zu den kurzen Regressionstests, den Einzelmessungen fuer drei Reynolds-Zahlen und der getrennt startbaren Vollrechnung.
