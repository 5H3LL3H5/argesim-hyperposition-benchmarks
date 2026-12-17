## Kugelrand: Undurchlässigkeit und tangentiale Haftung

Ein eigenständiger stationärer Einphasen-Stokes-Referenzsolver bestimmt die
Kräfte von im Kugelinneren liegenden fundamentalen Quellen durch Kollokation.
Das erzeugte äußere Fluidfeld wird an 251 anderen Randpunkten ausgewertet.
Proben an r/R=1,5 werden unabhängig mit der geschlossenen Stokes-Lösung
verglichen. Die Randwerte des Fits selbst zählen nicht als Abnahmenachweis.

Getrennt gerechnet: ruhende Kugel mit Fernströmung und vorgeschrieben
gleichförmig bewegte Kugel in ruhigem Fernfeld. Die Fälle sind über den
Wechsel des Bezugssystems miteinander verwandt, nicht zwei unabhängige
Physikregime. Randmessung: Relativgeschwindigkeit Fluid minus Körper,
getrennt nach Normal- und Tangentialkomponente, jeweils RMS und Maximum.
Bei der Negativprobe wird nur die normale relative Randgeschwindigkeit
korrigiert; der tangentiale Schlupf bleibt messbar. 32/64/112 Kollokationspunkte
dokumentieren Verfeinerung, kein Raumgitter-Test eines Teilzellsolvers.
Der normalisierte Innenquellenradius ist 0,35, die SI-Geschwindigkeitsskala
10^-4 m/s. Ein aus dem Pilot getestetes breiteres Quellenlayout (Radius 0,62)
lag bei 112 Knoten deutlich schlechter; das gewählte Layout ist keine
universelle Genauigkeitsgarantie.

Der PASS gehört zu diesem gerechneten, begrenzten Referenzfeld. Er ist
keine Abnahme der Randbehandlung einer Hoch-Reynolds-Zweiphasen-Strömung,
keine Cut-Cell-Interpolation und keine Freigabe des Aufpralls.
