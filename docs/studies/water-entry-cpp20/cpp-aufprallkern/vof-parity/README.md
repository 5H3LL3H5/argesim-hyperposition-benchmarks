# Geometrischer VoF-Transport: Python/C++-Parität

Eine periodische Zeile mit 32 Einheitszellen (Querschnitt und Zellvolumen
gleich 1) enthält den Wasserblock [5,13], in der Gegenrichtung gespiegelt.
Der Block wandert 256 Schritte bei einem vorgegebenen Courant-Wert von
+3/16 bzw. −3/16. Die Geschwindigkeit für den Impuls beträgt getrennt
davon +0,25 bzw. −0,25. Bezogen auf Wasser ist die Luftdichte
1,204/998,2. Der Messpunkt liegt in Zelle 18 bzw. 13. Die analytische
Vorderkante der positiven Translation erreicht 50 % Zellfüllung erstmals
bei ceil((18+0,5−13)/(3/16)) = 30.

Die Referenz transport_vof.py läuft unverändert. Der Python-Prüfer
beobachtet ihre Zwischenzustände und orientiert die Flächenflüsse für
beide Vorzeichen nach rechts. C++ bestimmt die Normale der gemischten
Spenderzelle aus ihren beiden reinen Nachbarn; dann ruft es für **jede**
Fläche plic::donor_flux und pro Schritt aufprall::step auf. Die
Sollprofile für C++ entstehen unabhängig von beiden Updatealgorithmen
durch exaktes Zählen der überdeckten Zellsechzehntel.

**Ergebnis:** 16.384 Zustands-/Flächenzeilen verglichen. Wasserfüllgrad,
lokale Mischmasse, Wasserfluss und Mischmassenfluss exakt gleich.
Größte lokale Abweichung im Impuls 8,33×10⁻¹⁷; größter nativer globaler
Impulsfehler 8,89×10⁻¹⁶, Mischmassenfehler 1,78×10⁻¹⁵. Wasser
bleibt exakt bei 8 Volumeneinheiten; beide Messpunkte erreichen bei
Schritt 30 die halbe Füllung. Alle nativen Füllgrade stimmen exakt mit
dem unabhängigen Sollprofil überein.

Reproduktion (C++20, Python 3 mit NumPy): ./run.sh.
Siehe parity-evidence.json und environment.txt. Die Prüfsumme der CSV
bindet die komplette temporär erzeugte Spur; der Vergleich berechnet
die Spur bei jeder Ausführung neu.

Der Test qualifiziert exakt diese ebene, nicht deformierende Translation,
nicht den Kugelaufprall. Er prüft insbesondere keine allgemeine
Normalenrekonstruktion, Benetzung, Kapillarität oder Druckkopplung.
