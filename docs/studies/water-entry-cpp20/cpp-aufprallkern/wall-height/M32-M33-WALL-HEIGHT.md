# Kartesische Wandkrümmung: C++20-Teilbeleg für M32/M33

Diese Probe gewinnt Höhen aus Summen kartesischer Volumenanteile einer
bekannten analytischen Testoberfläche, nicht aus analytisch eingesetzten
Krümmungen. Im Wandstencil liegt die Flüssigkeit auf der Seite x ≤ H(y,z).
Für die nach außen zeigende Normale gilt an z=0:
n_z = cos θ und damit H_z = −cot θ √(1+H_y²).
Aus zwei Innenreihen wird die Wandtangente in y extrapoliert. Die virtuelle
Höhenreihe folgt aus H_ghost = H_first − h H_z. Zentraldifferenzen der
Höhen liefern die orientierte kartesische Graphkrümmung.

**Reproduktion:** `sh check.sh`, erwartete Tabelle `verified.csv`. Wiederholung
und UBSan stimmten hier bytegleich mit der Tabelle überein.

- Geneigte ebene Flächen, 68° und 120°, mit nichtverschwindender y-Steigung:
  max. |κ| < 7,5e−13 auf 32/64/128 Rasterpunkten pro Längeneinheit.
  Falsch gewähltes Vorzeichen des Wandwinkels erzeugt dagegen |κ| ≈
  25,9 bis 147,8 und wird eindeutig erkannt.
- Kugelkappen mit R=0,42: an zwei Positionen sinkt der Fehler bei jeder
  Auflösungsverdopplung. Auf h=1/128 beträgt der absolute Fehler
  0,00620 bis 0,01320 bei κ=2/R=4,76190. Die 120°-Kappe enthält einen
  Wandüberhang; das horizontale Höhenkoordinatensystem erfasst den
  richtigen Ast, auch wenn z=f(x,y) dort nicht einwertig ist.
- Die rekonstruierten Wandnormalen erfüllen den vorgeschriebenen Winkel.
  Das ist eine Randbedingung, kein unabhängig aus einem entwickelten
  Fluidfeld gemessener Kontaktwinkel. Ungültige bzw. nichtendliche
  Eingabestencils werden abgelehnt.

**Nicht gelöst:** automatische Achsen-/Astwahl in einem beliebigen
3D-Feld, Nichterfassung einer zweiten Front bei breiter Stencilwahl,
geschützter lokaler Kapillarkraftverschluss, Wanddruckprojektion und
gekoppelte Zeitentwicklung. Die Fixtures kennen den richtigen
horizontalen Ast und erzeugen tatsächliche VOF-Spaltensummen nur in
dessen Einwertigkeitsgebiet. Als nächsten Schritt die lokale
Geometriequalifikation vor der Benutzung erzwingen; danach in einem
begrenzten Wand-Backend Drucksprung, Restgeschwindigkeit und Energie
am tatsächlich entstehenden Feld prüfen. M32/M33 bleiben offen.
