# Geometrieunabhängige Ausflussschranke mit einem Phasenmoment

Für einen achsparallelen, vollständigen Abflussstreifen [0,q] in
einer Einheitszelle misst x den Abstand vom Auslass. Bei
Flüssigkeitsvolumen a und Export w sei m das **unnormierte** Integral
von x über das gesamte Flüssigkeitsvolumen. Mit b=a−w gilt

- m_min(w) = w²/2 + q b + b²/2,
- m_max(w) = q w − w²/2 + b − b²/2.

Herleitung: In beiden Teilgebieten erreicht eine Flüssigkeitsschicht
mit voller Querschnittsfläche das minimale Moment am linken Rand,
das maximale am rechten. Verschiebt man beide Schichten stetig,
sind alle Momente zwischen den Extrema erreichbar. Voraussetzung
ist das volumenbasierte Intervall max(0,a+q−1) bis min(a,q).
Beide Schranken fallen darin monoton. Der gemessene Momentbereich
muss den machbaren Bereich schneiden. Rationale Bisektion liefert
eine äußere Schranke, keine erratene Geometrie.

Beispiel: a=1/16, q=1/8, m=887/16384. Statt beliebigem w bis a
sind nur 0 bis 1/128 möglich. Beide Grenzen sind exakt. Beim
Wechsel der Auslassseite lautet das reflektierte Moment a−m.

Sechs Tests, darunter 495 unabhängige Mikrogeometrien:
`python3 -m unittest -v test_moment_bound.py`. Verwendet werden
nur synthetische, rationale Daten. In einem Solver müsste m aus
tatsächlich transportierten Teilvolumina stammen, im selben
akzeptierten Zustand wie a. Nicht aus Alpha-Nachbarn schätzen.
Ein einziges Moment bestimmt weder getrennte Fronten noch einen
eindeutigen momentanen Export. Per-Fläche-Intervalle sind nicht
allgemein gleichzeitig erreichbar. Die Formel gilt nicht direkt
für gekrümmte oder beschnittene Ausströmvolumina. Der archivierte
N32-Donor hat kein gemessenes Moment, daher bleibt dort die
Volumenschranke unverändert. Kein Solverlauf und kein M27-PASS.
