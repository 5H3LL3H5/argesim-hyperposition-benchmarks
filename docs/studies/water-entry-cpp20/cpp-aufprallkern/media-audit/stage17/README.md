# Stufe 17: Physikalische Zeitbasis ist nicht freigegeben

Dieses Audit ist unabhängig von der Export-Korrelationsprüfung v11.4.
Es enthält nur eigene C++20-Analyse und numerische Befunde, keine Bilder,
Filme, Originalbytes oder Aufzeichnungen von Dritten.

## Primärquellen

- [Cornell-Originalarchiv](https://hdl.handle.net/1813/11479):
  Der öffentliche Eintrag listet genau zwei veröffentlichte MPEG-Exporte,
  aber keine Rohbilder/Kalibrierung und keine Zuordnung zum Kameratakt.
- [Truscott, Epps & Techet, MIT/APS-Poster 2007](https://web.mit.edu/ahtechet/www/posters/Techet_Truscott_APS2007a.pdf):
  Fall I zeigt hydrophobe ungedrallte Billardkugel, 1,72 m/s, 120°,
  57,2 mm, aber ohne Zeitangabe zu diesem Einzelbild. Die Zeitreihen auf
  dem Poster beziehen sich dagegen auf andere Drall-/Benetzungsfälle II–IV.
  Das ist eine unabhängige Parameterbestätigung, kein Film-Indexanker.
- [Truscott & Techet, Phys. Fluids 21, 121703](https://doi.org/10.1063/1.3272264):
  Die Fachpublikation beschreibt einen synchronisierten Methodenaufbau
  bei 800 Kamera-fps und 97,5 ms Abstand der Einzelbilder in Abb. 1;
  dieser Abstand bezeichnet keine gesicherte Zeitspanne zwischen zwei
  identifizierten Cornell-Montageframes.

## Neue Prüfungen

Beide binär gepinnten MPEG-Dateien werden nach GOP-Markern (B8) und
MPEG-User-Data-Startcodes (B2) gescannt. 360 identische GOP-Header-Zeitcodes
belegen eine gemeinsame redaktionelle Drop-Frame-Uhr, sichtbar am Sprung
von 00:00:59;15 zum nächsten GOP bei 00:01:00;02. In den beiden
Dateien wurde kein B2-Marker gefunden, und FFprobe meldete keine
Container-/Stream-Tags. Das ist kein Beweis, dass anderswo kein
Rohmaterial existiert. Redaktionelle Drop-Frame-Zählung bedeutet hier
keine Bestätigung gelöschter oder eingefügter Rohkamerabilder.

Ohne Aufprallgeschwindigkeits-Anker testen wir eine idealisierte
Fall-Kinematik in der hydrophoben Seitenspur mit direkter Schwerkraft.
Bei konstantem Schritt dt, Skalierung S=35 px/57,2 mm und
zentriertem normiertem Bildindex x ∈ [-1,1] lautet das Modell
y_px = a + b*x + q*x², q = (g*S/2)*(h*dt)² ≥ 0, h=halbe Fensterlänge.
Koordinatenprojektion, konstanter Schritt, Messhülle ±epsilon_px
und monotoner Flug (b≥2q) sind Annahmen, keine Provenienzbefunde.
Das Programm bildet aus den paarweisen Abstandsbedingungen die
zulässige Schnittmenge des q-Intervalls; der Grenzfall dt=0 steht
für fehlende positive untere Schranke, nicht für eine Kamera.

Bei n1033–1051 und konditionaler Messhülle ±1 px bleibt dt zwischen
0 und ca. 2,72 ms zulässig. Sowohl 1,020 als auch 1,250 ms sind möglich.
Unsicherheit der Perspektive, Pixelkantenerfassung, Montage und
Out-of-plane-Bewegung vergrößert die offene Zeitfrage; physikalische
Postkontaktzeiten lassen sich nicht aus diesem Anflugintervall herleiten.

## Reproduktion
 
    g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Wconversion -Werror audit_stage17.cpp -o audit-stage17
    ./audit-stage17 ORIGINAL.mpg ORIGINAL.m2v realfilm-anflug-pixel.csv

Erforderlich für Freigabe: verifizierbare originale Bildpaare mit
Trigger-/Kamerataktinformationen und Aufnahme→Montage-Zuordnung,
oder unabhängige eindeutige zeitmarkierte Bildanker für die Zielsequenz.
