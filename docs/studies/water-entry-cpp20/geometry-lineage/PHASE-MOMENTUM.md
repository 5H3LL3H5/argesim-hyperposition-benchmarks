# Geometrische Phasenquittungen und konservativer Impuls

Diese C++20-Gegenprobe übernimmt bereits bestimmte gerichtete Wasser- und
Gasvolumina. Sie rekonstruiert keine Geometrie und ist kein gekoppelter
Solverlauf (M27 und das Produktionsgate bleiben offen).

Für jede Übertragung wird dieselbe Masse
`m = rho_w * V_w + rho_g * V_g` beim Spender abgezogen und beim Empfänger
zugerechnet. Der Impulsbetrag ist `m * u_donor` mit der Geschwindigkeit
**vor** dem Schritt. Ausgehende Volumina werden gegen die alten
Phasenbudgets, nicht gegen bereits empfangene Masse, geprüft. Die feste
Zellkapazität bleibt erhalten. Bei räumlich konstantem `u` folgt exakt
`p_neu = m_neu * u`; eine Dichtesprungstelle erzeugt so keine künstliche
Beschleunigung in dieser Advektionsprobe.

Die Negativkontrolle für reinen Nettofluss: Eine Volumeneinheit Wasser
wandert nach rechts, eine Volumeneinheit Gas nach links. Netto trägt die
Fläche null Volumen, aber bei den Testdichten 1000 und 1 wandern netto
999 Masseneinheiten nach rechts. Bei gleicher Geschwindigkeit
(3, -2, 7) ist der x-Impulsnettofluss 2997 Einheiten. Ein Algorithmus, der
nur das Nettovolumen verarbeitet, unterschlägt beides. Das Beispiel
beweist nicht, dass die archivierten MAC-Daten reale Gegenflüsse enthalten.

Getestet: gleiches/verschiedenes Geschwindigkeitsfeld, Reihenfolge,
Dreizellenzyklus, Überentnahme, Wiederverwendung eingehender Phase,
unausgeglichenes Trägervolumen und negative Volumina. Die Rechnung ist für
begrenzte Ganzzahleinheiten exakt. Die Probe belegt weder räumliche oder
zeitliche Ordnung noch Verträglichkeit mit staggered MAC-Impulsvolumen,
Druck, Kapillarität, Viskosität oder Energie. Dazu müssen reale,
disjunkte Geometriequittungen und eine separate Bilanz über die
MAC-Halbzellen nachgewiesen werden.

```sh
c++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -O2 phase_momentum.cpp -o check
./check
c++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -fsanitize=undefined \
    -fno-sanitize-recover=all phase_momentum.cpp -o check-ubsan
./check-ubsan
```
