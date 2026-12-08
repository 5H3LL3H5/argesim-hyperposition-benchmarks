# Band I: To-do-Liste zum Tiefenreview

Abgleich vom 8. Dezember 2026 mit `main` bei [cf868f8](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/commit/cf868f81e6c95e746a27465892c792796013c974), nach Integration von #140. Der [Originalbericht](reports/ARGESIM_Band_I_Tiefenreview_2026-12-07.md) untersuchte die frueheren Staende `8957cd9` und `626456e`. Die 16 IDs bezeichnen dessen P2-Befunde. Sieben wurden in #142 integriert. Die neun verbleibenden nummerierten Befunde sind in diesem Folgepaket bearbeitet. Den weiteren Buchauftrag fuehrt [#124](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/124).

## Erste Korrekturen und ihre Nachweise

| ID | Stelle | Was sich pruefen laesst |
|---|---|---|
| R01 | I.3, Ausloeschungsgrafik, Teilbild B | Beide binary64-Formeln erhalten denselben Eingang. Die alternierende Dezimalreihe mit 80 Arbeitsstellen begrenzt den Abbruch durch das erste ausgelassene Glied. Gegenprobe mit rationalen Teilsummen. Bei x = 0,1 liegt der relative Fehler der stabilen Formel im Prueflauf bei 7,55e-17. |
| R02 | I.5, Heun-Listing | Zwei gepruefte Stufen pro Schritt. Der Lehrcode meldet Zeitstillstand vor dem ersten Funktionsaufruf sowie ein erschoepftes Schrittbudget, Dimensionsfehler und nichtendliche Werte. Ein verkuerzter letzter Schritt eines zweidimensionalen Problems erreicht den richtigen Endwert. |
| R03 | I.4, Klassifikation | Ein Wechsel der Zeiteinheit erhaelt den Satteltyp fuer Faktoren von 1e-200 bis 1e200 in der Gegenprobe. Die normierte Matrix liefert bei unsicherem Vorzeichen eine Diagnose. Eine geschaetzte Jacobi-Matrix hat zusaetzlich Modell- und Differenzenfehler. |
| R04 | I.3, Brent-Algorithmus und Python-Sonde | Die rationale Nullstelle 1 + 2^-53 liegt zwischen 1 und dem direkten binary64-Nachfolger. Das ausgefuehrte Listing liefert die Klammer und die Diagnose `time_resolution`. Der Algorithmuskasten behandelt auch exakte Treffer und das Iterationslimit. |
| R06 | I.3, Dosierpumpe | Bei 32 Teilintervallen betraegt die a-priori-Schranke 0,162760 ml. Die unabhaengige Referenz ueber die Fehlerfunktion ergibt 0,059878 ml tatsaechlichen Fehler. 41 Intervalle genuegen fuer die Garantie ueber die Schranke. |
| R08 | I.5, Riccati-Gleichung des Pruefwagens | Die gedruckten Grenzen 0,455544526081 und 0,455544526083 m/s schliessen beide rationalen Schranken nach aussen ein. Die obere Grenze liegt unter der Schaltschwelle von 0,48 m/s. |
| D05 | I.8, RATTLE-Start | Auf der Basis prueften der Integrator, der Einzelschritt und der Algorithmuskasten bereits Lage und Tangentialitaet. Der verbleibende Textfehler betraf den angeblich zwingenden Startabbruch jedes DAE-Loesers. I.8 beschreibt jetzt den RATTLE-Eingabefehler und die Initialisierungsmoeglichkeit bei geeigneten Index-1-Systemen. |

Die Regressionen laden die tatsaechlichen Listings aus den TeX-Quellen. Der Figurentest verwendet eine eigene rationale Referenz. Die vorhandene RATTLE-Probe prueft beide unzulaessigen Starts und einen zulaessigen Vorwaerts-/Rueckwaertsschritt.

```sh
python3 -m unittest discover -s tests -p test_band1_review_examples.py -v
python3 -m unittest discover -s tests -p test_textbook_review_band12.py -v
python3 -m unittest tests.test_deep_review_runtime.QSSCalendarReviewRegressions.test_rattle_rejects_inconsistent_initial_state -v
```

## Weitere neun P2-Korrekturen und fachliche Gegenproben

| ID | Gemeinsame Bearbeitungsstelle | Pruefgegenstand der Korrektur |
|---|---|---|
| R05 | I.2, RC-Kreis, Modellierungsalgorithmus, Merksatz und Zusammenfassung | Residual-DAE und reduzierte ODE konsistent benennen. Fuer R ungleich null den algebraischen Strom aus der Maschengleichung eliminieren und beide Darstellungen mit konsistenten Daten vergleichen. |
| R07 | I.2, C01, Aufgaben und Loesungen I.1.4/I.2.4 | Die gewichtete Defektkonzentration 3r+2m+f in F-Zentren-Aequivalenten benennen. Die Bilanz ableiten, LiF-Versuch, gemessenen Fluss und Beobachtungsgleichung anhand der Primaerquelle zuordnen. |
| D01 | I.7, Handrechnung zu Newton, Abgleich mit I.7.2 | G(17/27) als 19/729 berechnen und den Vergleich mit dem Voll-Newton-Residuum 1/441 am gedruckten Beispiel pruefen. |
| D02 | I.7, eingefrorene Ableitung und Versuch in newton.py | Den Fixpunkt und den lokalen Kontraktionsfaktor herleiten. Residuen nach 40 und 90 Schritten pruefen und den Budgetabbruch fachlich einordnen. |
| D03 | I.7, Radau-Blocksystem und ESDIRK-Faktorisierung | Im Voll-Newton-Verfahren die Bloecke delta_ij I - h a_ij J_j ableiten. Fuer die Kroneckerform den gemeinsamen Jacobian voraussetzen und die Bedingung fuer die Wiederverwendung einer Faktorisierung nennen. |
| D04 | I.8, Kasten zur direkten Index-3-Diskretisierung | Fuer das kartesische Pendel die im Bericht angegebene 5-mal-5-Matrix mit det = -h^2 nachrechnen. Die Anforderungen von RK45 und einer impliziten DAE-Diskretisierung einzeln angeben. |
| D06 | I.9, Herleitung der Saltationsmatrix | Transversalitaet und Regularitaet der Fluesse, des Guards und des Resets festlegen. Das C1-Reset mit Rest abs(u)^(3/2) gegen die gewaehlt formulierte Restordnung pruefen. |
| D07 | I.9, Eventschleife und Hybrid-API | Isolierung und anschliessende Lokalisierung ausarbeiten. Am quadratischen Zweifachdurchgang strukturierten StateThreshold, allgemeinen Callback und passende Segmentierung ausfuehren. Mikroindex und Ereignisbudget im Kasten nachziehen. |
| D08 | I.10 und Loesung I.10.4 | Zielgroesse und Fehlernorm mit Einheit auswaehlen, zuerst den Zeitfehler bei festem Gitter gegen eine semidiskrete Referenz pruefen, dann das Ortsgitter verfeinern. Voraussetzungen der TVD-Aussage und Alternativen zur steifen Zeitintegration benennen. |

Die Probe fuer R05 fuehrt die implementierte RC-Residualgleichung vor und nach dem Quellensprung aus. R07 wird mit und ohne Bestrahlung gegen die produktive rechte Seite geprueft. D01 und D02 vergleichen die beiden Newton-Residuen mit exakten Bruechen und trennen den Abbruch nach 40 Korrekturen von der Konvergenz. D03 folgt durch blockweises Differenzieren nach dem jeweiligen Stufenwert. D04 laesst sich per exakter Determinantenentwicklung pruefen. D06 verwendet einen transversalen C1-Reset mit Rest der Ordnung 3/2. Fuer D07 laeuft derselbe Zweifachdurchgang mit drei Guard-Konfigurationen. D08 legt Fehlernorm, Einheit, feste Zeitreferenz auf jedem Gitter und ein separates Schaltzeitbudget fest.

Die Befehle fuer die neuen Gegenproben lauten `python3 -m unittest discover -s tests -p test_band1_deep_review.py -v` und `python3 labs/core_bachelor/experiments/beispiele/rc_kreis.py`.

## Einfuehrung und didaktische Nacharbeit

- [x] Vorwort: Die Kleinwinkellinearisierung und das elliptische Referenzmodell waren auf der Basis bereits erklaert. Die Uebersicht unterscheidet nun ebenfalls numerische Verifikation und Validierung an Messungen.
- [x] I.3: Auf der Basis war die Polordnung m+1 bereits korrigiert. Der Text nennt nun auch die Notwendigkeit des rationalen Ansatzes im Liouville-Kriterium. I.3.2 traegt denselben Titel zur Gauss-Quadratur wie die Loesung. Die Fehlerbalance Ah^p+B/h und die Stichproben der Differenzentabelle stehen in ihrem jeweiligen Gueltigkeitsbereich.
- [x] I.4: Der Startwert fuer zentrale Differenzen bezieht sich auf die Groessenordnung der dritten Wurzel der Maschinengenauigkeit in skalierten Koordinaten.
- [x] I.6: Die aktuelle Leitfrage beschreibt Naeherungswerte zu frei waehlbaren Zwischenzeiten. Die fruehere Aussage ueber beliebig genaue Messwerte war bereits ersetzt.
- [x] I.10: Laufzeit, Amortisation und Nachweise waren bereits eingegrenzt. Der aktualisierte Einstieg bildet beim Waermeproblem ein Anfangsfeld auf ein spaeteres Temperaturfeld ab. Er erlaeutert die diskrete Darstellung und wie physikalische Residuen auch beim Training eines Neural Operators eingesetzt werden koennen.
- [x] I.2: Die Energiedifferenz von rund 4,25e-10 J mit Integrationsbudget und Referenz einordnen.
- [x] I.4: Den Indextest um t = 2 ergaenzen, die zwei Daempfungsdefinitionen vereinheitlichen, den bistabilen Duffing-Oszillator in I.4.2 benennen und in Teilbild A die zum Pfeilfeld gehoerende Daempfung ausweisen.
- [x] I.5 und I.6: Die Leitfrage zu Zwischensteigungen und die wiederholten Energieerklaerungen redigieren. In Loesung I.6.4 die strikte Schranke im Inneren und den Randwert 1 ausweisen.
- [x] I.8: Einheiten des Baumgarte-Residualvektors und des Projektionsfaktors auch in Loesung I.8.2 berichtigen. Bindungserfuellung, Phasenfehler und die auf Index 1 reduzierte unstabilisierte Formulierung jeweils benennen.
- [x] I.9 und I.10: Am streifenden Kontakt den gegen null gehenden Nenner praezisieren. Diffusive Spektralskala, Advektionsskala und explizite Schrittweitenrestriktion am Gitterbeispiel unterscheiden.

Die unabhaengige fachliche und didaktische Durchsicht der geaenderten Passagen und die Abnahme des Gesamtbandes bleiben offen.
