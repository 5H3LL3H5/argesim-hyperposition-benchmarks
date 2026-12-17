# Wandstencils mit asymmetrischen Spannen

Für jede orientierte Achse werden gemittelte Volumenanteilspalten mit
unterschiedlichen, auch asymmetrischen Spannen geprüft. Pro Achse
gewinnt das kürzeste Fenster mit reinen flüssigen/gasförmigen Enden,
monotoner Folge, lokalem Mittelanker, vollständigem Tangentialstencil
und ohne gemischtes Plateau. Danach entscheidet wie zuvor die
kleinste Neigung. Diese separate Probe ersetzt den festen Stencil
nicht automatisch.

Auf 64³/q48 sinkt bei 68° die Zahl unqualifizierter gemischter Zellen
von 148 auf 19 (am Boden 38→6); bei 120° von 165 auf 6 (Boden 21→1).
Auf demselben Feld wachsen jedoch die maximalen Krümmungsfehler
gegen κ=8 von 0,1529 auf 0,3344 bzw. 0,1402 auf 0,2325. Breitere
Abdeckung ist daher kein Genauigkeits-PASS. Auf 64³/q16 bleibt der
starke 120°-Quadraturfehler ebenfalls bestehen (2,1085). Der
Wanddrucktest wird nicht mit aufgefüllten Krümmungen gestartet.

`sh check.sh`: 20 gespiegelte Ebenen, zweite Front, graue Plattform
und unvollständiges Ende bleiben Negativproben für das Fenster;
UBSan stimmt mit der Vergleichsausgabe überein. `sh probe.sh` und
`sh probe.sh 48`: gleiche vollständige geschlossene Kappen-Initialfelder
wie bei der festen Probe; q48 wiederholt bytegleich.

Nächster Schritt: Restlücken und Winkelverletzungen lokalisieren
und unabhängige Kontrollkurven bzw. robuste lokale Rekonstruktion
gegen die bisherigen Fehlergrenzen prüfen. Es wurde kein
vollständiges Wandtropfen-Gleichgewicht gerechnet.
