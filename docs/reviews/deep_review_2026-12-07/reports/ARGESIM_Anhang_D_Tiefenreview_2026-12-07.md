> ASCII-Lesefassung. Das unveraenderte UTF-8-Original liegt in `original_reviews_utf8.zip`. Die Lesefassung ersetzt keine Originalevidenz; Unicode-Zeichen sind ausgeschrieben.

# ARGESIM Tiefenreview Anhang D: Neural Operators, Kosten und Negativbefunde

**Reviewdatum:** 7. Dezember 2026. **Arbeitsart:** lesende fachliche Pruefung; keine Aenderung am Repository.

**main:** `8957cd9029ee66ba9d1eb9c313633b455290eff0` * **rev/v12-visual-didactics:** `626456e6f2127167b7db0e244ca22726bf40cd48`.

**Schweregrade:** P1 = vor einer fachlichen Freigabe vorrangig zu korrigierende falsche Funktions- oder Garantieaussage; P2 = relevanter sachlicher, mathematischer, implementierungsbezogener oder reproduktionsbezogener Fehler; P3 = begrenzte Praezisierung, Sprache oder Darstellung. Wiederholungsstellen sind keine zusaetzlichen unabhaengigen Fehler.

**Fixierte Primaerquelle:** [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appD_neural_operators_tabellen.tex) * [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appD_neural_operators_tabellen.tex). Sofern nicht gesondert bezeichnet, gelten die Befunde fuer beide untersuchten Staende.

## Ergebnis und Abgrenzung

Alle 253 Zeilen des kanonischen Anhangs wurden vollstaendig gelesen; die Datei ist auf beiden Heads bytegleich. Die fuenf numerischen Haupttabellen wurden in **251 einzelnen Vergleichen je Head** gegen die jeweiligen archivierten JSON-/CSV-Werte geprueft: **251/251 passend**, einschliesslich Rundung, Seed-Mittelwerten, Erfolgszahlen und ausdruecklich fehlenden Werten. Die Tabellenuebertragung ist damit wesentlich zuverlaessiger als mehrere ihrer verbalen Interpretationen.

Ein neuer wesentlicher Fehler betrifft die Begruendung der konformen Unterabdeckung: Der tatsaechliche zufaellige Split der implementierten IID-Datenpopulation ist nicht allein durch den Namen `ParameterHoldoutSplit` nicht austauschbar. Hinzu kommen drei praezisierende Verbesserungspunkte. Bereits im Band-III-Bericht nachgewiesene Probleme des Hybridversprechens, der Laufzeitbezeichnung und der Versuchszuordnung treten hier erneut auf und werden als Wiederholungsstellen gefuehrt.

Torch ist in der aktuellen Pruefumgebung nicht verfuegbar. Es wurden **keine Netze trainiert, keine Torch-Inferenz durchgefuehrt und keine CP2-CFD-Studien wiederholt**. Ausgefuehrt wurden nur der originale NumPy-Datengenerator samt Split und kleine analytische Kontrollrechnungen. Historische Trainings- und Laufzeitwerte wurden gegen gespeicherte Evidenz geprueft, nicht auf der aktuellen Maschine neu gemessen.

## D-01 * P2 * Die behauptete Nichtaustauschbarkeit des Splits ist im implementierten Versuch nicht begruendet

**Fundstellen auf main und v12:** [book/canonical/appendices/appD_neural_operators_tabellen.tex](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appD_neural_operators_tabellen.tex), Z. 197 und insbesondere 227; [argesim_benchmarks/experiments/sciml_operator_study.py](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/experiments/sciml_operator_study.py), Z. 101--123, 268--307, 325--336; [argesim_benchmarks/solvers/sciml/diagnostics.py](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/sciml/diagnostics.py), Z. 142--180.

Z. 227 fuehrt `16/23 = 69,57 %` simultane Feldabdeckung auf die endliche Kalibrierungsstichprobe **und den "nicht-austauschbaren ParameterHoldoutSplit"** zurueck. Diese zweite Ursache folgt nicht aus dem tatsaechlich eingesetzten Verfahren:

- Der Generator erzeugt 136 Felder mit unabhaengig gezogenen normalverteilten Koeffizienten aus derselben Verteilung. Die PDE-Koeffizienten sind fuer diesen ID-Datensatz gleich.
- Die Schluessel `seed*10000+i` sind eindeutige Zeilenkennungen. Es gibt hier keine mehrfach vorkommenden Parametergruppen, deren Auswahl die Verteilung der Kalibrierungs- gegenueber den Testfeldern verschieben koennte.
- Der aeussere Split permutiert die Schluessel zufaellig. Die zusaetzliche Teilung fuer Modellwahl und Konformkalibrierung ist ebenfalls eine zufaellige, disjunkte Aufteilung.
- Kalibrierungs- und Testfelder bleiben unter dem beabsichtigten IID-Ziehungsmodell austauschbar, bedingt auf das anhand der anderen Teilmengen gewaehlte Modell. Der Klassenname liefert kein Gegenargument.

Der kleine Lauf mit den **Originalfunktionen** bestaetigt auf beiden Heads die Form `(136,2,13,13)`, genau 136 eindeutige Schluessel und die vier Mengen der Groessen `75/19/19/23`. Die Indizes stehen vollstaendig in `claims_main.json` und `claims_v12.json`.

### Warum 16 von 23 Feldern keinen Widerspruch zur marginalen Garantie beweisen

Eine Garantie von 90 % fuer ein neues Feld garantiert nicht, dass jede einzelne endliche Testmenge mindestens 90 % Treffer hat. Auch die gemeinsam verwendete zufaellige Kalibrierungsschwelle muss in der Verteilung der beobachteten Testabdeckung beruecksichtigt werden.

Als unabhaengige analytische Kontrolle seien die Kalibrierungs- und Test-Scores IID und stetig. Fuer 19 Kalibrierungswerte verwendet die 90-%-Regel den 18. Ordnungswert. Seine tatsaechliche Populationsabdeckung `P` hat die Verteilung `Beta(18,2)`. Fuer 23 neue Felder gilt bedingt auf diese Schwelle `K | P ~ Binomial(23,P)`. Daher:

\[
\Pr(K=k)=\binom{23}{k}\frac{B(k+18,23-k+2)}{B(18,2)},
\qquad E[K/23]=18/20=0{,}9.
\]

Die exakte rationale Rechnung ergibt:

- `P(K <= 16) = 0,04361847776481923`;
- `P(K = 16) = 0,020892884307518452`.

Damit ist ein solches Ergebnis auch bei vollstaendig gueltiger Austauschbarkeit moeglich. Diese Rechnung rekonstruiert **nicht** die konkreten Torch-Vorhersagen und behauptet nicht, deren genaue Fehlerverteilung zu kennen. Sie widerlegt den Schluss von der einzelnen beobachteten Quote auf eine angebliche Verletzung der Splitvoraussetzung.

**Konkrete Korrektur:**

> Auf 23 zurueckgehaltenen ID-Feldern werden 16 Felder simultan abgedeckt. Diese empirische Quote einer kleinen Testmenge ist von der marginalen 90-%-Garantie zu unterscheiden. Im hier verwendeten Datengenerator und Zufallssplit stammen Kalibrierungs- und ID-Testfelder aus derselben Verteilung; eine Verletzung der Austauschbarkeit ist fuer diesen Split nicht nachgewiesen. Die Streuung ueber Kalibrierungs- und Testziehungen sollte zusaetzlich ausgewiesen werden. Fuer den ausdruecklich verschobenen OOD-Datensatz gilt die ID-Garantie nicht ohne weitere Annahmen.

Dies ist eine **neue Praezisierung zu III.9 und Anhang D**, kein nachtraeglicher Austausch eines nummerierten Band-III-Hauptbefunds. Eine echte Aufteilung in unterschiedliche Parameterpopulationen kann Austauschbarkeit verletzen; genau diese Situation ist hier fuer die ID-Aufteilung nicht implementiert.

## D-02 * P3 * Lokale Transformationsprototypen genauer von den publizierten Modellfamilien unterscheiden

**Fundstellen:** Anhang D, Z. 66--95, 160--189; [labs/cp2_operatoren/experiments/hybrid_operator.py](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/cp2_operatoren/experiments/hybrid_operator.py), Z. 23--112 und 240--305; `labor_common.py`, Z. 77--95; [labs/operator_vergleich/experiments/fenster.py](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/operator_vergleich/experiments/fenster.py), Z. 44--61 und 93--132. Gleiche Pruefgegenstaende auf beiden Heads.

Die Bezeichnung "Transformationskerne" in Z. 160/165 ist bereits eine hilfreiche Einschraenkung. Dennoch lesen sich die nackten Spaltennamen FNO/LNO/WNO/HNO/RNO/WLNO/FMNO zusammen mit den Literaturbezuegen leicht wie ein Vergleich vollstaendiger publizierter Architekturen. Die lokalen Implementierungen sind wesentlich konkreter und kleiner:

| Lokaler Bestandteil | Tatsaechlich im gelesenen Code |
|---|---|
| CP2-Fourier | Drei feste Frequenzbaender; trainierbare Mischung der resultierenden Feldmerkmale. |
| CP2-Laplace | Fest gewaehlte Pole, darunter `-2+/-5i`, mit numerischer Auswertung; kein Lernen eines vollstaendigen Pol-/Residuenmodells wie im publizierten LNO. |
| CP2-Wavelet | Feste Haar-/Pooling-Merkmale mit den vorhandenen Skalen. |
| CP2-Hankel | Feste Resolventen-/Green-Merkmale mit den dokumentierten Parametern. |
| CP2-WLNO | Kombination vorhandener Wavelet- und Laplace-Merkmale. |
| CP2-Fit | Ein aequilibriertes Ridge-/Linearproblem fuer den Kopf; keine allgemeine tiefe Architekturtrainingsschleife. |
| Fenstervergleich | Festes Transformationsmerkmalsangebot und gemeinsamer kleiner nichtlinearer Kopf mit L-BFGS-B; eigener Versuchsaufbau. |

Das macht diese Verfahren nicht wertlos und schliesst eine operatorartige Funktionalitaet nicht aus. Es begrenzt die Aussage der gemessenen Rangfolge. Ein Vollmodellvergleich aus der Literatur ist daraus nicht ableitbar.

**Korrektur:** Vor der Kostentabelle eine kurze Architekturlegende mit "feste Transformation", "gelernte Parameter", "physikalischer Grundloeser" und "Verhaeltnis zur zitierten Architektur" einfuegen. Die Spalten koennen etwa "Fourier-Prototyp (FNO-inspiriert)" heissen. Die vorhandene Bezeichnung "Transformationskerne" beibehalten und in der Interpretation konsequent fortfuehren. Dies ist ein Praezisierungsvorschlag, kein behaupteter Fehler in der bereits als Kernvergleich bezeichneten Zahlentabelle.

## D-03 * P3 * Im Pendelbeweis den zulaessigen Grenzfall gamma=0 ausfuehren

**Fundstelle auf beiden Heads:** Anhang D, Z. 143--156.

Der Text erlaubt `gamma=d/m>=0`, verwendet dann aber in Z. 149--150 Quotienten durch `gamma`. Bei `gamma=0` sind diese Zwischenausdruecke undefiniert. Die abschliessende Schranke ist dennoch richtig:

\[
|\omega(t)|\le |\omega(0)|+(g/L)t,
\qquad |\phi(h)-\phi(0)|\le h|\omega(0)|+gh^2/(2L).
\]

**Korrektur:** Den integrierenden-Faktor-Rechenweg mit "fuer `gamma>0`" beginnen und den Grenzwert `(1-e^{-gammat})/gamma->t` oder eine direkte Integration fuer `gamma=0` ergaenzen. Die kleine Kontrolle `g=9,81`, `L=1`, `h=0,1`, `omega_(0)=0` ergibt `0,04905` und ist in `check_claims.py` enthalten. Es besteht kein Gegenbeispiel gegen die Endschranke.

## D-04 * P3 * Ueberschrift verspricht sechs Herleitungen, ausgefuehrt werden drei

**Fundstelle auf beiden Heads:** Anhang D, Z. 137--158.

Unter "Herleitungen zu den sechs Transferstudien" stehen nur drei nummerierte Herleitungen, zu CP1/C, C05 und C07. Das kann zwar als Auswahl zusaetzlicher Beweise zu einem Sechserkatalog gemeint sein, wird aber nicht so erklaert. **Korrektur:** "Drei ergaenzende Herleitungen zu den Transferstudien" oder die drei anderen Herleitungen mit praezisen Verweisen benennen. Die drei vorhandenen Rechnungen sind inhaltlich richtig, mit der Grenzfallergaenzung D-03.

## Wiederholungsstellen bereits bestaetigter Band-III-Befunde

Diese Eintraege werden nicht als neue unabhaengige Fehler gezaehlt:

| Anhang-D-Stelle | Bereits dokumentierter Befund | Konsequenz fuer D |
|---|---|---|
| Z. 227: "fehlergesicherte HybridCorrectedSolver" | B3A-01: tatsaechliche Implementierung mischt heuristisch, ohne die behauptete Projektion/duale Zertifizierung | "heuristisch gewichteter Hybrid" schreiben, bis der weitergehende Fehlervertrag implementiert und nachgewiesen ist. |
| Z. 197, 210, 227 | B3A-10: Punktwolkenmodelle laufen auf einem anderen Problem; die Strang-Basis ist spektral/DST und nicht die mit dem Namen suggerierte FD-Variante | Zwei Studien klar auseinanderhalten, klassischen Modellnamen berichtigen. |
| Z. 207--221 und 247: "Abfr."/Break-Even | B3A-08: gemessene Zeit pro Feld wird aus einer Batchmessung gewonnen; beide Vergleichsseiten verwenden diese Normierung | Batchdurchsatz pro Feld benennen. Keine asymmetrische Division behaupten; keine Einzelabfragelatenz daraus ableiten. |
| Z. 227: HF-Fehler, alpha-Werte, Fallbackzahlen und "23 Testfelder" | B3A-11: Roh-HF-Fehler und zusaetzliche Fallbackprobe verwenden unterschiedliche Eingaben; OOD-Population enthaelt 24 Felder | Die jeweiligen Eingaben/Anzahlen neben jeden Kennwert schreiben; keine vermeintlich gemeinsame Probe konstruieren. |
| Z. 44: "Belic u. a." und Schluessel `belic2002c18` | BIB-09 dieses Anschlussreviews | Originaldefinition von Ales Belic, 2005, richtig attribuieren. Die offene Rohdatenprovenienz selbst ist transparent bezeichnet. |

## Positive Kontrollen, Zahlen und Sprache

Die Tabellenpruefung `check_tables_d.py` liest die Originalquellen mit `git show`, sodass sparse Checkouts keine falschen Fehlstellen erzeugen. Ihre 251 Pruefungen bestehen aus 16 C19R-, 18 C18-, 63 CP2-Kosten-, 77 Kernmatrix- und 77 M4-Zellvergleichen. Zusammengefasste Erfolgs-/Gesamtzahlen gelten dabei als ein Vergleich. Alle Zahlen entsprechen ihrer jeweils richtigen Quelle; insbesondere unterscheiden sich die sechs alten C18-Methoden berechtigt vom spaeteren M4-Versuch mit 5-Hz-Subsampling.

Die strikte Amortisationsformel in Z. 70 ist korrekt: Bei `t_O<t_S` ist die kleinste ganze Zahl mit `T_A+N t_O<N t_S` gleich `floor(T_A/(t_S-t_O))+1`. Der Stern bei RNO trennt die arithmetische Schwelle von der nicht erfuellten Genauigkeitsannahme. Die CP2-Zeitmessroutine verwendet Warmup und einen Median wiederholter Einzelaufrufe; die RSS-Spalte bezeichnet Prozessspeicher, nicht ausschliesslich Modellparameter. Kalibrierungs-/Validierungsbedingungen werden in der CP2-Quelle getrennt gefuehrt. Das sind sinnvolle, nachlesbare Einschraenkungen.

Die C19R-Linearitaetsdarstellung in Z. 21 erklaert richtig, warum acht vorberechnete Basisfelder das auf acht Quellintervalle beschraenkte Problem vollstaendig repraesentieren koennen. Das sehr kleine Feldabweichungsresultat der vollen spektralen Variante ist in diesem endlichen linearen Versuchsraum plausibel; es waere kein Beweis allgemeiner NO-Ueberlegenheit. Der Text sollte diesen konkreten Geltungsbereich in einer kurzen Ergebniszeile wiederholen.

Die Modalantwort in Z. 141 erfuellt die ODE und beide Nullanfangsbedingungen. Fuer die verwendeten komplexen `lambda=-0,2+iomega` und positiven Saitenfrequenzen tritt die hier ausgeschlossene Resonanzdivision nicht auf. Auch die C05-Partikularloesung in Z. 142 stimmt nach Differenzieren; der Faktor `b/(a-b)` ist als konkrete langsame Antwort und nicht als beliebige Gesamttrajektorie verwendet.

Z. 227 ist sprachlich stark ueberladen: Punktwolkenproblem, Konformkalibrierung, ID-Abdeckung, HF-Shift, Fallback und Parameter-Shift sollten sechs kurze Absaetze oder eine Tabelle mit der jeweiligen Population bilden. Das wuerde zugleich die inhaltlichen Verwechslungen verhindern. "Versagen" in Z. 248 sollte ausdruecklich auf die genannten Budgets, Trainingsregime und Verschiebungen bezogen bleiben; der unmittelbar davor stehende Ausdruck "evaluiert" setzt diese Begrenzung bereits sinnvoll.

## Tatsaechliche Coverage

Vollstaendig gelesen: Anhang D; die fuer die Archivprototypen relevanten Dateien `hybrid_operator.py`, `labor_common.py`, `cp2_lbm_cavity_surrogate.py`, `operator_vergleich/experiments/fenster.py` sowie die CP2-README. `sciml_operator_study.py` und `diagnostics.py` waren bereits fuer Band III vollstaendig gelesen und wurden hier an Generator, Split, Kalibrierung und Auswertung gezielt erneut geprueft. Die fuenf Haupttabellen wurden vollstaendig gegen Rohdaten abgeglichen. Der 28er-Katalog, die Negativtabelle und die drei Herleitungen wurden gelesen und fachlich eingeordnet; kein neuer 352-Szenarien-Lauf wurde ausgefuehrt.

Maschinelle Nachweise: `claims_main.json`, `claims_v12.json`, `tables_d_main.json`, `tables_d_v12.json`, portable Skripte und Quellmanifest. Die probabilistische Gegenprobe verwendet exakte rationale Arithmetik; der Datensatz-/Splitlauf verwendet nur NumPy. Historische Trainings-, Inferenz- und CFD-Ergebnisse bleiben Archivbefunde.
