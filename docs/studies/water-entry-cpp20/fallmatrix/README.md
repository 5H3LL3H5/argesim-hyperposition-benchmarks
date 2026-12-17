## M51 – Fallgenaue Eingabematrix B-I/B-II

Quellenkürzel: **B** = Truscott–Techet, *A spin on cavity formation*,
[DOI 10.1063/1.3272264](https://doi.org/10.1063/1.3272264), insbesondere
S. 121703-1, Abb. 1 und S. 121703-2. **A** = Truscott–Aristoff–Techet,
[Dynamics of Water Entry](https://arxiv.org/abs/0810.1888). **Cornell** =
[Medienarchiv](https://ecommons.cornell.edu/entities/publication/14451714-8df3-4666-bc62-7ce7d4ca509f);
Beobachtungen und Audit stehen in `cpp-aufprallkern/media-audit/`.
Die Quelle für die gerundete Referenz-Oberflächenspannung ist
[IAPWS](https://iapws.org/public/documents/CH-L9/Surf-H2O-2014.pdf).

B spezifiziert die Fallparameter, aber nicht die exakte Zuordnung der
in Cornell kodierten Bilder zu Kamera und Versuchslauf. A kann diese
Lücke nicht füllen: Froudezahl und erster Benetzungswinkel weichen ab.
Beobachtung, publizierter Wert, abgeleitete Größe, Referenzannahme,
Widerspruch und unbekanntes Feld bleiben maschinenlesbar getrennt.
Auch bei gleichem Durchmesser, gleicher Aufprallgeschwindigkeit und
fehlendem Drall variieren in B neben dem statischen Winkel die
Oberflächenbehandlung und die Rauheit. Eine Simulation, die nur den
Winkel ändert, ist daher ein kontrollierter Modellvergleich und
keine exakte Reproduktion aller Oberflächeneigenschaften.

SHA-256 der gelesenen Quellen, ohne Veröffentlichung der PDF-Dateien:
A: `655fd978be1b317fc3b826340edbc7fc15ed427b55b70549f9e0528aacf153aa`. B: `328c420b4f222d9c2e2b4bf460363fa005d71d40ba27d234e3cb58716568251b`.

## M52 – SI-Fallprofile

`B-I_B-II-SI.v1.json` bindet beide Modellprofile an diese Eingabematrix.
`profile_si.py` reproduziert sie und kann die beiden bestehenden nativen
Profile zusätzlich abgleichen. Re wird unabhängig aus dynamischer
Viskosität und Dichte gebildet, We und Fr aus den entsprechenden
Kraftskalen. Die angegebenen Intervalle berücksichtigen nur die
publizierte Geschwindigkeitsstreuung, keine gemeinsame Unsicherheitsbilanz.
Die ältere C++-Kontrolle nimmt g = 9,80665 m/s², die Matrix g = 9,81 m/s²;
der Vergleich konvertiert diese Konvention ausdrücklich. Weder die
publizierte ungefähre Froudezahl 2,27 noch die widersprüchliche Zahl 5,15
werden als Ersatz für die berechnete Größe eingesetzt.
