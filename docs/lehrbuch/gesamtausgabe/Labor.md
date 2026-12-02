# Rechenlabor zur Gesamtausgabe v9.22

Die Studie zu zwei Diffusionsfeldern vergleicht Modaloperator, FNO, UNO, CoDA-NO, Hybridmodelle und D2Q5-LBM. [Kapitel 9.44](kapitel/09.md#druck-modal-studie) · [Studienlabor, Trainingszustände und Laufbefehle](rechenlabor/modaloperator/README.md) · [Gemessene Gesamtzeiten mit LBM](rechenlabor/modaloperator/results/runtime/total_jobs.csv) · [Eigenständig ausführbares Operatorenlabor als ZIP](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/raw/refs/heads/main/docs/ARGESIM_Operatoren_Vergleichsstudie.zip)

Das Operatoren-ZIP enthält die vollständige Studie mit 42 Netzzuständen und beiden LBM-Kernen. Nach dem Entpacken beginnt der Versuch in `rechenlabor/modaloperator/README.md`. Wer mit dem Bachelor-Rechenlabor arbeitet, entpackt beide ZIP-Dateien in dasselbe Verzeichnis. Das vollständige Offline-Labor enthält bereits beide Teile.

**Acht-Fälle-Matrix, jeweils 456 Einstellungen:** [Historische Vorauflage (222 bestanden)](rechenlabor/qss_pruefung/vorher/qss-extension.csv), [Vergleich v9.18 (209 bestanden)](rechenlabor/qss_pruefung/messung/extension.csv), [aktuelle Buchmatrix (224 bestanden)](rechenlabor/qss_pruefung/messung/kontakt_v919/extension.csv). Die vier Primärdateien liegen unter `rechenlabor/qss_pruefung/messung/kontakt_v919/`. Die Zwischenprobe `c635504` (227 bestanden) ist davon getrennt.

[Neue Skalierungsdaten](rechenlabor/pdes_partitionierung/Skalierung_Messdaten.zip) · [Wiederaufnahme der komponentenweisen QSS-Läufe](rechenlabor/pdes_partitionierung/QSS34_Fortsetzung.zip)

[PDES und CP2-Vollgitter](rechenlabor/pdes_partitionierung/README.md) enthält die gemessenen 1/4/8-Prozessvergleiche, die Quelltexte und die neuen Vollläufe mit AB2, DOP853, D2Q9 und Gruppen-QSS.

**QSS3/4-Nachtrag:** Der [Vorher-Nachher-Vergleich](rechenlabor/qss_pruefung/messung/taylor_kontakt/README.md) enthält die neu gemessenen 120 Konfigurationen. Die ursprünglichen Tabellen und Vollgitterberichte gehören weiterhin zum publizierten Messstand v9.19. Zum Nachrechnen des alten Stands den dort genannten Git-Commit auschecken.

Die vier Primärdateien und der zeilenweise Vergleich mit `c635504` liegen in [kontakt_v919](rechenlabor/qss_pruefung/messung/kontakt_v919). Für alle 19 nativen Verfahren sind Mechanismus, Verfahrenseinstieg, zugehörige Abbildung und analytische Proben im [Methodenregister](rechenlabor/qss_pruefung/messung/kontakt_v919/methodenregister.csv) aufgeführt. Für die logarithmischen und gruppierten Varianten gibt es eigene Zeilen. Die beiden CSV-Anlagen `qss-extension.csv` und `rk23-devs.csv` in der PDF gehören zum aktuellen Messstand. Anlagen mit Präfix `Archiv_` und die Übungen im Wurzelverzeichnis des kompakten Bachelor-Labors dokumentieren frühere Ausgaben.


## Das vollständige Labor öffnen

Beim GitHub-Actions-Lauf **Studienbuch** entsteht die Datei `ARGESIM_Rechenlabor_v9_22.zip` mit allen Quelltexten, Modellgewichten, Feldmessungen und Druckvorlagen. Sie lässt sich auch aus einem Checkout der veröffentlichten Revision mit der Python-Standardbibliothek erzeugen.

```bash
python scripts/build_studienbuch.py --check
python scripts/build_studienbuch.py --full-lab ARGESIM_Rechenlabor_v9_22.zip
python -m zipfile -e ARGESIM_Rechenlabor_v9_22.zip labor
cd labor
python pruefen.py
```

Die zehn Feldarchive liegen im Repository unter `pakete/` in nummerierten Teilen. Der Aufbau prüft den SHA-256-Wert jedes zusammengesetzten Archivs. Die Tabellen, Abbildungen und Programme behalten im entpackten Labor ihre ursprünglichen relativen Pfade. Die Python- und C++-Programme, die optionale Bibliotheken oder einen Compiler benötigen, sind in den jeweiligen Versuchsanleitungen beschrieben.

## Kalenderfehler nachvollziehen

Der kleinste positive Binär64-Wert ist `u = math.ulp(0.0)`. Das Polynom mit den Koeffizienten `[2*u, -3*u, u]` hat die erste positive Nullstelle bei 1. Vor dem Fix meldete der Kalender bei einem Suchhorizont von 3 den Zeitpunkt 1,5. Die stets positive Variante `[3*u, -3*u, u]` hat keinen Meldetermin.

```bash
cd rechenlabor/qss_pruefung
PYTHONPATH=quellen:programme python -m unittest -v test_qss_calendar_regressions
```

Im historischen Skalierungsvergleich ergeben die 82 ergänzenden Vertragsproben dieselbe Ergebnistabelle vor und nach dem Skalierungsfix. Für C03, C05, C12, C13 und C21 stimmen in den zwölf direkten Gegenläufen Status, numerischer Score sowie die aufgezeichneten Schritt- und RHS-Zähler überein. Die Laufzeiten stehen separat im jeweiligen Protokoll.

## CoDA-NO: Zwei gekoppelte Diffusionsfelder

Der [Mehrfeldversuch zu Kapitel 9](rechenlabor/codano/README.md) vergleicht FNO und CoDA-NO am selben analytischen Referenzproblem. Das optionale Training läuft auf der CPU; die Messdaten liegen im vollständigen Labor.

## Kavität über den gesamten Anfahrverlauf

Die [Anleitung](rechenlabor/kavitaet_verlauf/README.md) führt zu den kurzen Regressionstests, den Einzelmessungen für drei Reynolds-Zahlen und der getrennt startbaren Vollrechnung.
