# M33: Ursache für den abrupten Verlust starker Wandflächen

Der instrumentierte 120°-Pilot sichert das 64³-VOF-Feld direkt vor
Schritt 7 (little-endian FP64 auf der Testplattform, SHA-256
1060cd9854d2cb92a8407a9248ab2ea4648c3d4da490a9caf460ae7f62b543cd).
Die Binärdatei ist nicht eingecheckt: `probe-full-sharp-checkpoint.cpp`
kompilieren und mit Argument 48 ausführen; stdout als
`full-sharp-checkpoint.csv` sichern. Danach `python3 diagnose-geometry.py`
oder `probe-height-budget.cpp` kompilieren und ebenfalls mit 48 starten.

Die Gegenprobe variiert ausschließlich das Auswertekriterium für
kleine monotone Abweichungen einer Spalte. Alle Zellfüllgrade bleiben
unverändert, die Spaltenhöhe summiert weiterhin die echten Werte.
Bei einem Budget von 0 bleiben 111 Kapillarflächen ohne Krümmung,
53 mit |Δα|>1e−8. Bereits 1e−19 Zellanteile in der lokalen Spaltenprüfung
beseitigen alle 53 starken Lücken. Die 61 verbleibenden aktiven
Flächen besitzen höchstens |Δα|=8,34e−35. Das zeigt, warum kleine
Phasenspuren das bisherige harte Reinheitskriterium selbst an
großen benachbarten Sprüngen auslösen.

Diese Grenzwerte sind kontrollierte Diagnosevarianten, keine
geänderten Produktivtoleranzen. Die restlichen Flächen wurden
nicht unterdrückt und kein weiterer Druck- oder Transportschritt
als bestanden geführt. Nötig bleibt ein geometrisch bilanzierter
Umgang mit den Spuren und ein eigener Gegenbeleg für reale
dünne Phasen/Fremdfronten bei demselben Testvertrag.
