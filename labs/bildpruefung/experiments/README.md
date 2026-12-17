# Abbildungen pruefen und nachrechnen

Christian Stenzel * Numerische Simulation dynamischer Systeme * Register und Bildatlas der Druckfassung v9.22

Die Bildnummern, Seiten und Paketpfade in dieser Anleitung beziehen sich auf v9.22, soweit keine andere Ausgabe genannt ist. Die Gesamtausgabe v12.0 hat eine eigene Nummerierung. Beide Pruefwege stehen im letzten Abschnitt. Die Links zu den vier Laboranleitungen gelten im Repository. Die Befehle fuer das entpackte Offline-Paket verwenden Pfade ab Paketstamm.

Abb. 6.9 entsteht aus den Ereigniszahlen und Schnittkarten des [PDES-Labors](../../../docs/lehrbuch/gesamtausgabe/rechenlabor/pdes_partitionierung/README.md). Die Tafeln zu CP-Dynamik entstehen im [Labor fuer CP-Dynamik](../../../docs/lehrbuch/gesamtausgabe/rechenlabor/cp_dynamik/README.md). Der neue Fuehlervergleich und die zwei ergaenzten Tafeln sind im [Revisionslabor](../../../docs/lehrbuch/gesamtausgabe/rechenlabor/revisionspruefung/README.md) beschrieben.

Welche Spuren muss ein Modell hinterlassen, damit eine Abbildung seine Aussage traegt? In C12 verraten die Knicke der Positionsbahnen den Geschwindigkeitsaustausch. Bei der Diode bestimmt erst die Fortsetzung vom Anfangswert, welcher algebraische Ast zum Experiment gehoert. Dieses Labor fuehrt von den Modellparametern ueber die Messdatei zum druckfertigen Bild. Das Abbildungsverzeichnis nennt zu jeder Tafel des Buchs ihre Nummer, Druckseite, Quelldatei, Abmessungen und Pruefsummen. Die zwei abklingenden Sinusanteile im Temperaturfeld gehoeren zu [Abb. 4, S. 11 der 195-seitigen Vorfassung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/d2db4732cf20a491d9a2f13b105ff0392ebf0641/docs/ARGESIM_SOLVER_STUDY.pdf?raw=true#page=11), nicht zur Ausgabe v9.22. [Ihre Formel](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/d2db4732cf20a491d9a2f13b105ff0392ebf0641/docs/ARGESIM_SOLVER_STUDY.pdf?raw=true#page=195) verwendet die erste und dritte Sinusmode. Abb. 1.3 der Ausgabe v9.22 zeigt dagegen die schnellen und langsamen Moden des Euler-Schritts an einem anderen Modell.

## Reproduktion

Im entpackten Gesamtpaket und im eigenstaendigen Rechenlabor gelten dieselben Pfade. Vom Paketstamm aus fuehren die folgenden Aufrufe die Rechnungen aus, zeichnen die neun neuen Abbildungen, erstellen die sechs ueberarbeiteten Bilddateien und pruefen die Ergebnisse.

```sh
python3 -B rechenlabor/bildpruefung/versuche.py
python3 -B rechenlabor/bildpruefung/zeichnen.py
python3 -B rechenlabor/bildpruefung/bestand.py
python3 -B rechenlabor/bildpruefung/test_bilder.py -v
```

Benoetigt werden Python ab 3.10, NumPy, SciPy, Matplotlib, PyMuPDF und fuer zwei ueberarbeitete SVG-Druckvorlagen Inkscape. Die tatsaechlich geprueften Versionen stehen in `umgebung.txt`. Alle Eingabedaten liegen bei. Die wissenschaftlichen Kurven und Kartendaten werden unabhaengig von der PDF-Seitenfolge erzeugt. Das seitenbezogene Verzeichnis enthaelt die 100 Abbildungen der Druckausgabe v9.22. Wer nur ein Teilbild ablesen moechte, findet die neun neuen Druckvorlagen im Ordner `druck/` unter dem Namen `bild_*.pdf`.

| Abbildung | Experiment und Beleg |
|---|---|
| 10.2 | Der ausfuehrbare Ereignis- und Budgetvertrag prueft Abbruch, Beobachtungsfolge, endliche Groessen und den groessten Quotienten. Tests decken die Gleichheit am Budgetrand sowie falsche Kontaktidentitaeten ab. |
| 11.2 | Das C05-Projektmodell in `beispiele/c05.py` liefert die geschlossene Loesung in jedem Modus. Die Zeit wird an den drei Schwellentreffern geteilt. Zustaende stimmen beidseitig ueberein. Rohdaten in `c05_phasen.csv`. |
| 12.3 | Das ereignisdiskrete Projektmodell liefert die Stossfolge. Aus Durchmesser, Anfangsluecke und uebergebenen Geschwindigkeiten werden die physischen Mittelpunkte rekonstruiert. Luecken, Impuls und Energie werden geprueft. Rohdaten in `c12_bahnen.csv`. |
| 13.2 | Die statische Kennlinie und der reduzierte Zeitverlauf mit separat geklammerter Astumkehr stehen in `c21_kennlinie.csv` und `c21_quelle.csv`. Bei effektiv 0,2 V existieren zwei Wurzeln. Die Betriebsspur reicht ueber 500 us. |
| 14.3 | Originale P-Fuzzy-Regel und Originalpflanze mit DOP853 und integriertem Volumensaldo. Gegenprobe an allen 16 Taktenden mit der RK4-Projektintegration. Rohdaten in `c09_takte.csv`. |
| 15.3 | Quelle und Brunnen mit zwei verschiedenen Gitterkonventionen. Gewichtssumme und Schwerpunkt werden fuer beide Orte auf allen sechs Gittern geprueft. Rohdaten in `c19r_projektion.csv`. |
| 16.10 | Neuer D2Q9-Anlauf in `cp2_anlauf.npz` mit allen 17^2 bzw. 257^2 Knoten. Die neun Populationen und das Ausgabefeld des groben Gitters werden gegen das skalare Projektmodell geprueft. Die unteren Fehlerkarten stammen aus gepaarten Referenz- und Vorhersagefeldern der bestehenden Studie in `../cp2_operatoren/messung/kavitaet_felder.npz`. |
| 18.2 und 18.3 | `daten/qss-extension.csv` ist die unveraenderte Messquelle. Jede feste Kombination von Methode und Quantenfaktor bleibt eine eigene Konfiguration. `456_arbeit_fehler.csv` enthaelt Status, Medianlaufzeit, Score und Zugehoerigkeit zur Front. `57_leistungsprofile.csv` enthaelt die Stuetzstellen der rechtsstetigen Treppenfunktionen. |

Saemtliche hier genannten neuen Messdateien stehen unter `messung/`. Der Diagrammcode verwendet fuer Gebietsgrenzen, Kurven, Texte und Markierungen Vektoren. Fuer tatsaechlich rasterfoermige Felder speichert er die Farbwerte in einer Bildflaeche. Am Originalprofil 16.6 liegen die historischen Kurven als Vektorgrafik mit eigenem Druckoriginal vor. Der Reproduktionsschritt fuegt darueber die beiden Ueberschriften hinzu. Bei 16.8 werden Profilkurven und Ghia-Punkte aus dem Feldarchiv mit derselben Achsenkonvention neu gezeichnet.

## Was die Vergleiche tragen

456 archivierte Laufzeiten wurden neu ausgewertet. Der Zeitfaktor im Leistungsprofil bezieht sich ausschliesslich auf bestandene Messungen desselben Modellfensters. Bei null bestandenen Laeufen in C05 bleibt der Zeitfaktor undefiniert. Das Fenster bleibt im Nenner der Abdeckung. Die Pareto-Front enthaelt auch nichtdominierte Punkte oberhalb des Fehlerbudgets. Die Zeitmessungen stammen vom urspruenglichen Rechner. Die neue Auswertung wiederholt die Erhebung dieser Laufzeiten nicht. Das Zeitprofil folgt Dolan und More (2002), DOI 10.1007/s101070100263.

Die kleineren D2Q9-Karten in 16.1 und 16.4 geben die Originaldaten wieder. In 16.10 zeigen A und B denselben fruehen dimensionslosen Zeitpunkt. C und D stammen aus einer anderen Studie und zeigen je einen Fehler gegen die zugehoerige Feldreferenz. Die 421^2-Referenz hatte ihr Abbruchkriterium fuer Stationaritaet noch nicht erreicht.

## Druckausgabe und Bildatlas kontrollieren

### Gesamtausgabe v12.0

Legen Sie die zusammengehoerigen Dateien `docs/ARGESIM_SOLVER_STUDY.pdf` und `docs/ARGESIM_Buchstand.json` aus v12.0 im passenden Repository-Stand bereit. Starten Sie im Repository-Stamm mit Python ab 3.10 und den Poppler-Werkzeugen `pdftotext` und `pdfinfo` im Suchpfad.

```sh
python3 -B -m unittest tests.test_cp2_pdes_lab.Cp2PdesLabTests.test_figure_register_works_in_a_repository_checkout
```

Der Test vergleicht den SHA-256-Wert der PDF mit dem Manifest. Er prueft die Nummern und die Reihenfolge der 127 Bildunterschriften einschliesslich der 20 eingebetteten Atlasbilder. Dazu gleicht er die physischen Seiten mit den Kapitelgrenzen und den PDF-Sprungzielen ab. Bildinhalt und Lesbarkeit muessen gesondert geprueft werden.

### Historische Druckfassung v9.22

Verwenden Sie `buchatlas.py` nur mit der zum historischen Verzeichnis passenden Buch-PDF v9.22. Ersetzen Sie im folgenden Aufruf den Beispielpfad durch den Pfad zu dieser PDF. Im Repository-Stamm liest der Pruefer die historischen Vektorgrafiken aus `docs/lehrbuch/gesamtausgabe/druck/Druckabbildungen.zip`.

```sh
python3 -B docs/lehrbuch/gesamtausgabe/rechenlabor/bildpruefung/buchatlas.py /pfad/zur/v9.22/druck/buch.pdf
```

Im vollstaendigen Offline-Paket v9.22 liest derselbe Pruefer die ausgepackten Dateien unter `druck/`. Der folgende Aufruf ab Paketstamm prueft die 100 Bildnummern, Seiten und Pruefsummen und erzeugt den Bildatlas erneut. Legen Sie die passende Buch-PDF unter dem angegebenen Namen in den Paketstamm oder geben Sie ihren Pfad an. Fuer die Verzeichnisseiten verwendet der Bildsatz die DejaVu-Schriften in der Standardinstallation von Debian. Ohne die Option `--atlas` fuehrt das Programm nur die Pruefung aus.

```sh
python3 -B rechenlabor/bildpruefung/buchatlas.py lehrbuch_numerische_simulation.pdf --atlas Mein_Bildatlas.pdf
```

Die 57 Vektorlinien von Abb. 18.3 werden im [Druckfahnenversuch](../../../docs/lehrbuch/gesamtausgabe/rechenlabor/revisionspruefung/README.md) zusaetzlich direkt gegen die Laufzeiten des Archivs geprueft. In Abb. 9.4 ist die Flussprojektion die mittlere der drei Balkenreihen.

Die Abbildungen 16.15-16.18 lassen sich im [Skalierungslabor](../../../docs/lehrbuch/gesamtausgabe/rechenlabor/pdes_partitionierung/skalierungsanalyse/README.md) aus den archivierten Laufzeiten neu zeichnen.
