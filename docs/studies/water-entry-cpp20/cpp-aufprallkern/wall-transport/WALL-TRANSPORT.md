# Konservativer Phasenhaushalt im geschlossenen Gitter

Eine gemeinsame Innenfläche führt ein dimensionsloses Trägervolumen und
einen Wasseranteil. Luft ist das Komplement des Trägers. Vor jeder
Zellaktualisierung prüft der Ledger die Wasser- und Luftvorräte des
Spenders und den lokalen Volumenausgleich. Es gibt keine periodischen
Flächen, keine offenen Außenflächen, kein Clipping und keine Änderung
der Trägervolumina. Ein inkonsistenter Fluss bricht vor der Rückgabe
eines neuen Zustands ab. Berechneter Maximalrest wird ausgegeben.

`sh check.sh`: exakte Vier-Zellen-Zirkulation mit getrenntem
Wasser-/Lufthaushalt, Uniformität bei Umkehr, 200 Schritte mit
beschränktem Upwind-Referenzfluss, Abbruch bei GCL-Verstoß,
ungültiger Phasenaufteilung, Spenderüberzug und Wandflussslot.
Im gekoppelten Kontrollschritt wird eine variable-Dichte-Projektion
tatsächlich an den Flussledger übergeben. Lokaler Rest 9,60e−17,
Homogenitätsfehler 1,11e−16. Reproduktion und UBSan bestätigt.

Die Upwind-Probe ist nur eine Bescheinigung des gemeinsamen
Flussvertrags. Sie ersetzt nicht die scharfe geometrische
Grenzflächenadvektion im Wandtropfen. Keine M32/M33-Freigabe
und kein Wassereintrittslauf.
