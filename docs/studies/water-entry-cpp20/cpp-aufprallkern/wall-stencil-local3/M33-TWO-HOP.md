# M33: isolierte Zweihop-Gegenprobe, kein weiterer akzeptierter Schritt

Für unzureichend versorgte lokale Stencils wurde eine getrennte Variante
mit zwei Gitterhops, ausschließlich verbundenen gemischten Zellen und
mindestens drei bereits direkt qualifizierten Quellzellen versucht.
Richtungsübereinstimmung ≥0,94 und Krümmungsspreizung in der
unveränderten Testschranke; keine rekursive Fortpflanzung geschätzter
Krümmung und keine Entfernung einer Phase.

Auf demselben hydrophoben q48/64³-Feld bleiben nach sechs akzeptierten
Schritten vor Schritt sieben 100 statt 111 Flächen unversorgt.
42 statt 53 der Lücken überschreiten |Δα|=1e−8; die größte Lücke
hat unverändert |Δα|=0,87316. Ausweitung allein behebt den wesentlichen
Fehler nicht. Nicht als Produktivregel übernehmen, keine weitere
Druckprojektion mit leeren Flächen und kein M33-PASS.
`c++ -std=c++20 -O3 probe-full-sharp-twohop.cpp -o /tmp/wall-twohop`
und `/tmp/wall-twohop 48` reproduzieren die Probe.
