# CP2-inspirierter LBM-Cloud-Pilot: 2D gegen 3D

Abgegrenzte Erweiterungsstudie, **keine Reproduktion oder Abnahme des offiziellen CP2-Benchmarks**. Optionale Vertiefung in Band III.5. Es wird nur eine kleine, endliche Quadratkavitaet mit bewegtem Deckel gerechnet.

- **Referenz:** D2Q9, 24 x 24 fluidgefuellte, zellzentrierte Gitterplaetze.
- **Dimensionskontrolle:** D3Q19, 24 x 24 x 13, periodisch in der Tiefenrichtung. Tiefenhomogener Ruhezustand und deckengetriebene Stroemung; bei der Projektion auf die xy-Ebene bilden die summierten D3Q19-Gewichte exakt D2Q9 ab. Das kontrolliert die Implementierungskonsistenz fuer diesen reduzierbaren Fall, nicht die tatsaechliche 3D-Physik.
- **Exploratorischer 3D-Fall:** D3Q19 mit zwei unbeweglichen haftenden Stirnwaenden statt periodischer Tiefe. Schlanke Kavitaet mit Tiefe/Breite 13/24. Unterscheidet sich physikalisch von der 2D-Referenz und vom periodischen Fall.
- **Gleiche Einstellungen:** Re = 24 mit L = 24, U = 0,04, nu = 0,04 und tau = 0,62 in Gittereinheiten; Ma rund 0,0693, isotherme BGK-Kollision, Halfway-Bounce-Back (am Deckel mit Geschwindigkeitskorrektur), 2.400 Schritte, tU/L = 4. Keine Stationaritaets- oder Gitterkonvergenzbehauptung. Kanten-/Eckkonvention ist explizit im Solver (bei einer zugleich den Deckel und die Seitenwand kreuzenden Diagonalen gilt die Deckelkorrektur); drei aeussere Zellen je Seite werden im Deckelprofil ausgespart.
- **Messstellen:** Mittelebene z/L = 6,5/24, stirnwandnahe Ebene z/L = 1,5/24 und erste Zellreihe unter dem Deckel bei y/L = 23,5/24. Gemessen wird (u_x/U), nicht die vorgegebene Deckelgeschwindigkeit; die Deckelschubspannung wird in diesem Piloten nicht ausgewertet. Das Volumenfeld enthaelt auch u_z. Symmetrie kann u_z exakt in der Mitte unterdruecken, deshalb wird sein Maximum im ganzen Volumen ausgewiesen.

Bei den RMS-Werten der Schnittebene gehen alle Zellen und beide
Komponenten einzeln in das quadratische Mittel ein. Die Deckelprofile
verwenden nur die x-Komponente in den 18 inneren Zellen der obersten
Fluidreihe. Beide Fehler sind durch U geteilt.

## Ausfuehrung

Python 3 und NumPy; keine Netzwerkabfragen und keine Pakete aus dem ARGESIM-Repo. Im entpackten Ordner:

```sh
sha256sum -c SHA256SUMS
python3 -B test_bundle.py result
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B run_pilot.py --out result-rerun
python3 -B test_bundle.py result-rerun
```

Der Ausgabeordner darf nicht schon existieren. Kleine Pilot-Konfiguration; der Solver verweigert groessere Laeufe als 40 x 40 x 20 und mehr als 4.000 Schritte. Normierte Felddifferenzen sind als Bruchteile von U angegeben; Prozentwerte mit 100 multiplizieren. Der periodische Vergleich muss an allen drei Zeitpunkten die in config.json definierte Toleranz erfuellen. Gesundheitsschranken sind endliche und positive Populationen/Dichte an den Kontrollpunkten sowie relativer Massendrift <= 10^-9. Das sind keine Validierungsgrenzen fuer den physikalischen 3D-Vergleich.

## Herkunft der Daten

Das urspruengliche Pilotarchiv CP2-LBM-2D-3D-Cloud-Pilot.zip hat den SHA-256
3b5bbd9de8bfce36250958a959290efde4cd858726b2686646eac098cd501c83.
Felder, Parameter und Ergebnis-JSON sind unveraendert. Die Datei
`run_pilot.original.txt` enthaelt den Python-Quelltext des aufgezeichneten
Laufs bytegenau. In `run_pilot.py` entfallen lediglich der ungenutzte
Import von `subprocess` und die nicht verwendete Zuweisung an `dims`.
Der Nachcheck vergleicht beide Fassungen. Er prueft den im mitgelieferten
Ergebnis-JSON vermerkten Hash gegen das Original und bei Neulaeufen
gegen das ausgefuehrte Skript. `test-log.txt` stammt aus dem Pilotarchiv.
Die CSV
ist mit LF gespeichert. Mit CRLF wie im Original ergibt sich der SHA-256
875078209c876e163f658d0cb498828efee1236aa5bbcbe6550c3f88928ab317.
Die lokale Pruefsummenliste gilt fuer diese Fassung. Der Film hat eine
eigene Pruefsummenliste im Verzeichnis `film/`.

## Paketinhalt

- `run_pilot.py`: reproduzierbarer isolierter Solver; `config.json`: unveraenderte Laufparameter.
- `result/results.json`: quantitative Kennwerte, alle Kontrollzeiten, Massendrift, Herkunftshashes sowie Rechenzeit und Speicher-Hoechstwert.
- `result/near_lid_profile.csv`: direkt vergleichbare Profile unter dem Deckel am Endzeitpunkt.
- `result/fields.npz`: Geschwindigkeiten und Dichten fuer alle drei Faelle bei tU/L = 1, 2 und 4. Achsen (x,y[,z],Komponente), physische Koordinate eines Zellzentrums = Index + 0,5 in Gittereinheiten. Drei Feldstaende sind keine fertige Filmsequenz.
- `test_bundle.py`: unabhaengiger Nachcheck gespeicherter Feldarrays, Projektionsgrenzen, Abweichungen und Symmetrie.

Fuer einen belastbaren Folgeschritt: Gitter- und Tiefenkonvergenz, die Kantenbehandlung und ein reales Referenzregime vorab spezifizieren. Der [Vergleichsfilm](film/README.md) visualisiert die Pilotreihe. Die quantitative Pruefung nutzt die gespeicherten Felder. Externe Lesepunkte: [CP2-LBM-Veroeffentlichung](https://www.sne-journal.org/fileadmin/user_upload_sne/SNE_Issues_OA/SNE_33_2/articles/sne.33.2.10646.bncp2.OA.pdf#page=2) und [unabhaengiger 3D-Kavitaetsbenchmark](https://doi.org/10.1016/j.jcp.2004.12.024). Deren Zahlen wurden in diesem kleinen Rechenversuch nicht nachgerechnet.
