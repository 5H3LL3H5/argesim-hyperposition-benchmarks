# Wassereintritt einer Billardkugel: nächste 100 Meilensteine

Arbeitsauftrag vom 17.12.2026. Bezug: ARGESIM-Forschungsbranch `research/water-entry-cpp20`, Ausgangscommit `63be086177cd66e1dd2b5b7cbd9c79b4eb84a5a6`, Studie v11.5 §25. Die Liste zerlegt und erweitert die bisherigen 20 Etappen; sie stellt keine 100 bereits erledigten Schritte dar. Unabhängige Arbeit (besonders Originaldaten) läuft parallel. Die Reihenfolge ist eine Abhängigkeitsstruktur, kein Versprechen über Dauer oder offline nicht belegte Messdaten.

**Endabnahme:** Zwei physikalisch geprüfte, reproduzierbar berechnete Aufprallfälle (68°/120°), quantitative Vergleichsmetriken, getrennte Unsicherheiten und zwei synchronisierte Real–Sim-Filme. Prüffälle und Zwischenstände werden ausschließlich auf dem Forschungsbranch veröffentlicht; Originalmedien bleiben privat.

## Transport und geometrische Erhaltung

1. [ ] Ungesplittete konstante 3D-Translation: Zellteile mit Kanten- und Eckempfängern disjunkt remappen; analytische Schräge und Rücklauf bestehen.
2. [ ] Eine flächennormale, zeitintegrierte MAC-Trägervolumen-API festlegen; jede interne Fläche wird genau einmal verwaltet und im Nachbarn mit Gegenzeichen verbucht.
3. [ ] Aus MAC-Flüssen ein lokal divergenzfreies Rekonstruktionsfeld erzeugen; sein Integral auf jeder Zellfläche muss den ursprünglichen Fluss reproduzieren.
4. [ ] Für räumlich variable Geschwindigkeiten Rückverfolgung an Zellkanten implementieren; eigenständige Zeitverfeinerung gegen bekannte Charakteristiken.
5. [ ] Quell- und Zielpolygone in geschlossene Volumina überführen; Orientierungs-, Deckungs- und Überlappungsprüfung für Kanten, Ecken und periodische Naht.
6. [ ] Zerlegung auf unabhängige Referenzquader und Scherabbildungen prüfen; abgeschnittene, überlappende oder ungefüllte Volumina müssen erkannt werden.
7. [ ] PLIC an Rückverfolgungsvolumina schneiden; Wasser und Luft müssen pro Teilvolumen das Trägervolumen schließen.
8. [ ] Zielzellfüllung aus konservativen Überträgen aufbauen; keine doppelte Entnahme und kein Clipping der Zellfüllung.
9. [ ] Analytischen variablen Scherfall aus dem Zeilenprüfer gegen den neuen allgemeinen geometrischen Pfad rechnen; beide Geschwindigkeitsvorzeichen und stagnierende Zonen.
10. [ ] Nichtlinear verzerrte Phase mit Umkehr rechnen; Gitter-, Zeitschritt- und Rückkehrfehler gegen Upwind und die unabhängigen Charakteristiken ausweisen.

## Impuls, Druck und numerische Stabilität

11. [ ] Dieselben Phasenflüsse für Wasser-/Luftmasse und Impuls verwenden; diskrete Dichte vor und nach dem Schritt daraus rekonstruieren.
12. [ ] Uniforme Geschwindigkeit bei transportiertem Dichtesprung erhalten; numerische Beschleunigung und Energieänderung unabhängig vom Massenfehler prüfen.
13. [ ] MAC-Druckkorrektur und tatsächlichen post-projizierten Gesichtsfluss abgleichen; Divergenz und GCL auf demselben Zeitlevel auswerten.
14. [ ] Prüfen, dass ein reiner Druckoffset keine resultierende Grenzflächen- oder Körperkraft ändert.
15. [ ] Geometrische Zeitschrittgrenze aus lokalem Ausstrom und Rückverfolgung ableiten; Gegenprobe, bei der ein einzelner CFL den Mehrflächenfall nicht absichert.
16. [ ] Volumen-, Impuls- und Energierechenwege auf Gleitkommasensitivität prüfen; nahezu leere und nahezu volle Zellen als gezielte Negativfälle.
17. [ ] Für unzulässigen Zeitschritt kontrolliertes Verwerfen und Wiederholen prüfen; keine Teilschritte oder Ausgaben aus dem verworfenen Zustand übernehmen.
18. [ ] Variable Viskosität und symmetrischen Spannungstensor an getrennten Herstelllösungen prüfen; Normal- und Schubanteil isolieren.
19. [ ] Den geschichteten Python/C++-Referenzfall gegen den integrierten Viskositätspfad vergleichen; falsche arithmetische Grenzflächenmittelung muss auffallen.
20. [ ] Regressionsmatrix für Auflösung, Zeitschritt und Compiler aufzeichnen; bitgleichen Neustart nur innerhalb seiner nachgewiesenen Plattformgrenze zusagen.

## Kapillarität und freie Oberfläche

21. [ ] Krümmung und Benetzungsgeometrie auf anisotropen Zellen in SI-Einheiten testen; falsche Skalierung muss scheitern.
22. [ ] Krümmungsstencils nahe einer zweiten Grenzfläche prüfen; keine ungeprüfte Übertragung von einem getrennten Tropfen.
23. [ ] Kapillarkraft und Druckgradient neu am bewegten Füllgrad auswerten; die bisherige Einzelschrittkontrolle durch eine reale Mehrschrittkontrolle ergänzen.
24. [ ] Statischen freien Tropfen über eine dokumentierte Kapillarzeit verfolgen: Drucksprung, Formdrift und größte parasitäre Strömung.
25. [ ] Beim selben Tropfen Gitter und Zeitintervall getrennt verfeinern; absoluten Geschwindigkeitsfehler und normierten Fehler über dieselbe Zeit berichten.
26. [ ] Rein viskose Abklingprobe von rein kapillarer Probe trennen; Schwingungsdämpfung nicht mit numerischer Dissipation verwechseln.
27. [ ] Schwach verformten Tropfen als dynamische Referenz prüfen; Frequenz, Phase und Dämpfung gegen analytische Kleinsignal- oder unabhängige Referenzlösung.
28. [ ] Engen Luftspalt und dünnen Wasserfilm bei unterschiedlichen Auflösungen prüfen; auflösungsbedingtes Zusammenfallen ausdrücklich ausweisen.
29. [ ] Phasentopologie bei Abriss über konservierte Flächen- und Volumengrößen verfolgen; Konnektivität allein ist kein geometrischer Nachweis.
30. [ ] Für Aufprall-Läufe dokumentierte Kapillar-, Advektions- und Viskositätsgrenzen gemeinsam anwenden; gezielte Tests knapp unter und über den Grenzwerten.

## Benetzung und bewegter Festkörper

31. [ ] Wand-Geistervolumen nur für die geometrische Rekonstruktion verwenden; in der physikalischen Massenbilanz muss es fehlen.
32. [ ] Ruhenden Wandtropfen mit 68° lösen; Winkel, Volumen, Drucksprung und Energiestabilität am tatsächlich berechneten Feld prüfen.
33. [ ] Ruhenden Wandtropfen mit 120° lösen; Überhang, Volumen und Drucksprung unabhängig aus dem Feld auswerten.
34. [ ] Sessile Tropfen auf verschiedenen Wandorientierungen testen; Netzachsen dürfen die Benetzung nicht heimlich bestimmen.
35. [ ] Bewegte Kontaktlinie mit einem expliziten Benetzungs-/Schlupfmodell prüfen; statischen und dynamischen Winkel getrennt ausgeben.
36. [ ] Benetzungshysterese nur als optionales Modell hinzufügen; ohne gemessene Parameter als Sensitivitätsvariante kennzeichnen.
37. [ ] Das vorhandene Kugel-Sweep-Modul mit dem allgemeinen Fluid-GCL verbinden; neu geöffnete und geschlossene Flüssigkeitszellen prüfen.
38. [ ] Undurchlässigkeit und tangentiale Randbedingung an ruhender und vorgeschrieben bewegter Kugel aus den Fluidfeldern messen.
39. [ ] Diskrete Körperbewegung über Zellgrenzen prüfen; keine künstliche Massenkorrektur und kein Kraftsprung allein wegen des Zellwechsels.
40. [ ] Reibung, Bewegung und Kapillar-Kontaktlinie an derselben Kugel zusammenführen; thermodynamisch konsistentes Vorzeichen und keine doppelte Kontaktlinienkraft.

## Kräfte, Kopplung und Gesamtbilanzen

41. [ ] Hydrostatischen Auftrieb aus gelöstem Druckfeld mit analytischer verdrängter Wasser- und Luftmasse vergleichen.
42. [ ] Viskose Kugeltraktion aus gelöstem Geschwindigkeitsgradienten in einem unabhängigen einfachen Strömungsfall prüfen.
43. [ ] Traktionsquadratur und Ortsinterpolation getrennt verfeinern; resultierende Kraft und Moment um einen gemeinsamen Bezugspunkt messen.
44. [ ] Vorgegebene Translation mit Kraft-Rückwirkung prüfen; Gegenimpulse im Körper und im Fluid müssen paarweise schließen.
45. [ ] Vorgegebene Rotation mit Moment-Rückwirkung prüfen; Drehimpuls auch um einen versetzten Bezugspunkt kontrollieren.
46. [ ] Freie Kugel als gekoppelten Körper fortschreiben; hydrostatisches Gleichgewicht oder unabhängige Bewegungskontrolle reproduzieren.
47. [ ] Zeitliche Kopplungsiteration zwischen Körper und Fluid prüfen; Abbruchkriterium, Kraftversatz und mögliche numerische Instabilität belegen.
48. [ ] Physikalische Audit-Ausgabe aus tatsächlichen Feldintegralen versorgen: beide Phasenmassen, Impuls, Drehimpuls und äußere Flüsse.
49. [ ] Energiequellen trennen: reversible Speicherung, Grenzflächen- und Benetzungsenergie, Arbeit, Viskosität und numerisches Restglied.
50. [ ] Prüfen, dass sich kurzfristige Energiefehler nicht durch Aufsummieren wegmitteln; Maximalrest, kumulative Drift und Fehlerbudget ausweisen.

## Belastbare Referenzfälle B-I und B-II

51. [ ] Aus Publikation, Archiv und Film eine fallgenaue Eingabematrix mit Quelle je Feld erstellen; unbekannte Größen nicht als Messwerte eintragen.
52. [ ] Kugeldurchmesser, Masse, Auftreffgeschwindigkeit und Sollwinkel in einem versionierten SI-Profil festhalten; Re, We und Fr unabhängig gegenrechnen.
53. [ ] Experimentgeometrie und Wasserstand verifizieren oder modellierte Ersatzgrenzen offen deklarieren und Gebietssensitivität prüfen.
54. [ ] Randbedingungen für Atmosphäre, Beckenboden und Wände qualifizieren; künstliche Reflexion oder Luftverlust darf Ergebnis nicht treiben.
55. [ ] Anfangszustand mit belegter Auftreffgeschwindigkeit und ohne unbelegte Abwurfhöhe herstellen; ballistischen Übergang konsistent anwenden.
56. [ ] Die beiden Fallprofile prüfen: Benetzung wird gezielt verändert, alle übrigen nominalen Parameter bleiben gleich, Unsicherheiten bleiben sichtbar.
57. [ ] Vorab Vergleichsgrößen und Toleranzen fixieren: Zeit, Länge, Geschwindigkeit, Krone, Kavität und beobachtbare Abrissereignisse.
58. [ ] Testbare Stopkriterien für Aufprallrechnung festlegen: CFL, Bilanz, Restfehler, instabile Kraft, unzulässige Randdurchdringung.
59. [ ] Parameterunsicherheit getrennt von numerischem Fehler ermitteln; besonders Einfluss der Winkel- und Geschwindigkeitsintervalle.
60. [ ] Vorab Prüfplan für unabhängige Reproduktion festlegen; keine Anpassung der Kriterien an bereits gerenderte Ergebnisse.

## Läufe, Wiederanlauf und Evidenz

61. [ ] Technisch qualifizierten Runner und CPU-/Speicherbudget für beide Fälle bestätigen; kein stiller Start auf überlastetem poi.
62. [ ] Für den gekoppelten Zustand prüfsummengesichertes Checkpoint-Format inkl. Ereignissen, Fluss- und Energie-Ledger definieren.
63. [ ] Abbruch und Wiederanlauf am gekoppelten Kleinfall testen; Vergleich gegen ununterbrochenen Lauf bis zum selben Zeitschritt.
64. [ ] Minimalen gekoppelten B-I-Piloten ausführen; freie Oberfläche, Kugel, Druck und Kräfte an einem klaren Zeitintervall beobachten.
65. [ ] Minimalen gekoppelten B-II-Piloten mit demselben Integrator ausführen; keine getrennte Tuning-Variante als Vergleich ausgeben.
66. [ ] Ersten Kontakt in beiden Läufen gegen die ereignisbasierte Referenz vergleichen; Zeitschrittüberschreitung und Abstandstoleranz prüfen.
67. [ ] Pro Fall B-I und B-II die erforderliche Gitterstudie rechnen; quantifizieren, welche Kavitäten- und Kroneffekte aufgelöst sind.
68. [ ] Zeitstudie bei identischem Gitter rechnen; Stabilität und Ereigniszeit sensitiv gegen Schrittweite prüfen.
69. [ ] Beide Produktionsläufe mit exakt dokumentiertem Commit und Eingaben abschließen; endgültige Zustände und Zeitreihen unverändert sichern.
70. [ ] Felder, Metadaten, Stopbedingungen, Logs und Ausgabedateien automatisch auf Vollständigkeit und Konsistenz prüfen.

## Originalfilm: Zeit, Optik und Beobachtung

71. [ ] Quellenidentität der endgültig ausgewählten Realclips an SHA-256, Dateiversion und Szenenausschnitt binden.
72. [ ] Verifizierte Zuordnung Rohaufnahmetakt → Cornell-Bildindex beschaffen oder aus Quellen mit belastbarer Unsicherheit nachweisen.
73. [ ] Absolute Zeitvalidierung sperren, wenn nur Wiedergabe-PTS oder nominelle 800 fps vorliegen; verfügbare Aussagen separat kennzeichnen.
74. [ ] Seitenansicht räumlich kalibrieren; Kugeldurchmesser, Sichtgeometrie, mögliche Brechung und Projektion als Unsicherheiten führen.
75. [ ] Draufsicht räumlich kalibrieren; Perspektive und Verzeichnung von geometrischer Unsicherheit trennen.
76. [ ] Linken und rechten Versuch sowie Seiten-/Draufsichten auf getrennte Frame-zu-Zeit-Zuordnungen und Schnittwechsel prüfen.
77. [ ] Erstkontakt aus sichtbaren Originalbildern als Intervall annotieren; unabhängige Annotation mit Abweichungsmaß.
78. [ ] Krone und Kavität aus den Originalen verfolgen; unsichtbare Randbereiche mit expliziten Masken statt Ersatzwerten behandeln.
79. [ ] Oberflächenverschluss und tiefe Abschnürung für die betreffenden Fälle getrennt annotieren; topologische Verwechslungen als Negativfall.
80. [ ] Zwei Prüfer oder zwei unabhängige Auswertungswege für wichtigste Bildmessungen vergleichen und Beobachtungsunsicherheit einfrieren.

## Synchronisierter Real–Sim-Vergleich

81. [ ] Simulationsfelder in derselben Seitenkamera projizieren; Kalibrierung anhand nicht zum Fit benutzter Punkte prüfen.
82. [ ] Simulationsfelder in derselben Draufsicht projizieren; perspektivische 3D-Zusatzansichten getrennt kennzeichnen.
83. [ ] Real- und Simulationsdaten auf dieselbe belegte Zeitbasis bringen; kein nachträgliches Ereignis-Stretching.
84. [ ] Vergleich der Kugelbahn, Vertikalgeschwindigkeit und sichtbaren Eintauchtiefe für B-I und B-II in Mess- und Simulationseinheiten.
85. [ ] Kontur- und Zeitvergleich von Krone, Kavität und beobachtbaren Abrissen; Unsichtbares oder unbelegtes als solches ausweisen.
86. [ ] Den qualitativen Unterschied 68°/120° und die quantitativen Metriken gegen die vorab festgelegten Passgrenzen prüfen.
87. [ ] Film B-I aus genau den validierten Daten erzeugen: jeweils Original und Simulation in Seiten- und Draufsicht gemeinsam.
88. [ ] Film B-II aus genau den validierten Daten erzeugen; identische Messbeschriftung und Zeitkonvention wie B-I.
89. [ ] Beide Vergleichsfilme technisch dekodieren und visuell stichprobenartig prüfen; Timestamps, Kameralabel und Bezug zu CSVs verifizieren.
90. [ ] Unabhängige Film- und Metrikabnahme durchführen; fehlende reale Beobachtung, ausgeschlossene Kriterien und legitime Restfehler dokumentieren.

## Endabnahme, Ablage und Folgepfade

91. [ ] Endgültige Bilanzdateien der beiden geprüften Läufe unabhängig gegen §21 prüfen; keine bloße Bildfreigabe als Physiknachweis.
92. [ ] Auflösungs- und Sensitivitätsberichte an exakt dieselben Fallprofile und Originalsequenzen binden.
93. [ ] Alle finalen Farben, Symbole, Achsen und Einheiten in Film und Studie auf Konsistenz prüfen; keine nicht gemessene Tiefeninformation suggerieren.
94. [ ] Reproduzierbares ZIP aus C++-Quellen, Fallprofilen, Builds, Prüfsummen, Messergebnissen und Filmrezept erstellen.
95. [ ] Aus einem leeren Verzeichnis anhand der Anleitung Build, Tests und Artefaktprüfung nachvollziehen.
96. [ ] Private Originale und freigegebene Vergleichsfilme getrennt ablegen; öffentliche Branchdateien auf Drittmaterial und private Pfade prüfen.
97. [ ] Letzten geprüften Stand normal auf den Forschungsbranch pushen und Commit/Tree/Dateien zurücklesen; main und v12 unangetastet lassen.
98. [ ] Exakten DoD-Status mit Links zu Film B-I und B-II, Messnachweisen und reproduzierbarem Paket liefern; bei fehlendem Gate explizit offen bleiben.
99. [ ] Geprüfte FV/VOF-Referenz einfrieren. Weitere LBM-, NO- oder Hybridvarianten nur als separate Erweiterung gegen dieselben Referenzen prüfen.
100. [ ] Fortsetzungsautomation erst nach verifizierter vollständiger Lieferung beenden; bei No-Go Ursache, letzte gültige Revision und nächste unabhängige Arbeit festhalten.
