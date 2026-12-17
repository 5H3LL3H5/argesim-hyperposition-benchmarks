# Eingefrorene Kapillar- und Druckprobe am 120°-PRE7-Zustand

Alpha und Dichte unverändert, Anfangsgeschwindigkeit null,
dt = 0,002 s. Es wird nur die Kraft-/Druckprojektion geprüft.
Kein echter Wiederanlauf von Schritt 7, keine Benetzungsdynamik,
keine viskose Entwicklung oder Advektion. Der Nulltest setzt
auf allen Flächen k=8 m⁻¹ und ergibt exakt den erwarteten
Drucksprung von 0,5824 Pa (numerische Abweichung < 5e−16 Pa)
und Restgeschwindigkeit 1,98e−16 m/s.

Separat die Kraftdifferenzen gegen diesen konstanten Referenzwert:

- Nur auf den 53 ursprünglich starken fehlenden Flächen:
  diagnostischer Mittelpunkt aus lokalen Krümmungskandidaten.
  Größte Änderung nach Projektion 4,96e−7 m/s.
- Nur auf den 58 schwächeren Flächen: Teststörung k=16 statt 8 m⁻¹.
  Maximales |Δα| beträgt hier 1,033e−9. Größte Änderung nach
  Projektion 2,51e−11 m/s. Für jede Vorzeichenkombination oder
  kleinere Störung unter der **angenommenen** Grenze |δk|≤8 m⁻¹
  begrenzt die gewichtete Eingangsnorm den exakten Projektionsrest:
  ∥Pδu∥_(1/β) ≤ ∥δu∥_(1/β) ≤ 9,931e−11. Damit gilt für diese
  angenommene Klasse |Pδu| ≤ 9,06e−11 m/s (β≤1/1,204).
  Dies zertifiziert nicht, dass die physikalischen Krümmungen der
  58 Flächen innerhalb dieser Grenze liegen.

Die beiden projizierten Störfelder haben maximale Divergenz
unter 3,34e−17 1/s. Der Vergleich benutzt auf den übrigen Flächen
eine konstante analytische Referenz, nicht das vollständige
gemessene k-Feld. Deshalb ist dies ein isolierter Sensitivitätstest,
kein numerischer Ersatz für fehlende Geometrie und keine Freigabe.
Die Produktion darf unbekannte aktive Krümmungen weiterhin ablehnen.

Reproduktion aus diesem Ordner (private SHA-geprüfte Eingaben):
```sh
python3 prepare_force_probe.py CHECKPOINT ORIGINAL_FACE_CSV > faces.txt
c++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -O3 frozen_force_probe.cpp -o probe
./probe CHECKPOINT faces.txt
```
