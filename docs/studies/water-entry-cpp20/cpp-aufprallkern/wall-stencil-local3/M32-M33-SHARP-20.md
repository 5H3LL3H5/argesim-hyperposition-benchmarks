# Wandtropfen: längerer Transport und Abbruchlokalisierung

64³/q48, Δt=.002 s, unveränderte gekoppelte PLIC-Probe.
68° akzeptiert 20 Schritte bis 0,040 s, letzter Drucksprung
0,5826394 Pa, maximale künstliche Restgeschwindigkeit 2,6069e−5 m/s.
120° akzeptiert sechs Schritte bis 0,012 s und stoppt vor der
siebten Druckprojektion bei 111 fehlenden Flächenkrümmungen.
Wasser-/Luftbilanz und GCL der akzeptierten Schritte stehen im Log.

Ein getrennt instrumentierter 120°-Versuch reproduziert den Stopp.
53 der 111 aktiven Lücken haben |Δα|>1e−8; alle 53 liegen in den
untersten vier Zellebenen. Der größte Sprung ist 0,87316 bei
(29,16,1)→(29,17,1). Das ist keine ausschließlich im Rundungsbereich
liegende Störung. Weder stille Nullkrümmung noch globale
Kleinphasenentnahme sind als Abhilfe begründet. Nicht über die
letzte belegte Phase hinausrechnen und keine Ruhelösung behaupten.

Kompilieren: `c++ -std=c++20 -O3 probe-full-sharp20.cpp -o /tmp/wall20`
und `/tmp/wall20 48`. Für die Einzelpositionen gleichartig
`probe-full-sharp-holes.cpp` ausführen. In der CSV tragen die
`hole`-Zeilen die Positionen beider Zellen und deren VOF-Werte.
