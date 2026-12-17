# Erster Kontakt einer Billardkugel mit einer ruhenden Ebene

**Analytischer Kontrollfall, kein Eintauchsolver.** Vor dem Kontakt gilt für den
senkrechten Abstand der Kugelunterseite zur ebenen, unverformten Wasseroberfläche
`d(t) = z₀ − z_W − R + v₀ t − g t²/2`, mit positiver Richtung nach oben.
Der Eingang enthält die Höhe des Kugelmittelpunkts, Radius, Ebenenhöhe (m),
vertikale Startgeschwindigkeit (m/s) und konstante Fallbeschleunigung (m/s²).
Zeit wird in Sekunden seit Beginn dieser Modellbahn angegeben.

Für anfänglich trockene Annäherung wählen wir die *absteigende* Nullstelle.
Die Kontaktnormalgeschwindigkeit ist minus der Wurzel aus `v₀² + 2 g d(0)`.
Bei schon abwärts gerichteter Bewegung verhindert die rationalisierte Formel
für die Zeit die Auslöschung zweier nahezu gleicher Zahlen. Es gibt keinen
empirischen Schwellenwert oder Bildzeit-Offset. Der Aufrufer übergibt mit
`advance_to` aufeinanderfolgende rechte Endpunkte. Das Ereignis wird erst im
ersten Intervall mit erreichter Kontaktzeit gemeldet; am gemeinsamen Rand nur einmal.
Getestet wird die gespeicherte analytische Bahn, kein übergebenes CFD-Signal.
Für eine neue Kugel/einen neuen Start ist ein neues Objekt anzulegen.

| Start / Beobachtung | Rückgabe |
|---|---|
| Intervall vor Kontakt, oder niemals Kontakt | `no_contact`, keine Ereigniszeit |
| Absteigender Eintritt, einschließlich Eintritt direkt bei t=0 | `entering`, Zeit und vorzeichenbehaftete Normalgeschwindigkeit |
| Anfangs auf der Oberfläche, v=0, g>0 | `entering_from_rest`: Berührung bei t=0, danach sofort Eintritt |
| Anfangs tangential, keine normale Bewegung oder Beschleunigung | `grazing`: Berührung ohne Eintritt; tangentialer Weg nicht modelliert |
| Anfangs auf der Oberfläche, v>0 | Trennung ist **kein Eintritt**; bei g>0 späterer absteigender Kontakt |
| Anfangs bereits eingetaucht | `already_immersed`, ohne erfundene Kontaktzeit |
| Erneute Abfrage nach Meldung | `latched`, keine Wiederholung |

Bei g>0 ist aus trockener Ausgangslage keine bloße innere Tangentialberührung
an einer horizontalen Ebene möglich; der g=0-Fall prüft die Unterscheidung.
Zeitumkehr, nichtendliche Werte, g<0 und R≤0 werden abgelehnt. Die Berechnung
nutzt Gleitkomma für physikalische Größen im Labormaßstab, keine exakte
Arithmetik für alle darstellbaren Größenordnungen.

**Kontrollwerte.** Für den vorgegebenen Zielwert |v|=1,72 m/s, R=0,0286 m und
g=9,80665 m/s² ergibt ein *synthetischer* senkrechter Start aus der Ruhe
den Unterseitenabstand 0,1508364222 m und Kontakt bei 0,1753911886 s. Das sind
keine aus einem Cornell-Video gemessene Fallhöhe oder Zeit. Kein Nachweis zu
Eintrittstiefe, dynamischer Wasseroberfläche, Benetzung, Luftkavität oder Kräften.
Die vorhandene feldbasierte Ereignisbeobachtung bleibt unverändert.

**Reproduzieren:** `./check.sh` (C++20, Standardbibliothek; getestet mit GCC 14.2).
Acht Testgruppen prüfen analytische Werte, mehrere Schrittweiten einschließlich
wechselnder Intervalle, exakten rechten Rand, Nachbarzeitpunkt davor, tangentialen
und bereits eingetauchten Start, Erstkontakt aus Ruhe, abhebende Kugel, versetzte
Ebene, lineare Bewegung, Einmalmeldung und ungültige Eingaben. Das zweite
Ergebnis im Testprotokoll stammt vom separaten UBSan-Lauf.
