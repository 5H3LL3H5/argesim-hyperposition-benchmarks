# ARGESIM Band I-III: Korrekturen zum Fachreview vom 7. Dezember 2026

Basis des Diffs: 626456e6f2127167b7db0e244ca22726bf40cd48
(rev/v12-visual-didactics). Dieses Paket aendert keine Solveralgebra,
Trainingsdaten, CFD-Laeufe oder eingefrorenen Release-PDFs.

| ID | Korrektur im Quellstand | Gezielte Abnahme |
| --- | --- | --- |
| F01 | III.9 beschreibt implementierte Heuristik und optionalen Rueckfall; Projektion, Adjungierte und Akzeptanztest sind getrennt. Klassendocstring korrigiert. | Algorithmus gegen Codepfad ohne Kalibrierung/ohne Rueckfall abgleichen; keine Fehlerschranke aus OOD ableiten. |
| F02 | II.7: Erst eigener/neuer quantisierter Meldezustand, dann Steigung, dann Termin; simultane Meldungen als Beutel. | Skalarfall und zwei gleichzeitig faellige gekoppelte Komponenten. |
| F03 | II.2: nach Ablehnung kleineren Mindestschritt pruefen; sonst Abbruch ohne Wiederholung; kurzer letzter Schritt nur bei Akzeptanz. | Mindestschritt-/Endrest-Gegenbeispiele und erfolgreicher Mindestschritt-Retry. |
| F04 | III.8: von der idealisierten Zerlegung zum zusaetzlichen diskreten Netzauswertungsterm; Punktwerte nur mit Regularitaet. | Identischer Eingang auf 8/16 Punkten; direktes DFT-Aliasing nach Quadrierung. |
| F05 | III.8: Ausgabe-Sinusbasis/Projektion/Paritaet statt Garantie aus Eingangsspiegelung. | Phasenrotation einer ungeraden Vierpunktfolge. |
| F06 | III.8: Ma et al. (Residual-/Quantiloperator) und lokaler Gauss-NLL-Prototyp getrennt. | Text, UQ-Tabelle und Bildunterschrift bezeichnen die richtige Konstruktion. |
| F07 | Band I: Pendelfehler aus sin(phi)-Linearisierung statt Spezialfunktion; Idealmodell/Validierung getrennt. | Periodenrechnung bei 60 Grad. |
| F08 | III.4: Quellzellflaeche 1/4, Druckdifferenz 2/3, Injektivitaet 3/2. | Drei dimensionslose Verhaeltnisse. |
| F09 | III.10: Stabilisierbarkeit/Detektierbarkeit fuer diskretes stabilisierendes LQR, nicht volle Steuerbarkeit. | Diskrete Riccati-Gegenprobe mit stabilem nicht steuerbarem Modus. |
| F10 | III.8: unpaariger Gittertest isoliert Stencil-Effekt nicht. | Seeds 42201/42299 im unveraenderten Studiencode. |
| F11 | III.8: Batch-Zeit pro Profil in Text, Plot und Tabelle; kein Batch-1-Messwert. | Gleiche Ergebnisdaten; Achsen- und Referenzlabel des neu gerenderten Plots. |
| F12 | III.8: DST-Strang statt FD, Gitter- und Punktwolkenaufgabe getrennt, Ergebnis nur fuer den Versuchsaufbau. | Strang-Spektralschritt und Testdefinition mit den Beschriftungen abgleichen. |
| F13 | II.7: Lipschitz-Konstante, Anfangsfehler und integrierter Defekt im Gronwall-Budget; Ereigniszahl getrennt. | Beschraenkter, aber nicht mit dem Quantum fallender Defekt. |

Weitere konkrete Korrekturen: I.1/I.3 ohne verpflichtende Rateaufgabe,
Polordnung m+1, dichte Ausgabe als Naeherung, QSS/NO-Vorteile bedingt,
Endzeitklemme ohne ueberzogenes Versprechen, CoDA-NO-Grammatik.
Der NO-Einstieg fuehrt Feldoperator, Stabgleichung, zwei Daempfungsmoden
und Faltung vor den Tensorformen ein. Der Statusschluessel unterscheidet
Originale, lokale Prototypen, strukturierte Referenzen und Entwuerfe.
Die Anzeige vereinheitlicht Uebung und Vertiefung; historische
Quellschluessel bleiben lesbar und offene Forschungsfragen separat.

## Pruefung und Reviewgrenze

- Band I/II: die acht gezielten Gegenproben mit
  python -B tests/test_textbook_review_band12.py.
- Band III: sechs kleine Standardbibliotheks-Checks in
  tests/test_book_review_band3.py (bei installiertem pytest:
  python -m pytest -q tests/test_book_review_band3.py).
- Der neue Vergleichsplot benutzt die vorhandenen M4-JSON-Daten ohne
  Neutraining. Die interne Kennzahl und der alte Datenbezeichner
  Classical-Strang-FD wurden nicht umbenannt.
- Der fokussierte Quelltest ersetzt keinen kompletten Buecherbau
  und keine visuelle Abnahme, keine Nachmessung der Batch-1-Latenz
  und keine Validierung eines CFD- oder NO-Verfahrens.
- Vor Integration: unabhaengiges Review der betroffenen Seiten und
  Querverweise gegen den finalen PR-Head, normaler v12-Reviewpfad.
