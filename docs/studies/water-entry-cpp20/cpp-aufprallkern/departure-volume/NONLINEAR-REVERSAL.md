## M10: Nichtlineare Scherung mit Umkehr

Ein glattes, vorzeichenwechselndes Profil u_x=4y(1-y)(2y-1)(1+t²), u_y=u_z=0,
verzieht eine Wasserschicht räumlich nichtlinear. Im geometrischen Pfad
werden pro y-Streifen die Endpunktverschiebungen linear verbunden und
die ursprüngliche PLIC-Geometrie über die akkumulierten Charakteristiken
in die Zielzellen remappt. Die Zeitintegration nutzt die Mittelpunktregel;
die Referenz hat den geschlossenen Zeitfaktor T+T³/3 und unabhängig
integrierte Zell-Schnittlängen. Dieselbe Startverteilung läuft durch ein
zeitgestuftes Upwind-Verfahren als Vergleich.

Getrennt ausgewertet: Halbierung der Zellweite bei gleicher Zeitstufe,
Halbierung der Zeitstufe bei gleichem Gitter, Zeitfehler der reinen
Charakteristik und Rückkehrfehler der Phase nach spiegelbildlicher Umkehr.
Die übrigbleibende räumliche Interpolation dominiert den geometrischen
Zellfehler. Der kleinere Zeitfehler ist mit dem analytischen Faktor
T Δt²/12 belegt. Die Rückkehr ist ein Fronttracking-Test: Die Phasenfläche
wird nicht in jedem Schritt aus neu berechneten Füllgraden rekonstruiert.
Keine Aussage über eine beliebige mehrkomponentige 3D-Deformation,
Oberflächenspannung oder den tatsächlichen Aufprall.

Gegenprobe: Die ursprüngliche Fassung verwarf eine reine Gas-Zielzelle,
deren Summe in erweiterter Genauigkeit 1+8,33e-17 war. Die Phasengrenze
wird jetzt nach derselben einmaligen Konvertierung geprüft, mit der der
binäre 64-Bit-Wert tatsächlich gespeichert wird. Die Summenbilanzen
verwenden weiter die erweiterten Werte; repräsentierbare Überschreitungen
werden weiterhin verworfen, nicht auf 1 begrenzt. M8 und M9 erneut grün.
