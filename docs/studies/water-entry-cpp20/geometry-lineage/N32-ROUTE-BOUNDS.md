# M27: Was der gespeicherte N32-Zustand über den Spender verrät

Auswertung des unveränderten Zustands vor Versuch 67, N32/640,
Zelle (15,20,22) nullbasiert. Kein erneuter Solverlauf. Die Eingabe
ist der gespeicherte Float64-Rundtrip, CSV SHA-256
`f183f891ec31150136be32d2c56bcc3a253c64cf3f36277f124a94ecfa922691`.
Das Skript behandelt diese Werte für die Bilanz als exakte Binärbrüche.

Von den drei einströmenden Flächen liefern +x und +y aus reinen
Gaszellen exakt kein Wasser. Auf -z gilt selbst bei maximaler
Entnahme des unmittelbar benachbarten Zellinhalts höchstens
4,120e-26 Zellvolumen Wasser. Der stärkere diagonale Nachbar
(15,19,21), Alpha 0,47365, ist in **diesem axialen Schritt** kein
direkter Spender. Das schließt kein früheres diagonales
Transportereignis aus. Der Defekt der Trägervolumenbilanz liegt
bei rund 3,30e-16 und damit unter der unveränderten Grenze.

Für disjunkte Abfahrtsvolumina folgt eine reine Volumenschranke:
Der neue Flüssigkeitsanteil könnte zwischen 0 und rund 1,37147e-13
liegen. Das Intervall erlaubt die gesamte alte Flüssigkeit im
Empfänger der -x-, -y- **oder** +z-Fläche zu sehen, oder sie vollständig
in der Zelle zu behalten. Für die geometrische Gegenprobe genügen
rechteckige Trägerstreifen an den drei tatsächlichen Ausflussseiten.
Jeder exklusive Streifen und ihr Komplement hat genug Volumen, um
den gesamten alten Zellanteil (1,37147e-13) aufzunehmen. Eine passende
rechteckige Teilmenge lässt sich durch lineares Kürzen einer
Boxkante konstruieren. Keine dieser Platzierungen ändert das
Zellmittel oder die gespeicherten Trägerflüsse. Das ist eine
Nichtidentifizierbarkeit aus diesen Daten, keine Behauptung, dass
die echte Grenzfläche jeweils so lag oder der reale PLIC-Schritt
disjunkte Abfahrtsgeometrie erzeugt hätte.

Vier synthetische Tests: `python3 -m unittest -v test_face_bounds.py`.
Mit privatem Original: `python3 face_bounds.py CSV 32 15 20 22`.
Die Auswertung liefert keinen PASS und empfiehlt keine
Schwellenänderung. Zur Auflösung braucht es Subzellgeometrie und
Herkunft vor dem Abbruch, aus einem tatsächlich neuen geometrischen
Transportpfad oder einem numerisch spezifizierten Kontrollexperiment.
