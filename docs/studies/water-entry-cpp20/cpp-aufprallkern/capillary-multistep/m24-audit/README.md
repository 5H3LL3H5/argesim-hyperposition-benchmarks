# M24 · Isolierter Tropfen mit geometrisch begrenzten Phasenflüssen

Dieser additive Laborpatch verwendet die M23-Höhenkrümmung und die vorhandene
MAC-Druckprojektion. Keine Änderung der bisherigen Tests oder des Fortschrittsregisters.
Bezugsrevision d708bcf3e4fa47201d6075e61c2f54343f0deddd.

## Ausführung

Im vorliegenden Verzeichnis auf dem Forschungsbranch in einer frischen Arbeitskopie
mit g++ 14.2, C++20 und Python 3.11+ ausführen. Die Shellskripte mit sh starten.

```sh
sh suite.sh
```

Der Ablauf prüft die Kriterien-Hashes, führt die Kontrollen aus und erstellt
die beiden fehlenden Diagnosezustände. Die ursprünglichen vier Pilotläufe
werden nicht als Serie neu gestartet. Danach prüft er fünf begrenzte Varianten.
Bei 24³/128 der Primärmethode ist Exit 2 nach 121 akzeptierten Schritten
explizit als Negativbefund zu bestätigen. Alle anderen Varianten müssen bis
zur Sollzeit laufen. Die gesonderte Variante mit 26 Nachbarn hat einen eigenen
Dateipräfix. Die gespeicherten Zeitschritte werden einzeln kontrolliert.
Das Skript beendet sich bei unerwarteten Ergebnissen mit Fehlerstatus.
Es startet keine CI und schreibt ausschließlich lokale Prüfdaten und temporäre Builds.
Die Einzelaufrufe schreiben in results/ und ersetzen dort gleichnamige Testausgaben.

```sh
sh check.sh
sh trial.sh 24 128      # erwarteter Rückgabecode 2
sh trial.sh 24 128 corner
sh trial.sh 24 256
sh trial.sh 24 512
sh trial.sh 32 256
python3 -B verify.py -v
python3 -B verify.py
```

Die beiden optionalen Zusatzkontrollen ändern weder Kriterien noch Hauptlauf.
initial.cpp prüft 12 Kombinationen von Gitter und Subzellquadratur vor dem ersten
Transport. onset.cpp vergleicht die ersten zehn Schritte bei drei Quadraturdichten.

```sh
build=$(mktemp -d)
for source in initial onset
do
    g++ -std=c++20 -O3 -Wall -Wextra -Wpedantic -Werror "$source.cpp" -o "$build/$source" || exit 1
    "$build/$source" > "results/$source.csv" || exit 1
done
```

## Interpretation

Der 128er-Altfehler betrifft die lokale Volumenbilanz in reiner Luft.
Der erste 256er-Altfehler betrifft zwei nicht versorgte Flächen bei bereits
akzeptiertem Transport. inspect.cpp rekonstruiert nur den benötigten Abschnitt
bis zur ersten ungültigen Geometrie, mit einer zweiten unabhängig transportierten
Phase unter identischen Trägerflüssen. Das ist ein kontrollierter Vergleich
ohne Rückkopplung des zweiten Feldes auf die alte Projektion. Erst trial.cpp
berechnet Druck und Geschwindigkeit aus der jeweils neuen scharf transportierten
Phase. Die zwei längeren historischen Logs bleiben unangetastet.

Die drei Zustandsdateien gcl128.csv, height256.csv und trial-24-128-donor.csv
enthalten das komplette diskrete Füllgradfeld und die jeweils drei positiven
integrierten Flächenflüsse in Zellvolumina. Zellindex i = x + N(y + Nz).
Bei height256.csv stammen die Flüsse aus Schritt 27. Vor dem Prädiktor von
Schritt 28 existiert noch kein neuer Fluss. Bei den zwei übrigen Zuständen
sind es die versuchten Flüsse. Die Dateien dienen der Diagnose und sind
keine vollständigen Neustartdateien.

sharp.hpp rekonstruiert eine PLIC-Ebene je aufgelöstem gemischtem Donor.
Ausströmende Volumina werden als gerichtete Streifen integriert. Für den
Gesamtausstrom Q und den verfügbaren Wasseranteil a muss die Wasserentnahme
W zwischen max(0,Q−1+a) und min(Q,a) liegen. Falls erforderlich begrenzt
ein gemeinsamer konvexer Faktor je Donor alle Flüsse zum zulässigen Wert
aQ hin. Die Nachbarzelle erhält dieselbe Flächenpartition. Kein nachträgliches
Begrenzen eines transportierten Füllgrads. Die Streifen sind bei mehrdimensionaler
Strömung geometrisch nicht disjunkt. Deshalb gilt keine exakte Kanten- oder
Eckenremap-Zusage. Dieser Versuch transportiert Volumenanteile, keinen Impuls.

Für wasserreiche Zellen wird der kleinere Luftanteil bilanziert und das Ergebnis
komplementiert. Gegenüber einer direkten Wasserbuchung bleibt rechnerisch
die Summe der lokalen Nettoausströme über diese Zellen. Die direkte Auswertung
der beiden Phasenmassen und die gesondert protokollierte GCL-Summe begrenzen
diesen Rest. Ein absichtlich gestörter Einzelträger zeigt eine Abweichung von
16 Maschinenepsilon Zellvolumina. Es wird keine exakte arithmetische Erhaltung
bei toleriertem GCL-Fehler behauptet.

Bei fehlender Orientierung werden nur arithmetische Restanteile bis 32 eps
mit ihrem eigenen Mittelwert transportiert. Eine größere unorientierte
Mischzelle sperrt die Primärmethode. Die optionale Erweiterung steht in
CORNER.md. Sie liefert ausschließlich eine Transportnormale. Das unveränderte
M23-Höhenverfahren kann an Stencils mit einer zweiten Front keine Höhe
annehmen. Die zusätzliche Prüfung auf einen zusammenhängenden, entlang jeder
Achse lückenlosen Kern über 0,5 gilt nur für diesen isolierten Anfangswertfall.
Sie schließt beliebige dünne Zweitfronten nicht aus. Die Erweiterung von
Flächenkrümmungen aus lokalen Höhen darf nicht ungeprüft auf mehrere Tropfen
oder eine Aufprallkavität übertragen werden.

Die Druckdaten beziehen sich auf das Feld am Anfang jedes Schritts.
Geschwindigkeit, Massen und Moment gehören zum aktualisierten Zustand.
Am Ende wird nochmals die Höhenabdeckung geprüft. Ein zusätzlicher
Druckschritt jenseits der Kapillarzeit wird nicht vorgenommen. Das Moment
um den anfänglichen Mittelpunkt ist ein Formindikator, keine vollständige
Oberflächendistanz. Die Geschwindigkeit ist die größte absolute MAC-Komponente
über Flächen und Schritte. Es gelten die vorab festgelegten Laborkriterien
in CRITERIA.md. Der Zweiphasen-Aufprall und die Medienzeit bleiben gesonderte
Abnahmen.
