# Geschlossener viskoser Referenzschritt mit Energieabrechnung

Eine skalare tangentiale Geschwindigkeitskomponente auf geschlossenen
Zellvolumina; gemeinsame innere Viskositätsflüsse mit harmonischem
Koeffizient. Feste ruhende Wand wird mit halbem Zellenabstand bilanziert,
andere Ränder sind Nullfluss. Das ist noch nicht der symmetrische
variable-Viskositäts-Stresstensor des vollständigen MAC-Systems.

Bei Vorwärts-Euler gilt exakt vor Rundung:
E(n+1)-E(n) = -Δt D(n) + ½ ‖Δu‖²_M.
Zeilenschranke Δt max(L_ii/M_i)≤0,5 liefert die symmetrische
Stabilitätsgrenze; Überschreiten wird abgewiesen. Positive
viskose Dissipation und positiver expliziter Zeitdiskretisierungsrest
sind getrennt ausgegeben. Kontrollfälle: analytischer Sinusmodus
zwischen haftenden Wänden (Fehler 5,55e−17), Zweistoffschichtung
mit Energieabschluss um 9,03e−18, konstanter Nullfluss und negativer
Stabilitätstest. Normaler Build und UBSan äquivalent.
`c++ -std=c++20 -O2 test.cpp -o /tmp/wall-viscous && /tmp/wall-viscous`.

Separater Projektions-Kontrolltest in wall-transport:
64 Vorzeichenkombinationen bei Dichtesprung. Maximal beobachtetes
Verhältnis E_proj/E_präd = 0,72894. Das bestätigt den diskreten
Kontrolltest, ersetzt nicht den allgemeinen adjungierten Beweis.
Keine vollständige Wandtropfen-, Bewegungs- oder Filmabnahme.
