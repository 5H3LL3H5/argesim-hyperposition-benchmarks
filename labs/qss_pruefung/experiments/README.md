# QSS-Prueflabor zur Ausgabe v9.19

**Acht-Faelle-Matrix, jeweils 456 Einstellungen:** [Historische Vorauflage (222 bestanden)](vorher/qss-extension.csv), [Vergleich v9.18 (209 bestanden)](messung/extension.csv), [aktuelle Buchmatrix (224 bestanden)](messung/kontakt_v919/extension.csv). Die vier Primaerdateien liegen unter `messung/kontakt_v919/`. Die Zwischenprobe `c635504` (227 bestanden) ist davon getrennt.

Der Kalenderstand `3e7c1a0` entscheidet mehrdeutige Kontakte am tatsaechlich dargestellten Segment. Das Experiment mit ganzzahligen Koeffizienten meldet die doppelte Nullstelle bei 1/5. Bei den einzeln gerundeten Binaer64-Koeffizienten derselben normierten Formel meldet es die einzige positive Wurzel nahe 0,7. Diese Unterscheidung gilt auch fuer die Interpretation numerisch geschaetzter Taylor-Daten.

Die aktuellen Primaerprotokolle, alle 82 erfolgreichen Vertragsproben, zwoelf 45-Sekunden-Gegenlaeufe, beide Vollgitter-Segmentpruefungen und der [paarweise Vergleich](messung/kontakt_v919/vergleich.csv) stehen in `messung/kontakt_v919/`. Vom entpackten Labor stellt `python kontaktvergleich.py` den Vergleich aus den vier Primaerpaaren wieder her. Die vier Matrizen wurden auf identischen Einstellungsschluesseln geprueft. 34 Statuspaare enthalten einen Wechsel zu oder von einer Zeitueberschreitung. 121 von 1.272 beidseitig protokollierten Fehlerwerten unterscheiden sich. Die Basisreihe benutzt einen Rohfehler mit fallbezogener Einheit, die uebrigen Reihen einen normierten Score.

In der Kavitaet wurden 221 Klein- und Kurzzeitversuche wiederholt. Alle 198 vollstaendigen Feldverlaeufe und alle 19 Quantisiererkontrollen wurden aus den gespeicherten Feldern geprueft. Auf dem Vollgitter wurden die 19 Einzelkalender in drei Anordnungen ausgefuehrt, dazu vier CQSS-Rasterverschiebungen. Das vollstaendige Labor enthaelt Messfelder und Zeitprotokolle. Spaetere Vergleiche mit D2Q9 und Operatoren verwenden die archivierten unabhaengigen Referenzen.

Das vollstaendige Methodenregister der aktuellen Wiederholung liegt unter [messung/kontakt_v919/methodenregister.csv](messung/kontakt_v919/methodenregister.csv). Die folgenden Abschnitte beschreiben die aelteren Vergleiche und die Versuchsbefehle. Die vier Studienprogramme und die dort festgelegten Quanten und Fenster gelten auch fuer die aktuelle Wiederholung.

# QSS-Verfahrenspruefung zur Gesamtausgabe v9.18

## Welcher Code wurde geprueft?

Der Buchstand v9.17 enthaelt die nativen ARGESIM-Implementierungen in Python. Die identischen Ausgangsdateien fuer `_polynomial.py`, `qss.py` und `advanced_qss.py` sind unter `vorher/` archiviert. Die Korrektur steht in `quellen/argesim_benchmarks/solvers/`. In den nativen Klein- und Vollgitteradaptern und im Projektteil der Messplanung wurden dieselben drei Dateien ersetzt. Eine Aenderung an der gemeinsamen Polynomroutine erreicht auch die Lokalisierung von Ereignissen im hybriden Treiber. Die Wiederholung verwendet deshalb auch die klassischen Kontrollrechnungen. Die D2Q9-Streaming-Kollision, der separate C++-Gruppenkalender, AB2 und die bereits trainierten Operatorgewichte besitzen andere Rechenpfade.

1. **QSS3/4 und weitere Benutzer der gemeinsamen Wurzelsuche.** Die Suche isoliert die frueheste positive Wurzel zwischen den Extremstellen in physikalischer Zeit. Horner-Auswertung und der lokale Massstab der einzelnen Terme entscheiden bei Beruehrung ueber das Residuum. Eine Wurzel im Startpunkt kann neben einer weiteren positiven Wurzel existieren. Die grosse Restzeit bis zur Endzeit darf die fruehe Wurzel nicht ausloeschen.
2. **QSS1 und CQSS1.** Zeitnaehe allein konnte bei sehr schnellen Komponenten einen Zustand an eine entfernte Zellgrenze versetzen. Die Ereignisgruppe beruecksichtigt jetzt zusaetzlich den im Zeitabstand moeglichen Zustandsweg und das Rundungsmass am Zustand.
3. **QSS2.** Eine negative quadratische Wurzel dicht vor dem Segmentstart liess sich zuvor als Nulltermin auswaehlen. Zulaessig sind reelle Kandidaten im Vorwaertsintervall. Der Test mit konstanter Beschleunigung prueft die erste positive Zeit unabhaengig von der spaeteren numerischen Differentiation.
4. **Taylorableitungen der Familie hoeherer Ordnung.** Bei konstantem, grossem rechten Vektor ist jede hoehere Ableitung null. Bei der Differenzenbildung wird zuerst der Wert im Zentrum abgezogen. Der konstante Koeffizient wird direkt uebernommen. Das verhindert kuenstliche Kruemmung in der analytischen Geraden.

## Rechenstand der Veroeffentlichung

Die 1.513 Vergleichszeilen und ihre Laufzeiten stammen vom Kalenderstand `d656b6f`. Dessen Polynomroutine liegt in `vorher/PR82_d656b6f/_polynomial.py`. Fuer eine Wiederholung exakt dieses Messstands kann man sie in einer separaten Laborkopie anstelle von `quellen/argesim_benchmarks/solvers/_polynomial.py` verwenden. Die veroeffentlichte Solverfassung `c635504` skaliert winzige Koeffizienten vor der Auswertung mit einer gemeinsamen Zweierpotenz. Die gezielten Tests enthalten ein subnormales Polynom mit zwei Nullstellen, eine stets positive Parabel und den GitHub-Gegenfall mit der ersten Nullstelle bei rund 1e100. Bei gemischten Exponenten kann ein Koeffizient nach der Skalierung subnormal bleiben. In diesem Fall wertet der Solver die Vorzeichen als exakte dyadische Brueche aus. Die zugehoerigen Gegenlaeufe sind separat unter `messung/gegenlauf_skalenfix.jsonl` dokumentiert.

### Vollstaendiger Gegenlauf auf dem ueberprueften Solver

Die vier Originalprotokolle wurden mit denselben Verfahren, Fallfenstern, Quanten, Wiederholungszahlen und Zeitlimits auf `c635504` erneut ausgefuehrt. Die Basismatrix umfasst 399 Einstellungen, die Erweiterung 456, die Auswahlstudie 520 und die RK23-Reihe 138. Unter den 1.513 Einstellungen liegen alle 120 QSS3/4-Konfigurationen der vier Reihen. Die CSV verknuepft beide Staende ueber Reihe, Fall, Verfahren und Einstellung. [Gepaarte Ergebnisse](messung/skalenfix_c635504/skalenvergleich.csv) * [Anzahlen und SHA-256-Werte der Quelldateien](messung/skalenfix_c635504/skalenvergleich.json)

Bei 1.378 Einstellungen blieb der Status gleich. Fuer 1.176 Paare liegt beidseitig ein numerischer Fehlerwert vor. Alle 1.176 Werte und alle beidseitig protokollierten Arbeitszaehler stimmen ueberein. Die 135 Statuswechsel betreffen fruehere Zeitueberschreitungen. Der neue Lauf meldet fuer 68 dieser Einstellungen einen bestandenen Versuch, fuer 43 eine verfehlte Genauigkeit, fuer 14 einen Solverfehler und fuer zehn eine abweichende Ereignisfolge. Bei QSS3/4 sind alle 92 beidseitig vorhandenen Fehlerwerte gleich, fuenf Konfigurationen wechseln aus dem Zeitlimit. Die Zeitlimits messen die verstrichene Zeit und reagieren auf die Rechnerlast.

## Primaerbelege und Wiederholung

Die Skripte verwenden Python, NumPy und SciPy. Matplotlib wird fuer Abbildungen benoetigt. Der vollstaendige CP2-Lauf benoetigt ausserdem den im Kavitaetenlabor angegebenen C++20-Compiler und fuer die Vollgitter-Poissongleichung FFTW. Die Umgebungsangaben in den JSON-Dateien beschreiben den vermessenen Rechner. Die ausgewiesenen Medianzeiten sind bei gleichzeitig laufenden Auftraegen entstanden. Vergleiche der schnellsten Konfiguration sind vom Zeitlimit und der Rechnerlast abhaengig.

Vom hier entpackten Verzeichnis aus koennen die jeweiligen Reihen wie folgt gestartet werden. Die Originaleingaben und Quanten einschliesslich der klassischen Kontrollen sind in den Studienprogrammen bzw. im Index festgelegt.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$PWD/quellen:$PWD/quellen/tests:$PWD/programme"
python -m unittest test_advanced_qss test_backward_and_log_qss test_hybrid_runtime test_mixed_qss test_qss_devs_trace test_qss_solver test_root_solver test_runtime test_solver_selection test_convergence test_cifasis_oracle test_qss_calendar_regressions
lauf="$PWD/mein_lauf"
mkdir -p "$lauf"
python programme/vertrag.py quellen "$lauf/vertragsproben.csv" > "$lauf/vertragsproben.json"
python programme/regression.py ../kavitaet_vollgitter > "$lauf/nullstellen.json"
python programme/baseline.py quellen "$lauf" --workers 6
python quellen/benchmarks/benchmark_solver_extension.py --output "$lauf/extension.csv" --repeat 3 --timeout 2
python quellen/benchmarks/benchmark_solver_selection.py --profile selection --output "$lauf/selection.csv" --repeat 3 --timeout 2
python quellen/benchmarks/benchmark_solver_selection.py --profile rk23 --output "$lauf/rk23.csv" --repeat 3 --timeout 2
python programme/gegenlauf.py v917 --output "$lauf/gegenlauf_v917.jsonl"
python programme/gegenlauf.py v918 --output "$lauf/gegenlauf_skalenfix.jsonl"
python programme/skalenvergleich.py --repeat-dir "$lauf"
```

`messung/revisionsvergleich.csv` verbindet alle 1 513 Konfigurationen ueber Fall, Verfahrensnamen und Einstellung. Die Basisreihe besitzt ein anderes Fallkollektiv und eigene Fehlergroessen. Die 520er-Reihe enthaelt acht C-Fenster sowie fuenf weitere Testsysteme. Die acht Entscheidungen in Kapitel 18 verwenden ausschliesslich die acht C-Fenster und deren 17 gemeinsame Einstellungen. Der erweiterte C05-Versuch und die vier QSS3/4-Vergleichsfaelle mit 45 s je Integration sind als gesonderte Laeufe mit einem Einmesslauf und einer Zeitmessung gekennzeichnet.

`messung/vertragsproben*.csv` enthalten 82 zusaetzliche Aufrufe pro Solverstand. Geprueft wurden konstante Loesungen, gleichfoermige Bewegung, zwei Quanten am gekoppelten gedaempften Oszillator und gezielte Grenzfaelle. `messung/nullstellen.json` dokumentiert ausserdem 25 fest vorgegebene, 400 aus bekannten Faktoren generierte Polynomfaelle, die zusaetzliche Startwurzelprobe und acht Integrationen. Eine bestandene Probe ist Evidenz fuer den geprueften Eingang. Insbesondere ersetzt sie keinen allgemeinen Nachweis der Stabilitaet oder Ordnung einer Implementierung.

`programme/kleinserie.py KLEINLABOR quellen/kleinserie.json` wiederholt alle Kleinserieneinstellungen im separaten Kavitaetenlabor. Die Skripte `quantisierer.py`, `erweiterte_grenzen.py`, `kontrollfelder.py` und `zeiten.py` dort wiederholen die zusaetzlichen Fall- und Zeitreihen. Nach `auswerten.py` und `pruefen.py` stehen die aus den gespeicherten Feldern neu berechneten Fehler bereit. `programme/kavitaet_neu.py ../kavitaet_vollgitter ROHDATEN LOGVERZEICHNIS --workers 9` erfasst die 19 Einzelkalender, 19 Galerkinlaeufe, 19 dynamischen Korrekturen und vier Verschiebungen des CQSS1-Rasters. Die Rohdaten lassen sich mit dem Wiederholungsskript des Vollgitterlabors erzeugen. Mit `segmentpruefung.py` und `gittertakte.py` lassen sich die tatsaechlich abgeschlossenen QSS3/4-Segmente und die ersten vier Gittertakte separat auswerten.

Die fuenf Vektorgrafiken in Kapitel 6 sind eigene Ableitungen aus den angegebenen Formeln und protokollierten Solverlaeufen. `programme/methodenbilder.py` erzeugt beide Druckformate und die Kurvendaten. QSS4 und mLIQSS3 bezeichnen die jeweiligen Projektausfuehrungen. Die externen CIFASIS-Spuren sind archivierte Vergleichsdaten. Im Rahmen dieser Wiederholung wurde kein externer CIFASIS-Solver installiert und neu gestartet.

Die Originalarbeiten zu [QSS3](https://usuarios.fceia.unr.edu.ar/~kofman/files/lsd0502.pdf), [CQSS/BQSS](https://doi.org/10.1177/0037549711403645), [mLIQSS](https://doi.org/10.1177/0037549718766689) und [verallgemeinerten LIQSS-Familien](https://doi.org/10.1007/s40314-026-03858-3) dokumentieren die Verfahrensideen. Die Abbildungen 1 und 2 der Arbeit zu CQSS/BQSS zeigen am selben Beispiel die beiden Meldesignale und ihre stark unterschiedlichen Zeitskalen. Abbildungen 6.3-6.7 im Buch beziehen sich durchgehend auf die dort angegebenen Lehrmodelle.
