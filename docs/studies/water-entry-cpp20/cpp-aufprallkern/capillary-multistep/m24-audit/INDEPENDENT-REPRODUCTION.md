# Reproduktion des M24-Patches und Geltungsbereich

Die additive Vorlage wurde per SHA-256
`6935e9c568903b6746df85ff9cac12b70e7db29eeab314a4ab742d8c6130ebde`
identifiziert. `git apply --check` und die 10 transitiven
C++-Abhängigkeiten wurden auf der tatsächlich verwendeten Branchbasis
`3ef4b328feb3cef3b3f90412886d29c5eea10cc0` geprüft. Das private
Messpaket hat eine eigene bytegeprüfte Prüfsummenliste. Es wird nicht
veröffentlicht. Die hier mitgelieferte unabhängige Zusammenfassung
berechnet Druck-, Form-, Geschwindigkeits-, GCL- und Phasen-Grenzen
erneut aus den CSV-Zeitreihen; `suite.sh` prüft zusätzlich
lokale Kontrollfelder und Terminalzustand.

Für M24 gilt der isolierte statische Einzeltropfen über eine dokumentierte
Kapillarzeit. Der abgelehnte 24³/128-Primärlauf bleibt ein Negativfall.
Die Variante mit kohärenter 26-Nachbar-Normale dient als eigener Kontrolllauf,
nicht als stiller Ersatz. Für M25 unterscheiden sich Gitter und zeitliche
Auflösung jeweils separat bei gleicher Endzeit. Sinkender Druckfehler
ist kein Nachweis sinkender parasitärer Geschwindigkeit. Die absolute
Spitze und die Normierung mit R/Tau werden getrennt ausgegeben.

Der unveränderte historische Kugelstart begrenzt auf 24³ bei Q=24 fünf
Rundungsüberschreitungen um je 2,22·10⁻¹⁶. Der
Instrumentierungstest hat dies erneut gezeigt. Bei 32³ wurde im Q=24- und
Q=48-Start kein solcher Eingriff gefunden. Die private Gegenprobe mit
geometrisch gezählten vollen Anfangssäulen reproduziert auf 24³ die
vollen 256- und 512-Schritt-Verläufe ohne diese Startbegrenzung. Sie ist
nicht heimlich zum Standardfeld dieser Reproduktion geworden.
Beim separaten Q=48-Vergleich steigt die Spitze bei 24³/256 um rund 9 %
und sinkt bei 32³/256 um rund 35 %. Startgeometrie und Zeitintegration
dürfen daher nicht mit räumlicher Konvergenz verwechselt werden.
Der PLIC-Transport begrenzt ausgehende Flüsse vor der Buchung, nicht
nachträglich den aktualisierten Füllgrad; die verwendeten Streifen
dürfen sich geometrisch überlappen und stellen keinen allgemeinen
ungesplitteten 3D-Remap dar.

Es gibt keine Produktionsfreigabe. Insbesondere fehlen eine
vollständige Impulsadvektion für den kapillaren Versuch, dynamische
Wand-/Körper-Kopplung, robuste Konvergenz der parasitären
Geschwindigkeit und die physikalische Cornell-Zeitabbildung.
