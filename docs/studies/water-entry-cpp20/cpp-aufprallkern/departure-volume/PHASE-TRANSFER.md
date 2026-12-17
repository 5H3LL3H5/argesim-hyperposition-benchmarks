## M7–M8: Zweiphasen-Übertrag

M7 schneidet jede extrudierte Donorfläche mit einer PLIC-Halbebene und
integriert die normierte z-Schichtdicke. Luft wird mit der Gegen-Halbebene
eigenständig integriert, nicht als erzwungene Differenz zum Trägervolumen.
Voraussetzung ist ein konvexes, bereits geometrisch qualifiziertes Teilstück.
Der Vergleich mit analytischen Tetraedern und Scherstreifen ist im Testcode.

M8 sammelt die Teilbeiträge pro Zielzelle und vergleicht pro Donor die
abgebuchten Träger-, Wasser- und Luftvolumina mit den ursprünglichen
Zellvolumina. Positive Mehrfachbelegung in derselben kanonischen Donorzelle
wird über tatsächlichen Polygonschnitt und Höhenüberlapp erkannt (bis zur
ausgewiesenen Rundungstoleranz). Fehlende Teile, doppelte Ziele und unbekannte
Donoren führen zum Abbruch. Kein Clipping des Zustands. Numerisch nachgewiesen
ist eine periodische Translation mit vier unterschiedlichen Phasenfüllungen
und 16 Zielzellen. Der Prüfer arbeitet auf einem kleinen logischen Einheitsgitter;
die quadratische Paarprüfung innerhalb eines Donors dient der Verifikation,
nicht dem Hochskalieren. Ein physikalischer Aufprall oder ein Nachweis
beliebiger MAC-Transportfelder folgt daraus nicht.
