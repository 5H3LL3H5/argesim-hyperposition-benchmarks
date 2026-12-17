# 120°-Wandtropfen: Höhenkrümmung am gespeicherten Abbruch

Nur Offline-Auswertung des unveränderten 64³-Zustands vor Schritt 7.
Die Phasenwerte und das ursprüngliche Flächeninventar werden per
SHA-256 geprüft; kein Neustart und keine Änderung im Solver.

Für die 53 ursprünglich fehlenden inneren Flächen mit |Δα| > 10⁻⁸
wurden die Endzellen geprüft. Es werden beidseitige Höhenstencils
nur ab Zellindex z=1 verwendet; der einseitige Wandabschluss ist
bewusst ausgeschlossen. Der Diagnosewert ist die größte Abweichung
von reinen Endzellen und monotonem Verlauf im betrachteten
Höhenfenster. Er ändert weder Alpha noch eine Solver-Toleranz.
Für jedes diagnostisch mögliche Fenster werden unmodifizierte
Volumina summiert und ihre Krümmung verglichen.

Bei striktem Nullresiduum erreicht der hier betrachtete Teiltest
keine der 53 Flächen. Bei 10⁻¹⁸, 10⁻¹⁵ und 10⁻¹² sind jeweils genau
43 abgedeckt. Bei diesen Ankern gibt es keinen konkurrierenden
Achsenkandidaten. Die Krümmung ändert sich bei gleicher Endzelle
und Achse über alle zulässigen Fenster um höchstens 1,57e−13 m⁻¹.
Über beide Endzellen einer Fläche beträgt die größte Spanne
0,005036 m⁻¹ (8,010958 bis 8,015993 m⁻¹). Die frühere mögliche
Abdeckung aller 53 schloss separate verkürzte Wandstencils ein
und ist nicht mit der hier nachgewiesenen Innenabdeckung gleichzusetzen.

Befund: Für diese 43 Flächen ist das sichtbare Hindernis die exakte
Prüfung der Spalten, nicht eine ausgeprägte Breitenabhängigkeit
der gemessenen Kandidaten. Das belegt keine allgemeine
Fronttrennung, keinen korrekten Kontaktwinkel und keine
dynamische Stabilität. Insbesondere gibt es keine Freigabe für
einen pauschalen Schwellwert, für die zehn verbleibenden starken
Flächen oder die übrigen 58 schwächeren. Vor einem veränderten
gekoppelten Schritt Wandabschluss, dünne Lamelle und nahe getrennte
Fronten separat sichern und Druck/Restgeschwindigkeit bilanzieren.

Vier unabhängige Kontrollfälle:
`python3 -m unittest -v test_width_audit.py`.
Reproduktion mit den privaten Eingaben:
`python3 width_audit.py CHECKPOINT ORIGINAL_FACE_CSV`.
