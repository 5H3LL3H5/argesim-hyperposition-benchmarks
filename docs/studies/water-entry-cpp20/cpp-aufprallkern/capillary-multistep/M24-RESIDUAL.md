## Unabhängige Nachrechnung der Restprojektion für M24

Hinweis aus der separaten Cloud-Prüfung: Am ersten Schritt passt die
Druckprojektion die Geschwindigkeiten nicht bis zur strengeren
GCL-Bedingung des anschließenden Transportes an. Der Prüfpatch setzt
genau dann eine zweite Projektion auf die Restgeschwindigkeit an,
wenn max |div(u)|·Δt die unveränderte geometrische Schranke überschreitet.
Der Korrekturdruck kommt zur ersten Drucklösung hinzu. Die
Gesamt-Druckkorrektur wird erneut direkt gegen die akzeptierte
Gesichtsgeschwindigkeit geprüft, nicht nur gegen das Residual des
linearen Verfahrens.

N=24 und 128 Sollschritte: Erste Schritte belegen den unabhängigen
Befund, im ersten Schritt 7,94545e-15 auf 3,63796e-16 bei 17 Iterationen.
Der Geschwindigkeits-Druck-Abgleich liegt um 5,64e-18 m/s. Die
ursprüngliche GCL-Grenze 7,10543e-15 bleibt unverändert. Damit laufen
15 Schritte statt eines Sofortabbruchs. Versuch 16 scheitert weiterhin
an fehlender qualifizierter Grenzflächenkrümmung. Genau dieser zweite
Blocker verhindert noch die volle Kapillarzeit. Kein PASS und keine
Aussage einer ausreichend robusten Langzeitprojektion.

Diagnostik `-DWATER_DIAGNOSE_UNCOVERED`: erstes ungedecktes
Gesicht mit Restprojektion gehört zur Zelle (9,9,4), +z.
Füllgrade 2,64e-20 und 1,1661e-14, während dieselbe Spalte
weiter innerhalb des Tropfens bei 0,253 und 0,971 liegt. Die
gedruckte 13-Punkte-Spalte identifiziert einen diffusen Ausläufer
des Upwind-Transports, nicht automatisch eine dort aufgelöste
physikalische zweite Grenzfläche. Nur noch zehn Höhenquellen
sind verfügbar. Die bloße Anhebung der Sprunggrenze würde die
fehlende geometrische Abdeckung nicht reparieren.
