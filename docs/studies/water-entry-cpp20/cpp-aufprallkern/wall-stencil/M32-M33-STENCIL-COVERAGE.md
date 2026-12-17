# Automatische Wandstencils: Begrenzter Nachweis, kein vollständiger Tropfen

C++20 summiert entlang aller geeigneten signierten Achsen. Jede
Spalte braucht reine Phasen an den beiden Enden, monotone Volumenanteile
und keine graue Plattform; am Mittelanker muss der Übergang lokalisiert
sein. Ein Tangentialfenster liefert die Ableitungen. Am Boden z=0 sind
nur die vier horizontalen Orientierungen erlaubt, sonst alle sechs.
Unter zulässigen Stencils gewinnt die kleinste Neigung. Das ist eine
Heuristik für einen gut konditionierten Graphen, keine Topologiegarantie
für zwei Grenzflächen in derselben Zelle. Unvollständige Kandidaten
bleiben unqualifiziert und werden nicht durch Null oder 2/R ersetzt.

`sh check.sh`: 20 gespiegelte Ebenenproben inkl. beider Winkel und
Positionen (innen/Boden). Zweite Front, graue Plattform, fehlende
reine Endphase und Randabbruch werden gesondert gegengeprüft.
Wiederholbarkeit und UBSan bestätigt.

`sh probe.sh`, `sh probe.sh 32`, `sh probe.sh 48`: vollständige
initiale Kugelkappen auf 32³/48³/64³ (R=.25 und κ=8), analytisch in
z integriert, sonst Subzellquadratur. Auf 64³/q16 fehlen 128 von
1488 gemischten Zellen (68°) und 143 von 3408 (120°); fehlend am Boden
31 bzw. 16. Stencils werden nur auf den qualifizierten Zellen
ausgewertet. Der maximale Krümmungsfehler der 120°-Kappe fällt bei
festem Raster von 2,1085 (q16) über 0,4934 (q32) auf 0,1402 (q48).
Die abweichenden Gemischtzellzahlen bei geänderter Quadratur
sind sichtbar; selbst q48 lässt 165 Zellen bei 120° und 148
bei 68° offen. Das zeigt starke Quadraturempfindlichkeit, aber
keinen vollständigen Kapillarverschluss.

Der nächste Fortschritt erfordert robuste lokale, geometrisch
qualifizierte Alternativstencils und vollständige Flächenabdeckung
für den Druck-/Transportversuch; das bloße Ersetzen unqualifizierter
Werte ist unzulässig. M32/M33 bleiben offen.
