# Geometrische Integration über MAC-Halbzellen

Die x-Komponente der Geschwindigkeit liegt im MAC-Gitter eine halbe
Zelle gegenüber den Zellzentren versetzt. Ihr zugehöriges duales
Kontrollvolumen besteht deshalb aus zwei **geometrischen** Halbzellen.
Seine Masse ist nicht allgemein das arithmetische Mittel zweier
primaler Zellmassen.

Diese exakt rationale Kontrolle vergleicht zwei um 1/2 verschobene
Gitter für eine vorgegebene, in Querstreifen konstante periodische
x-Verschiebung. Die y- und z-Koordinaten bleiben unverändert. Die
Geometrie bestimmt je Quellstreifen und Richtung ein Volumen und die
darin liegende Masse. Dieselbe übertragene Masse treibt den diskreten
Impulstransport mit der alten Geschwindigkeit der dualen Spenderzelle.
Die Rechnung benutzt weder eine aus dem Nettofluss erratene
Aufteilung noch nachträgliche Begrenzung.

Ein Gegenbeispiel zur Mittelung: Wasser im linken statt im rechten
äußeren Viertel derselben primalen Zelle liefert identische primale
Massen. Bei Dichten 1000 und 1 hat das betrachtete identische duale
Volumen aber Masse 1 statt 250,75. Ein weiteres Beispiel zeigt an jeder
dualen Fläche bei null Netto-Trägervolumen einen Netto-Massentransport
von 999/8. Das ist keine Aussage über die archivierten N32-Felder.

Prüfung: `python3 -m unittest -v test_mac_dual_shear.py`. Fünf Tests,
darunter 128 feste Zufallsfälle auf je zwei Gittern gegen einen
unabhängigen Feinraster-Zähloracle; die Grenzen liegen exakt auf
dessen Zellrändern. Dazu lokale Bilanz, Gegenbeispiele und Ablehnungen.
Verifiziert ist nur vorgegebene achsparallele Geometrie, keine
Rekonstruktion aus MAC-Flussdaten, kein allgemeines räumliches
Remap, keine Druck-/Kapillar-/Körperkopplung, keine Filmvalidierung.
