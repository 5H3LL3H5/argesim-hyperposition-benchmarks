# Fünf gekoppelte Schritte auf beiden vollständigen Wandkappen

64³/q48, 68° und 120°, Δt=.002 s. Der geschlossene PLIC-Adapter sortiert
Ausflussstücke nach Spender, rekonstruiert den lokalen Phasenschnitt und
bilanziert Wasser und Komplement an denselben nichtperiodischen Flächen.
Bei ganz kleinen Resten ohne auflösbare Normale wird der tatsächliche
Phasenanteil transportiert und protokolliert, kein ebener Schnitt erfunden.
Die Vorabkorrektur der Trägerflüsse bleibt getrennt von der Phase.
Die Ausflussstreifen sind spenderlimitiert, können im selben Spender
jedoch geometrisch überlappen; dies ist kein disjunktes Remap.

Im Upwind-Kontrollpfad fehlen nach Schritt 1 anfangs 654/767 aktive
Krümmungsflächen. Der scharfe Adapter akzeptiert in beiden Fällen
alle fünf Schritte, GCL exakt null und Wasserbilanzrest unter 2e−15
Zellvolumina pro Schritt. Druck und Geschwindigkeiten stehen in den
Logs; Spitze bis 6,54e−6 bzw. 9,90e−6 m/s, weiter steigend.
Keine stationäre Wandtropfenabnahme, kein Energie-/Impuls-PASS und
keine Aussage über Aufprall, vollständige Dauer oder Verfeinerung.

Analytische PLIC-Streifen, geschlossene Wandzyklen für beide Winkel und
GCL-Negativtest mit UBSan: `cd ../wall-transport && c++ -std=c++20 -O2 test_sealed_plic.cpp -o /tmp/wall-sharp && /tmp/wall-sharp`.
Für beide Pilots `c++ -std=c++20 -O3 probe-full-sharp.cpp -o /tmp/wall-cap-sharp && /tmp/wall-cap-sharp 48`.
