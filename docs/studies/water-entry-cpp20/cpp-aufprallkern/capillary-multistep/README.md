## M23: Kapillar-/Druckkopplung mit tatsächlich transportiertem Füllgrad

Der isolierte periodische Tropfen beginnt mit einer kleinen gleichförmigen
Translationsgeschwindigkeit. Pro Schritt folgt auf die aus den aktuellen
Füllgraden gemessene Höhenkrümmung der kapillare Prädiktor und eine echte
MAC-Druckprojektion. Die projizierten Gesichtsflüsse transportieren beide
Phasen im konservativen Upwind-Referenzschritt. Die nächste Iteration wertet
die **neuen** Füllgrade aus. Weder der ursprüngliche analytische Tropfen noch
dessen Sollkrümmung werden erneut eingespeist. Verglichen werden tatsächlich
geänderte Füllgrade, gemessene Krümmung, Druckfeld und gemeinsame Volumenbilanz.

Die Krümmungserweiterung im Einzeltropfen reicht lokal bis sechs Zellen, nie
über eine weitere Schnittstelle. Ohne gültige Krümmung und bei einer
Fülldifferenz oberhalb 1e-14 bricht der Prüfstand ab; bei kleineren unbedeckten
arithmetischen Resten bleibt nur die lokale Krümmungsquelle null. Es wird kein
Füllgrad angepasst. Der größte tatsächlich so behandelte Sprung ist im
Protokoll ausgewiesen (unter 2e-44 im N=24-Fall). Die ersten Tests mit
unbegrenzter Anforderung an beliebig kleine Sprünge brachen am fünften Schritt
wegen eines Sprungs von 1,64e-45 ohne Höhenquelle ab.

Der Test ist ein Kopplungsnachweis über fünf Schritte, nicht die
Tropfen-Abnahme über eine Kapillarzeit. Der Upwind-Schritt ist markiert,
Viskosität und Impulsrückführung in einen vollständigen Navier-Stokes-Zyklus
sind hier nicht enthalten. Die beiden Läufe benutzen verschiedene Δt und
stellen **keine** trennscharfe Konvergenzstudie dar.
