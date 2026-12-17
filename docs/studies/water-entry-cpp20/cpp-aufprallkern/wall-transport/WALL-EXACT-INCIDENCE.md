# Explizite Flusskorrektur vor Phasenadvektion

Die Projektionsgeschwindigkeiten werden in integrierte Flächenvolumina
umgerechnet. Ein optionaler Forschungsadapter quantisiert diese vor
dem Phasenschritt auf ein binäres Gitter 2^-60 Zellvolumina und bilanziert
die orientierten Restvolumina über einen zusammenhängenden Spannbaum.
Der vorbestehende GCL-Fehler muss zuerst unter seiner unveränderten
Schranke liegen. Die Korrektur pro Fläche ist begrenzt und gemessen;
darüber bricht der Versuch ab. Danach wird die Nullsumme pro Zelle
in Ganzzahlen erneut geprüft, ebenso die exakte Darstellbarkeit jedes
ausgegebenen Flusses. Keine Änderung oder Begrenzung von α.

Reines Gas, reines Wasser, unzulässiger Projektionsrest, UBSan:
`c++ -std=c++20 -O2 test_lattice.cpp -o /tmp/wall-lattice && /tmp/wall-lattice`.
Auf den vollständigen q48/64³-Kappen akzeptiert der unveränderte
Upwind-Phasenledger jetzt beide ersten Schritte. Die Maxima der
Flächenänderung sind 1,262e−14 bzw. 1,997e−14 Zellvolumina,
GCL-Rest ist null. Die Summenfehler der gespeicherten Wasseranteile
liegen betragsmäßig unter 6,81e−16 Zellvolumina. Der unkorrigierte
Druckpilot und beide kontrollierten Stopps bleiben archiviert.

Die Lösung ist ein enger Forschungsadapter für die Flussbilanz.
Er prüft weder minimalen Druckkorrekturaufwand noch aufeinanderfolgende
geometrische Phasentransporte oder den zeitabhängigen Energiehaushalt.
Es werden keine vollständigen Tropfenläufe angerechnet.
