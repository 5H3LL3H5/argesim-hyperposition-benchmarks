# Balancierter Wand-Kapillarimpuls: ein Schritt

C++20 verbindet die nichtperiodische MAC-Projektion und die rekonstruierte
Wandkrümmung auf derselben Innenflächenliste. Prädiktor und Druckgradient
verwenden dieselbe diskrete Mobilität und dieselbe Flächendifferenz.
Konstantes κ ergibt daher die exakte diskrete Drucksprunglösung
p'=σκ(α−Mittelwert(α)), bis auf die Toleranz des Drucksolvers.
Aktive Flächen ohne belegte Krümmung führen zu Abbruch anstatt zu
stillschweigendem Weglassen; ungenutzte Flächen besitzen keine Krümmung.

Die Testdaten sind zwei lokale dreidimensionale Kappenabschnitte im selben
physikalischen Ausschnitt, jeweils 32/64/128 Rasterpunkte pro Längeneinheit,
statische VOF-Geometrie, 68° und 120°, Δt=0,004 s. Der bekannte horizontale
Graphast wird in den Tests für die Stencilränder fortgesetzt; das ist keine
automatische, globale Stencilqualifikation. Die reine Phase links und rechts
und der stetige Graph sind Voraussetzung.

- Konstant: erwarteter Drucksprung 0,346666666667 Pa und berechnete
  Restgeschwindigkeit unter 5,91e−16 m/s.
- Rekonstruiert auf dem feinsten Raster: 0,34671108 Pa (68°) und
  0,34663557 Pa (120°), maximale Restgeschwindigkeiten 2,46e−7
  und 4,78e−7 m/s. Die Geschwindigkeit konvergiert nicht monoton.
- Maximale Divergenz über alle Proben <2,23e−13/s; interne Druckarbeit
  und diskrete Impuls-Arbeitsbilanz schließen im Rundungsbereich.
  Gemessen wird die flächengewichtete Impulsbilanz ohne gemeinsamen
  dualen Zellvolumenfaktor. Das ist keine Bilanz der bewegten Oberfläche.
- Fehlende Krümmung auf aktiver Fläche absichtlich injiziert und
  nachweislich abgewiesen. Optimierter Lauf und UBSan lieferten
  dieselbe Tabelle (`sh check.sh`).

**Grenze:** Ein tatsächlich berechneter Druck- und Geschwindigkeitszustand,
aber ein eingefrorener lokaler VOF-Ausschnitt, ohne Haftreibung, ohne
Transport oder vollständigen Wandtropfen. Kein PASS für M32/M33.
