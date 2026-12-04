# CP2-Kavitaet * Vom Endfeld zum geprueften Anfahrverlauf

Die Versuche behandeln die anlaufende Deckelkavitaet mit festem Deckeltempo U = 0,1. Auf 257 x 257 Knoten erreicht der D2Q9-Vergleich nach 350 000 Takten die dimensionslose Zeit 136,71875. Die sieben veroeffentlichten Zeitkerne wurden jeweils direkt und mit Grobgitterkorrektur ausgewertet. Hinzu kommen ein frei laufender gelernter Zeitschritt, Interpolationskontrollen und zwei Kombinationen aus feiner Gitterrechnung und gelernter Spaetphase. Alle Modellgewichte stammen aus dem bestehenden Vollgitterlabor. Der Pruefaufruf kontrolliert die SHA-256 jeder Eingabedatei.

## Einstieg

Die kurze Pruefung verwendet Linux, Python ab 3.10, NumPy, SciPy und g++ mit OpenMP. Gemessen wurde mit Python 3.12.14, NumPy 2.3.5 und SciPy 1.17.0. Im Repository oder im entpackten vollstaendigen Offline-Labor in den Ordner `rechenlabor/kavitaet_verlauf` wechseln und ausfuehren.

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

Die zwoelf Regressionstests kompilieren den Referenzkern, fuehren einen kleinen Gitterlauf aus, vergleichen mit einer unabhaengig geschriebenen NumPy-Kollision, laden reale Gewichte und pruefen die Fehlerkriterien aus den mitgelieferten Messdaten. Die grosse Messkampagne startet ausschliesslich durch den folgenden ausdruecklichen Aufruf. Etwa 3 GB freier temporaerer Plattenplatz und ein Rechner mit mindestens 2 GB verfuegbarem Arbeitsspeicher werden empfohlen. Beide Zielverzeichnisse muessen neu oder leer sein.

```bash
python reproduce.py --full --raw /tmp/cp2-roh-neu --results /tmp/cp2-messung-neu
```

Jeder Prozess hat eine eigene Laufzeitgrenze. Die Standardgrenze fuer einen einzelnen 257er Referenzlauf betraegt acht Minuten. `--cpu NUMMER` bindet den Wiederholungslauf auf Wunsch an eine erlaubte logische CPU. Die gespeicherten Zeitmessungen beschreiben den verwendeten Linux-Host. Bei anderer Auslastung und anderer Hardware aendern sie sich. Kleine Abweichungen der Gleitkomma-Ergebnisse sind bei anderer Software oder Architektur zu erwarten.

## Welche Daten fliessen in die Prognose ein?

- Die 14 Zeitkernmodelle verwenden die unveraenderten Hauptreihen-Gewichte des Rechenlabors. Die Trainings-Reynolds-Zahlen sind 650, 750, 850, 950, 1050, 1150, 1250 und 1350. Die Auswahl der Regularisierung nutzte 900 und 1100. Das urspruengliche Zeitraster hatte 37 Ausgaben, davon 34 im Training. Bei der Auswertung auf Re = 1000 sind 278 der 315 positiven Zeiten neu gegenueber allen 37 Zeiten. Die Messung bei Takt 4, 8 und 12 liegt vor der ersten Trainingszeit 16. Der grosse direkte Fourier-Fehler bei Takt 28 liegt innerhalb des zeitlichen Trainingsbereichs.
- Der neue Zeitschrittoperator nutzt die vorhandenen 24 raeumlichen POD-Moden und ausschliesslich hochaufgeloeste Bahnen bei Re = 950 und 1050 fuer das Training seiner Ausgabematrizen. Die 158 positiven Stuetzzeiten plus t = 0 ergeben je 470 Uebergaenge. Die drei im Buch verdeckten Zeiten bleiben aus dieser Anpassung ausgeschlossen. Die Zufallsmerkmale sind fest, Breite 64, Ridge-Parameter 0,01. Der freie Lauf verwendet nach dem Start die eigenen Zustaende. Die separat mit `one_step_reset` bezeichnete Einzelschrittdiagnose setzt den projizierten Referenzzustand vor jedem Schritt ein. Die beiden `pod_oracle`-Zeilen sind Projektionen der bekannten Loesung auf die jeweilige Basis und messen die bestmoegliche raeumliche L?-Anpassung im Innenfeld.
- Die lineare Interpolation in Re greift auf die zwei zusaetzlichen Nachbarlaeufe zu. `interpolation_same_time` erhaelt ihre Felder genau zu allen Zielzeiten, `interpolation_sparse_time` nur zu den 158 positiven Stuetzzeiten und t = 0. Beide Varianten verwenden ausschliesslich die benachbarten Reynolds-Zahlen als Eingang.
- Die feste abrupte Umschaltung wurde anhand von Re = 1000 gewaehlt und anschliessend bei Re = 975 geprueft. Das Ueberblendungsfenster fuer die glatte Variante wurde nach der Messung des Sprungs und vor der ersten Referenzrechnung bei Re = 1025 festgelegt. Bei der anschliessenden Anwendung werden das jeweils feine und grobe D2Q9-Modell aus der Ruhe gestartet. Das feine Gitter wird bis zur letzten benoetigten Ausgabe mit positivem Feingittergewicht integriert. Die Grobgitterkorrektur erhaelt ausschliesslich Zeit, Reynolds-Zahl und das eigene 65er-Grobfeld. `switch_protocol.json` und `smooth_protocol.json` enthalten die beiden vorab festgelegten Versuchsregeln.

## Messergebnisse lesen

| Datei unter `results/` | Inhalt |
| --- | --- |
| `verlauf.csv`, `vergleich.csv` | Alle 14 eingefrorenen Modelle, freier Zeitschritt und Kontrollen bei Re = 1000. Jeder Lauf hat einen absoluten Starttest und 315 positive Pruefzeiten. |
| `switch_verlauf.csv`, `switch_vergleich.csv`, `switch_fenster.csv`, `switch_viertaktschritt.csv` | Abrupte Umschaltung und Fehler beim ersten Zustandszuwachs. |
| `smooth_verlauf.csv`, `smooth_vergleich.csv`, `smooth_fenster.csv` | Ueberblendung fuer drei Reynolds-Zahlen. Zwei Fenster mit je 64 Vier-Takte-Intervallen ergaenzen die Hauptserie. Zusammen gibt es 442 unterschiedliche positive Pruefzeiten je Fall. |
| `smooth_alle_knoten.csv` | Zusaetzliche Auswertung einschliesslich der Randknoten zu den 315 Hauptzeiten. Sechs Ausgaben je Fall ueberschreiten dann das lokale Budget. |
| `timing_*.json`, `paired_1025.json` | Warme Online-Wand- und Prozesszeiten. Gleiche Ausgabearrays in RAM, gleiche Ausgabegenauigkeit (float64), eine logische CPU je Lauf. Die separate Sandwichmessung bei Re = 1025 folgte nach allen anderen Solverlaeufen dieser Studie. |
| `n257_re*.csv`, `n65_re*.csv` und zugehoerige JSON | Fortschritt, Dichten und Laufzeiten der separaten Referenz- und Nachbarrechnungen mit Dateiausgabe. |
| `reference_check.json`, `design.json`, `stepper.npz` | Gegenrechnung, Pruefplan und angepasste Gewichte des reduzierten Zeitschrittoperators. |

`rel` ist der relative Vektor-L?-Fehler als Verhaeltnis. `0.01` entspricht 1 %. `max_U` ist der groesste lokale euklidische Vektorfehler in Einheiten von U. Beide Groessen beziehen sich in den Haupttabellen auf die 255 x 255 inneren Knoten. Am Anfang ist die Referenznorm null, deshalb bleibt das relative Feld leer. Die Randreihe vergleicht die gespeicherten makroskopischen Geschwindigkeiten mit derselben Deckelvorschrift. Eine Vier-Takte-Differenz hat andere Einheiten und eine andere Bezugsnorm als das Feld. `delta_rel` bezieht sich auf die Referenzaenderung im gleichen Intervall. `space_time_rel` integriert die quadrierten Feldnormen auf der nichtaequidistanten Zeitachse mit der Trapezregel.

## Buch und Herkunft

[Kapitel 16](../../kapitel/16.md#verlauf-pruefung) enthaelt die Herleitung und die Abbildungen 16.19 und 16.20. Der Grafiktest prueft Farbe und Strichart fuer den abrupten und den gleitenden Wechsel am Anfang und am Ende des Uebergangsfensters. Mit der Matplotlib-Version der Druckausgabe lassen sich beide Vektorgrafiken aus den archivierten Pruefzeiten neu erzeugen.

```bash
python -m pip install matplotlib==3.10.8
python -B src/test_figures.py -v
python -B src/figures.py results /tmp/cp2-abbildungen
```

Im Checkout liest `src/eingaben.py` die Eingaben aus `../../pakete/`. Im entpackten vollstaendigen Labor stammen dieselben Dateien aus `../kavitaet_vollgitter/`. Wer das kompakte Bachelor-ZIP verwendet, gibt beim Test zusaetzlich `--input-archive /pfad/zum/vollstaendigen_labor.zip` an. Im Repository erzeugt `python scripts/build_studienbuch.py --full-lab /tmp/cp2-voll.zip` dieses Archiv. Das kompakte ZIP enthaelt alle Auswertungen und die Messdaten dieser Studie.

Die 23 SHA-256-Werte in `eingaben.json` identifizieren Quellkern, Stuetzzeiten, raeumliche Basen, Gewichte und archivierte Referenzen. Der unveraenderte D2Q9-Kern hat SHA-256 `19af37840e3a86d8f9938af78d8277bc8e857314dfe034162e85f8fca2dc8de5`. Der RAM-Treiber benutzt dessen Kollisions- und Randfunktionen. Die Tests pruefen die sieben archivierten Vollgitterfelder sowie fruehe Schritte gegen eine eigenstaendige NumPy-Implementierung.
