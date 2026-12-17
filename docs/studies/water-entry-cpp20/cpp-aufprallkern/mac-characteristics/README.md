# M4 – Rückwärtige Charakteristiken durch MAC-Zellen

Der Test verwendet denselben lokalen RT0-Vertrag wie M3. Im Zellkoordinatensystem läuft die rückwärtige Bahn je Achse nach dξ/ds = a + b ξ, wobei die physische Geschwindigkeit negiert und durch die Zellbreite geteilt wird. Die lokale Bewegung folgt der exakten Exponentiallösung. Die erste Flächenzeit ergibt sich durch Inversion; die Implementierung nutzt expm1/log1p, behandelt konstante Geschwindigkeit und lässt stationäre Flächen nicht künstlich durchqueren. Die nächste Zelle übernimmt ab der berechneten Flächenzeit. Mehrfachereignisse an Kante oder Ecke wechseln die betroffenen Koordinaten gleichzeitig. Der Gitteradapter liefert die Zellen; Periodizität oder Randabschluss sind dessen Aufgabe.

Der unabhängige Oracle löst die global affine ODE direkt in physikalischen Koordinaten. Das Feld ist divergenzfrei. Auf demselben Zeitintervall wurden 1–64 externe Zeitschritte mit sieben tatsächlichen Flächenwechseln geprüft. Die Abweichung liegt auf Rundungsniveau; hier ist keine Konvergenzordnung zu erwarten, da die lokale Lösung analytisch ist. Separat geprüft: Kante bei t=0, Ecke am Intervallende, tangentialer Geschwindigkeitssprung bei stetigem Normalanteil, unerreichbare Gleichgewichtsfläche, ungleiche Zellbreiten, falsche Normalgeschwindigkeit und unzulässige Zeit, Gitterindex und Ereignisgrenze. Koordinaten werden höchstens innerhalb der Rundungstoleranz auf die geschlossene Zelle zurückgeführt; kein Clipping des Füllgrads.

Gültig für in einem Trace eingefrorene, zellweise achsenseparable Felder. Bei Ecken gilt der Übergang für diese explizite Gitterkonvention; daraus folgt keine Eindeutigkeit für beliebige unstetige Felder. Kein Test allgemeiner zeitabhängiger Felder, deformierter Abfahrtsvolumina oder eines Aufprallsolvers. M5 muss die aus den Trajektorien zusammengesetzte Geometrie unabhängig prüfen.

```sh
g++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -O2 test_trace.cpp -o /tmp/wm4
/tmp/wm4
g++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -g -O1 -fno-omit-frame-pointer -fsanitize=address,undefined test_trace.cpp -o /tmp/wm4san
ASAN_OPTIONS=detect_leaks=0 /tmp/wm4san
```

Der optimierte Lauf und der ASan-/UBSan-Lauf lieferten bytegleiche Ausgaben.
