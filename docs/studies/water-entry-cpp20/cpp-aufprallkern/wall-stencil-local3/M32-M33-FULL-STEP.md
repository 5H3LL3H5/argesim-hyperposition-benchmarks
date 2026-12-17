# Erste Druckprojektion auf beiden vollständigen Wandkappen

64³, Startquadratur q48, R=.25 m, σ=.0728 N/m, Δt=.002 s.
Aktive Flächen werden aus qualifizierten Endpunkten versorgt.
Fehlt beides, prüft die isolierte Alternative die sofort benachbarten
qualifizierten Mischzellen: mindestens zwei, konsistente
VOF-Gradientenrichtung (Skalarprodukt ≥.90), lokaler
Krümmungsspreizungstest. Die 39 bzw. 15 bisher unversorgten
Flächen erhalten so für diesen konkreten Kappenversuch eine
Schätzung. Der physikalische Sollwert wird nur zur Fehlerauswertung
verwendet, nie als Ersatz eingesetzt. Das Verfahren ist noch keine
qualifizierte allgemeine Mehrfrontenlösung.

Ein echter berechneter Druckschritt ergibt Δp=0,582611 Pa (68°),
0,582613 Pa (120°), Soll 0,582400 Pa. Spitzenreststrom
1,716e−6 bzw. 1,988e−6 m/s. Die Phase darf danach noch nicht
fortgeschrieben werden: der unveränderte Transportledger
verwirft in beiden Läufen die minimal positive Überschreitung
der festen Zellkapazität in einer reinen Gaszelle (Index 0).
Der Diagnosebau fand lokale Träger-In/Out-Reste 5,64e−18 bzw.
1,70e−18 Zellvolumina; die normale Projektionstoleranz allein
garantiert demnach keine streng exakte Reinphasen-Beschränkung.
Keine Rundung der Phase auf [0,1] und kein M32/M33-PASS.

Reproduktion: `c++ -std=c++20 -O3 -Wall -Wextra -Wpedantic -Werror probe-full.cpp -o /tmp/wall-full`
und `/tmp/wall-full 48`. Der Diagnosebau instrumentierte daneben
nur die Abbruchstelle und lief mit bytegleicher Abdeckungstabelle.
