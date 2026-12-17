# M3: Lokale divergenzfreie Rekonstruktion aus MAC-Volumina

Die niedrigste flächennormale Rekonstruktion auf dem orthogonalen
Quader (RT0) verwendet je Komponente nur ihre eigene Koordinate:

    u_j(ξ) = u_j^- + ξ_j (u_j^+ - u_j^-), 0 ≤ ξ_j ≤ 1

Die Volumenflüsse des gemeinsamen MAC-Ledgers aus M2 werden durch
Flächeninhalt und Zeitintervall geteilt. Das Vorzeichen bezieht sich an
beiden Flächen auf die zunehmende Koordinate. Deshalb ist das
Normalintegral auf jeder Fläche exakt das vorgegebene Integral. Die
Divergenz ist zellweise konstant und gleich der diskreten Nettoflussrate
geteilt durch Zellvolumen. Falls der Eingang nicht divergenzfrei ist,
wird das Residuum **nicht** kosmetisch entfernt.

Der Test kontrolliert sechs Flächenintegrale einer anisotropen Zelle,
gemeinsame Flächen zweier Zellen und eine durchgereichte periodische
M2-Flussbilanz aus 60 Zellen. Eine Störung hält die ursprüngliche
Divergenz sichtbar. Unzulässige Koordinaten und nicht endliche Eingaben
werden abgelehnt. Optimierter Lauf und ASan/UBSan sind separat
protokolliert (LeakSanitizer deaktiviert).

```sh
c++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -O2 test_local_mac.cpp -o /tmp/water-test-local-mac
/tmp/water-test-local-mac
```

**Grenze:** Dieses Feld ist innerhalb einer Zelle nur in den drei
jeweils normalen Koordinaten affin. Es kann tangentiale Sprünge an
Zellflächen haben. Es ist kein eindeutiges Rekonstruktionsfeld für
beliebige wahre Trajektorien und kein geometrischer Remap. M4 prüft
Rückverfolgung über Zellgrenzen separat.
