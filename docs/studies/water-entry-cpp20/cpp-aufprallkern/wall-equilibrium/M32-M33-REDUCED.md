# Wandtropfen: numerische Gleichgewichtsreferenz für M32/M33

Diese C++20-Rechnung löst ein **reduziertes axisymmetrisches**
Kapillar-Gleichgewicht ohne Schwerkraft; sie setzt weder eine
Kugelkappenform noch ein Druckfeld ein. Sie ist eine zusätzliche
Vergleichslösung, **kein** Nachweis für das gekoppelte kartesische
Mehrphasenfeld und kein PASS für M32/M33.

Unbekannt sind positive Radien entlang fester Strahlen vom
Wandursprung bis zur Kontaktlinie. Das Randsegment kann nach innen
kippen; damit ist ein 120°-Überhang ausdrückbar. Die Segmente ergeben
Rotationsstümpfe mit exakter Polygonoberfläche und orientiertem Volumen.
Bei einheitlichem Volumen minimiert BFGS die dimensionslose Energie
(A_LG − cos θ_Y A_SL)/V^(2/3). Das liefert die Benetzungsbedingung
über die Variation des Wandradius, nicht über einen vorgegebenen
Tangentenwinkel. Hemisphäre und gestörte Hemisphäre sind zwei Startformen.
Der Drucksprung folgt aus der Skalierungsableitung 2E/(3V) bei σ=1 und
V=1. Das ist kein unabhängig aus einem Druckfeld abgelesener Wert.
Der Kontaktwinkel wird aus den Endsegmenten bestimmt; Rohwert und
extrapolierter Wert stehen getrennt in der Tabelle.

17/33/65 Konturpunkte, beide Startformen und beide Winkel:
- Bei 65 Punkten weicht der extrapolierte Winkel um etwa +0,00291°
  (68°) und −0,00416° (120°) ab; die Rohlokalwerte liegen bei 67,3034°
  und 119,2876°.
- Relativer Druckfehler bei 65 Punkten: 2,38e−5 und 3,85e−5; er sinkt
  bei beiden Verfeinerungen. An 120° beträgt der dimensionslose
  Überhang 0,087927 gegenüber 0,087954 im analytischen Referenzfall.
- Volumen nach Skalierung innerhalb von 5,56e−16; die Zielfunktion
  sinkt aus beiden Starts auf denselben diskreten Wert, innerhalb der
  getesteten numerischen Toleranz. Das ist keine Aussage über physische
  Viskosität, Zeitstabilität oder alle möglichen Achsensymmetriebrüche.
- Gradienten durch zentrale Differenzen gegengeprüft; homogene
  Skalierungsrichtung separat getestet. Wiederholung und UBSan-Lauf
  erzeugen dieselbe Tabelle im verwendeten Build.

Reproduktion: `sh check.sh`. Nächster Schritt: die orthogonale
Volumenfraktions-Rekonstruktion an der Wand und die diskrete
Kapillarkraft koppeln. Danach Kontaktwinkel, Drucksprung,
Volumenbilanz, Kapillarenergie und parasitäre Strömung aus echter
3D-Zeitentwicklung messen; beide Benetzungen getrennt nachweisen.
