# Druckprojektion mit undurchlässigen Wänden (M32/M33, Teilbeleg)

Die kartesische MAC-Projektion ist hier nichtperiodisch. Eine Kante
repräsentiert genau eine gemeinsame Innenfläche. Die Divergenz trägt
denselben Fluss mit gegensätzlichem Vorzeichen in die beiden Zellen ein.
Alle sechs Außenflächen sind homogen undurchlässig und werden gar nicht
als Flussfreiheitsgrade angelegt. Daraus folgen kein periodischer Windungspfad
und kein Randfluss; die normal zur Wand homogene Druckkorrektur ist
in der Flächenliste enthalten. Keine viskose Haftbedingung ist daraus
abgeleitet. Nullmittelwert-Druck fixiert die additive Konstante.

`sh check.sh`: 11×9×7 Kontrollzellen, geschlossene nichttriviale
Flussschleife an einem Rand, überlagerter Druckgradient, konstante
sowie sprunghafte Dichte (Verhältnis 829,07). Die unabhängig definierte
Schleife und der Druck werden wiedergewonnen. Maximale Divergenz
nach Projektion <4,68e−14, Geschwindigkeitsfehler <1,66e−15 und Druckfehler
<7,85e−13 auf diesen Kontrollfällen. Periodischer Nachbar, zusätzlicher
Wandflussslot und nichtendliche Dichte werden abgewiesen. Wiederholung
und UBSan zeigen dieselben Tabellenwerte.

Die Ergebnisse belegen den Druckoperator, nicht Vollständigkeit des
Mehrphasenmodells oder die Ruhestabilität der Wandtropfen. Der nächste
Schritt ist ein balancierter Kapillar-Prädiktor mit der lokal qualifizierten
Wandkrümmung und die Trennung von Drucksprung, parasitärer Geschwindigkeit
und Transportfehler über mehrere Schritte. M32/M33 bleiben offen.
