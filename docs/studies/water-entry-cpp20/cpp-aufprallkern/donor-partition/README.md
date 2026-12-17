# Überlappende Ausstromvolumen einer Spenderzelle

Sechs nichtnegative Anforderungen liegen auf der Einheitszelle:
(x−, x+, y−, y+, z−, z+), jede Breite in [0,1]. Eine orientierte
PLIC-Ebene teilt die Zelle in Wasser und Luft. Geschnitten wird mit
allen sechs Schichtgrenzen; das ergibt höchstens 3³ Quader. Jeden Quader
integriert der vorhandene planare PLIC-Kern einmal. Mengenzerlegung
und planare Integration sind bis auf Gleitkommarundung exakt; keine
Unterabtastung. Das Ergebnis meldet für Träger, Wasser und Luft:

- vorhandene Menge, rohe Einzelanforderungen, Vereinigung und Rest;
- Volumen nach Überdeckungszahl (0 bis 6), Überlappung einfach gezählt
  sowie Mehrfachanforderung mit Multiplizität k−1;
- Überschreitung der Verfügbarkeit (positiver Teil aus Anforderung
  minus Zellbestand), unabhängig von räumlicher Überlappung;
- pro Fläche angeforderte, einmalig zugeteilte und entzogene Volumina.

Die übergebene Priorität ist eine ausdrückliche Flächenpermutation.
Jeder mehrfach angeforderte Quader geht an die erste passende Fläche.
Die Vereinigung hängt nicht von der Reihenfolge ab, die Flächenzuteilung
schon. Beispiel x−=0,4, y−=0,5, z−=0,25 bei Wasser x≤0,5:
Trägeranforderung 1,15; Vereinigung 0,775; Dreifachschnitt 0,05
(reines Wasser); doppelt oder häufiger angefordertes Trägervolumen
0,325. Die gesamte Mehrfachanforderung ist 0,375, davon 0,3125 Wasser.
Bei x−=y−=0,25 tritt trotz Summe 0,5 und ausreichendem Phasenbestand
eine Überlappung von 0,0625 auf. Gegenüberliegende Schichten können
bei einer Achsensumme über eins ebenfalls überlappen; dies wird
diagnostiziert, nicht als globale Stabilitätsfreigabe interpretiert.

Die zugeteilten Volumina halten ausschließlich lokal verfügbare Mengen
ein. Sie sind **keine** eigenmächtige Korrektur vorgegebener Flüsse:
Erhält eine Fläche weniger Trägervolumen als angefordert, darf ihre
Phase nicht isoliert geändert und als geometrisch konsistenter
Gesamtfluss ausgegeben werden. Ein echtes ungesplittetes Verfahren
benötigt kompatible multidimensionale Trajektorien und einen gemeinsamen
konservativen Fluss für beide Nachbarzellen (plus Impulsbilanz).
Es gibt hier keine Druckkopplung, keine Aufprallvalidierung und keine
Aussage zur Stabilität eines Gesamtverfahrens.

Reproduktion: ./run.sh (C++20). Der Nachweis steht in evidence.txt.
