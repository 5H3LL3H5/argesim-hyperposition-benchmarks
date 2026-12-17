# Zehn starke Restflächen am 120°-Wandtropfen

Fortsetzung des Innenstencil-Audits am selben SHA-geprüften PRE7.
Alle zehn dort offenen starken Flächen liegen vollständig in der
Wandschicht z=0. In den ursprünglichen, unveränderten Phasenwerten
gibt es für jede dieser zehn Flächen mindestens einen Kandidaten
mit fünf realen Spalten und zwei Zeilen. Die so berechneten
Krümmungen liegen zwischen 7,961850 und 7,964973 m⁻¹. Die lokale
Dreispalten-Extrapolationskontrolle ergibt 7,962921 bis 7,965460 m⁻¹.
Das zum Vergleich passende **anfängliche** Kugelkappenprofil hat
2/R = 8 m⁻¹; es ist keine exakte dynamische Referenz für PRE7.

Die Auswertung benutzt dasselbe diagnostische Abschlussresiduum
10⁻¹⁸ wie die Innenfenster. Sie ändert keine Phasenwerte und
aktiviert keinen Schwellenwert im Solver. Separate synthetische
Proben testen flache Kontaktwinkel bei 68°/120°, Ablehnung einer
Lamelle ohne reine Flüssigkeitszelle und eines nahe gelegenen
Gegenübergangs in einer Nachbarspalte. Diese diskreten Muster sind
keine allgemeine topologische Garantie.

Damit liegt für die 53 starken Flächen eine lokale geometrische
Diagnose vor: 43 innen und zehn an der Wand. Die 58 schwächeren
Flächen bleiben separat zu prüfen. Der gespeicherte Checkpoint
enthält nur Alpha, nicht das vollständige Impuls-/Druckfeld. Er
erlaubt eine eingefrorene Kraft-/Projektionsprobe, aber ohne
zusätzlichen Zustandsnachweis keinen echten Schritt-7-Wiederanlauf.
Kein gekoppelt gerechneter Schritt und keine neue Freigabe.

Reproduktion: `python3 -m unittest -v test_wall_rest_audit.py`;
`python3 wall_rest_audit.py CHECKPOINT ORIGINAL_FACE_CSV`.
