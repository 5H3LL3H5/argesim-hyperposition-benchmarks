> ASCII-Lesefassung. Das unveraenderte UTF-8-Original liegt in `original_reviews_utf8.zip`. Die Lesefassung ersetzt keine Originalevidenz; Unicode-Zeichen sind ausgeschrieben.

# ARGESIM Band III -- Tiefenreview von Mathematik, Implementierungen, Beispielen, Aufgaben und Text

**Datum:** 7. Dezember 2026. **Umfang:** alle zwoelf kanonischen Kapitel III.1--III.12, Einleitungen, alle 54 Aufgaben mit Musterloesungen, saemtliche abgedruckten Python-Bloecke und die nachfolgend konkret ausgewiesenen Kernimplementierungen. Die Pruefung umfasst die beiden festgeschriebenen Quellstaende; sie veraendert das Repository nicht.

## Gesamturteil

Band III verbindet eine grosse Zahl nachvollziehbarer Rechnungen mit reichhaltigen historischen Messdaten. Zahlreiche kleine Programme und Handbeispiele funktionieren. Eine unveraenderte fachliche Freigabe ist dennoch nicht begruendet: Der Text schreibt dem Hybrid-Solver nicht implementierte Zertifikate zu, mehrere tatsaechliche MPC-Fehlerpfade verletzen den beschriebenen Vertrag, und einige Ergebnisinterpretationen sind nachweislich falsch. Eine sprachliche Ueberarbeitung muss daher mit fachlichen und punktuellen programmatischen Korrekturen verbunden werden.

Der Bericht enthaelt **48 nummerierte Befundgruppen**: B3R-01--26 fuer III.1--6 und B3A-01--22 fuer III.7--12. Diese Zahl ist keine Zahl unabhaengig betroffener Programme: Manche Gruppen betreffen Text und Musterloesung gemeinsam; einige bestaetigen fruehere Befunde. P1 bezeichnet hier eine zentrale unzutreffende Garantie, P2 notwendige fachliche bzw. funktionale Korrekturen und P3 nachgeordnete Praezisierungen. Es wird kein Einsatz an einer realen Anlage unterstellt.

### Zuerst zu bearbeitende Befunde

| Bereich | Konkreter Befund | Konsequenz |
|---|---|---|
| Hybrid / Neural Operators | Projektion und duales Zertifikat fehlen in der benannten Klasse; nicht-finite Mischgewichte koennen den Rueckfall umgehen | Funktionsumfang wahrheitsgetreu beschreiben, Guard und Zertifikatsschnittstelle konkretisieren |
| MPC | Ein gueltiges konvexes QP endet nach einem winzigen Schritt weit vom Optimum; der Projektor lockert unloesbare harte Ratenbedingungen still | KKT-/Feasibilitaetspruefung und aussagekraeftigen Ergebnisstatus ergaenzen |
| Stationaerer Zielwert / C13 | Nachtraegliches Eingangsclipping zerstoert das Gleichgewicht; NaN-Rollouts loesen im C13-Wrapper keinen Rueckfall aus | Beschraenktes Target-Problem loesen und nicht-finite Vorhersagen ausdruecklich abfangen |
| FNO / Modaloperator | Interner Diskretisierungsfehler fehlt in der Darstellung; Spiegelung allein garantiert keine Dirichlet-Raender; kleine zugelassene DST-Gitter aliasieren die Basis | Mathematische Voraussetzungen und Implementierungsgrenzen ergaenzen |
| C19R | Die Zahl -1190,48 ist eine Differenz zweier Sensorwerte, keine negative Konzentration; Quellverbreiterung vergroessert den Fehler zur benutzten Referenz | Ergebnistext und zugehoerige Schlussfolgerung korrigieren |
| Ereignisse / Lehrlisting | C12-Pseudocode laesst relative Zeiten veralten; Gleichzeitigkeit widerspricht zwischen Loesung und Listing; TVD-Listing verletzt bei kleinen Skalen das Maximumprinzip | Ereignisvertrag festlegen, Zeiten korrekt aktualisieren, skalenfesten Limiter verwenden |
| Versuchsaussagen | Batchdurchsatz, verschiedene OOD-Proben, Gitter-/Stichprobenwechsel und historische Datenstaende werden teilweise vermischt | Messgroesse, Datenmenge und Aussagebereich an jeder Tabelle nennen |

### Fester Quellenstand

| Snapshot | Commit |
|---|---|
| `main` | `8957cd9029ee66ba9d1eb9c313633b455290eff0` |
| `rev/v12-visual-didactics` | `626456e6f2127167b7db0e244ca22726bf40cd48` |

Alle Fundstellen beziehen sich auf diese Staende. v12 ergaenzt die kurzen Einstiege, erweitert den Operatoratlas und ersetzt drei Python-Bloecke durch Pseudocode. Die hier untersuchten Kernimplementierungen sind zwischen den beiden Staenden unveraendert. Die zwei Detailteile benennen Quellzeilen und Hash-Manifeste; Quellenlinks sind an die Commits gebunden.

### Abdeckung und tatsaechliche Ausfuehrung

| Pruefobjekt | Ergebnis und Grenze |
|---|---|
| Haupttext und Uebungen | 12 Kapitel, alle Einleitungen, 54 Aufgaben und 54 Loesungen vollstaendig gelesen; numerische Aufgaben unabhaengig nachgerechnet, konzeptionelle Loesungen analytisch geprueft |
| Python-Bloecke main | 13 Bloecke: 10 erfolgreich gestartete Codebloecke, darunter zwei zusammengehoerende LBM-Teile; 2 Importabbrueche wegen fehlendem optionalem Torch; 1 reiner Kommentarblock |
| Python-Bloecke v12 | 10 Bloecke: 7 erfolgreich gestartete/importierte Codebloecke, 2 wegen fehlendem Torch blockiert, 1 Kommentarblock; ersetzter Pseudocode gesondert gelesen |
| Bestehende Tests | 66 relevante Tests des Referenzkerns und der Evidenzobjekte bestehen auf main; identische betroffene Kernquellen im zweiten Snapshot |
| Kleine Labore | ME13 sowie ME15--18 bestehen; ME13 mit 6 internen Kontrollen auf main, ME15--18 mit insgesamt 22 Kontrollen je Snapshot |
| Gezielte Gegenproben | III.1--6: 18 Gruppen auf main und 15 auf v12; III.7--12: 19 Gruppen je Snapshot. PASS bedeutet teils die erfolgreiche Reproduktion eines Fehlers, keine pauschale Produktfreigabe |
| Historische Daten | Passende vier Statusregister mit insgesamt 1.513 Zeilen nachgezaehlt; keine neue grosse Trainings-, CFD- oder Hardware-Skalierungskampagne |
| Torch-Grenze | Keine Torch-Ausfuehrung. Fehlende Funktionen direkt im Code geprueft; Fourier-/Alias-/Guard-Gegenbeispiele ausdruecklich als unabhaengige NumPy-/Algebra-Nachweise bezeichnet |
| Abbildungen und sonstige Anhaenge | Inhaltliche Kapitelbezuege mitgeprueft; vollstaendige Einzelpruefung aller Abbildungen, Bildunterschriften, Anhaenge und Bibliografien erfolgt in eigenen Berichten. Die 54 Band-III-Loesungen sind hier bereits vollstaendig erfasst |

**Ein erfolgreicher Modulstart fuehrt nicht automatisch alle darin definierten Funktionen aus.** Die nachfolgenden Detailabschnitte unterscheiden Start, konkrete Funktionsprobe, bestehende Tests, algebraische Gegenprobe und historische Evidenz. Es fand kein vollstaendiger PDF-Neubau statt.

## Teil A -- Kapitel III.1--III.6

## Kapitel III.1--III.6: Pruefumfang und Urteil

Die sechs Kapitel, ihre sechs Einleitungen, saemtliche mathematischen Herleitungen, alle 18 Beispielboxen, alle 30 Aufgaben und die vollstaendigen 437 Zeilen ihrer Musterloesungen wurden gelesen. Die beiden Git-Staende wurden verglichen; v12 ergaenzt ueberall kurze Einfuehrungen und ersetzt den Kalender in III.3 sowie beide zusammengehoerenden LBM-Listingteile in III.5 durch Pseudocode. Diese Ersetzungen wurden gesondert inhaltlich geprueft.

Das Material enthaelt viele tragfaehige Rechnungen und ungewoehnlich reichhaltige Messarchive. Es ist aber noch nicht fachlich konsistent genug fuer eine unveraenderte Lehrfreigabe. Die wichtigsten Probleme sind widerspruechliche Ereignisvertraege, ein tatsaechlich nicht TVD-konformes Lehrlisting und mehrfach zu starke Schlussfolgerungen aus Vergleichszahlen. Besonders deutlich ist die falsche Interpretation der C19R-Quellverbreiterung: Das Archiv belegt das Gegenteil des behaupteten Genauigkeits-/Positivitaetsgewinns. Der Kerncode ist haeufig sorgfaeltiger als die vereinfachten Buchfassungen.

### Tatsaechlich ausgefuehrte Pruefungen

| Pruefobjekt | Ergebnis und Grenze |
|---|---|
| Original-Python III.1--6, main | 7 Listingbloecke als 6 Module ausgefuehrt; die beiden III.5-Teile korrekt zusammengefuegt; alle Modulstarts bestehen |
| Originalfunktionen main / v12 | 18 / 15 gezielte Pruefgruppen: sowohl positive Kontrollen als auch erwartete Gegenbeispiele; keine pauschale Erfolgsquote aus diesen Gruppen |
| Referenzkern und Evidenzobjekte | 66 vorhandene Tests: C01 (5), C03 (9), C05 (11), C07 (7), C12 (7), C19 (19), Evidence (8); alle bestehen |
| D2Q9-Minilabor ME13 | Originalprogramm besteht alle 6 eigenen Pruefungen: Masse, Profil, Symmetrie, Mach, Free-Slip-Kontrast, Zou/He-Momente |
| Aufgaben III.1--6 | 30/30 gelesen; Arithmetik unabhaengig nachgerechnet, diskrete Messaufteilung vollstaendig enumeriert; Ergebnisse unten einzeln |
| Historische Kampagnen | Alle 1.513 Statuszeilen der passenden vier Register gezaehlt; Pruefsummen und konkrete Quellen gesichert |
| Vollgitter-CFD / Hardware-Skalierung | Historische Quellen und Formeln geprueft; keine neue 350.000-Tick-Studie, keine neue Performance-Reproduktion |

Python 3.12.16, NumPy 2.3.5 und SciPy waren verfuegbar. Fuer die Funktionsproben wurden Original-Listings ausserhalb des Repositories extrahiert und unveraendert importiert. Isolierte Gegenmodelle sind im Pruefskript gekennzeichnet. Die Checkout-Dateien wurden nicht korrigiert.

Die Kernmodelle C01, C03, C05, C07, C12 und C19 sowie die zugehoerigen Tests und ME13 wurden vollstaendig gelesen. Bei C09 wurde der Pflanzenterm Z.261--284, bei C11 Traegheit, Motorbegrenzung und RHS Z.123--234, bei C15 Parameter/RHS Z.34--102 und bei C17 Parameter/ODE Z.32--99 gezielt gegen die Kapitelgleichungen geprueft. Fuer diese vier umfangreicheren Module wird keine vollstaendige Programmpruefung behauptet. Bereits im Band-II-Bericht untersuchte gemeinsame Laufzeit-, QSS-, PDES- und C++-Kerne sind dort dokumentiert.

### Befundmassstab

P2 bezeichnet eine fachlich oder funktional notwendige Korrektur; P3 eine nachgeordnete Praezisierung. Ein Bestehen vorhandener Tests ist kein Gegenbeweis gegen einen dokumentierten Buchfehler: Buchlisting, Referenzkern, Modellannahme und empirische Behauptung werden jeweils separat bewertet. Die Quellenlinks sind auf die beiden geprueften Commits festgeschrieben. Ein v12-Link zu einer unveraenderten Passage hat entsprechend versetzte Zeilennummern.


### B3R-01 * P2 * Dolan--More-Handbeispiel zaehlt die Robustheit von C falsch

**Fundstelle:** [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 263--283](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L263-L283) * [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 265--285](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L265-L285)

C loest P1 und P3. Beim unveraenderten Nenner von vier Problemen gilt daher $\rho_C(\infty)=2/4=0{,}5$, nicht $0{,}25$. Das unveraenderte Python-Listing ergibt fuer C bei $\tau=(1,2,4)$ die Werte $(0{,}25,0{,}25,0{,}5)$; der Fehler liegt im erlaeuternden Text. In Aufgabe III.1.2 hat L3 ausserdem allein die hoechste Siegesquote $0{,}4$; das Wort "geteilt" ist falsch. Die zugehoerige Musterloesung rechnet korrekt. **Korrektur:** beide Textstellen an die tatsaechlichen Quotienten anpassen; keinesfalls den festen Problemnenner aendern.


### B3R-02 * P2 * Das Profil-Listing normalisiert gegen nicht ausgewaehlte Loeser

**Fundstelle:** [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 359--385](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L359-L385) * [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 361--387](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L361-L387)

`dolan_more_profile(records, problems, solvers, taus)` bestimmt `best_t` aus saemtlichen erfolgreichen Records. Ein Record eines nicht in `solvers` enthaltenen Loesers beeinflusst dadurch die Profile. Gegenprobe: P/A benoetigt 2 s, ein ausgeschlossener Loeser 1 s; mit `solvers=['A']` liefert das Listing $\rho_A(1)=0$, obwohl A im deklarierten Vergleichsraum allein antritt und $\rho_A(1)=1$ gelten muss. Die mathematische Definition beschraenkt das Minimum ausdruecklich auf $\mathcal S$. **Korrektur:** Records auf P*S filtern oder fremde Konfigurationen als Vertragsfehler zurueckweisen. Doppelte Records werden laut Docstring absichtlich minimiert; fuer rohe Timing-Replikationen muss zuvor der im Kapitel verlangte Median gebildet werden.


### B3R-03 * P2 * Historische Tabellen sind nachrechenbar, aber ihre konkreten Datenstaende bleiben unklar

**Fundstelle:** [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 143--156](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L143-L156) * [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 145--158](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L145-L158); [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 403--422](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L403-L422) * [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 405--424](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L405-L424)

Die Summe 1.513 mit 784 pass, 489 accuracy_miss, 163 timeout, 13 event_mismatch und 64 solver_error stimmt. Sie entsteht aus `kontakt_v919/{baseline,selection,rk23}.csv` plus `labs/core_bachelor/results/qss-extension.csv`. Gleichnamige aeltere/neue Register liefern andere Zaehler: etwa die archivierte `experiments/quellen/docs/evidence/qss-baseline.csv` 151 statt 167 pass, die allgemeine `results/messung/selection.csv` 250 statt 285. Das ist **kein Beleg falscher Summen**, sondern verlangt genaue Pfade, Datenstand und Pruefsummen neben der Tabelle. Der Pruefdatensatz `historical_campaigns.json` dokumentiert diese Zuordnung vollstaendig.

Die Aussage III.2, in der 138er-Studie haetten "ausschliesslich implizite Verfahren" bestanden, muss auf den Teilfall C05 beschraenkt werden: In der ganzen Studie bestehen auch rk23, rk45 und qss2. Selbst auf C05 bestehen nicht alle impliziten Konfigurationen: BDF Level0 und esdirk32 Level0 sind accuracy_miss. "100 % durch implizite ..." ist ohne Auswahl der Toleranzstufen irrefuehrend. **Korrektur:** tabellierte Erfolgsmenge und Konfiguration nennen, nicht aus Methodenfamilien pauschale Erfolgsversprechen ableiten.


### B3R-04 * P2 * C01 wird weiterhin physikalisch als Lithiumatom-Cluster fehlgedeutet

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 22--31](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L22-L31) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 24--33](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L24-L33); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 177--197](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L177-L197) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 177--197](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L177-L197)

Die offizielle ARGESIM-Beschreibung betrifft Defektaggregate in Alkalihalogenidkristallen unter Elektronenbeschuss; die F/M/R-Zentren sind keine freien Lithium-Monomere, -Dimere und -Trimere. Der Befund aus Band I bleibt in III.2 und der Loesung zu III.2.5 bestehen. Das Reaktionssystem selbst besteht die gewichtete Bilanzprobe: $\dot M=P-L_f f$ und $M(0)=268{,}293$. Nur fuer verschwindenden Nettozufluss/-verlust ist $M$ konstant. **Korrektur:** physikalische Groessen neu benennen und Bilanzgesetz von Erhaltungsinvariante unterscheiden. Asynchrones QSS allein beweist keine Verletzung jeder linearen stoechiometrischen Invariante; massgeblich sind gemeinsame Auswertungszustaende und das konkrete Updateverfahren. Primaerquelle: [ARGESIM C01](https://www.argesim.org/benchmarks/c01).


### B3R-05 * P2 * Die C05-Loesung erklaert eine berechnete Schranke zur Messung

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 59--65](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L59-L65) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 61--67](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L61-L67); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 95--109](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L95-L109) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 95--109](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L95-L109)

Euler: $h\le 2/(2{,}7\cdot10^6)$, mindestens 4.725.000 Schritte. DOP54: $h\le3{,}306568/(2{,}7\cdot10^6)$, mindestens 2.857.949 Schritte fuer die angesetzte konstante Stabilitaetsschranke. Beide Rechnungen stimmen. Der Haupttext kennzeichnet die Zahl ausdruecklich als rechnerisch; die Loesung behauptet dagegen eine nahezu identische real gemessene Schrittzahl. Dafuer fehlt dort der konkrete abgeschlossene Lauf. Die vorliegende historische C05-rk45-Reihe enthaelt Timeouts. **Korrektur:** "rechnerische Mindestschrittzahl unter dieser Stabilitaetsannahme"; ein realer Zaehler braucht Trace, Methode, Toleranzen und Horizont.


### B3R-06 * P2 * Der lokale C12-Pseudocode laesst relative Kollisionszeiten veralten

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 152--160](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L152-L160) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 154--162](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L154-L162)

Schritt2 berechnet relative Restzeiten $\Delta t_i$; nach der Drift aktualisiert Schritt5 nur die unmittelbar betroffenen Nachbarpaare. Fuer unberuehrte Paare ist dann noch die alte Restzeit gespeichert. Gegenbeispiel: $x=(0,2,10,13)$, $v=(1,0,1,0)$, $r=0{,}5$, elastische Stoesse. Nach Stoss1 bei t=1 muss der unabhaengige Stoss3--4 bei t=2 stattfinden. Der woertlich ausgefuehrte Pseudocode addiert dessen alte Restzeit2 zum neuen t=1 und plant t=3. **Korrektur:** absolute Ereigniszeiten $t_i=t+\Delta t_i$ speichern, mit Generationen/Invalidierung nur betroffene Eintraege erneuern, oder alle Restzeiten nach jeder Drift vermindern. Das Original-Python-Listing berechnet alle Kandidaten neu und besteht diesen Test; der Befund betrifft ausdruecklich den Pseudocode.


### B3R-07 * P2 * Aufgabe III.2.3 und C12-Listing haben unterschiedliche Gleichzeitigkeit

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 264--277](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L264-L277) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 266--279](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L266-L279); [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 383--388](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L383-L388) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 385--390](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L385-L390); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 134--148](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L134-L148) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 134--148](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L134-L148)

Die Aufgabe setzt anliegende Kugeln voraus. Nach den ersten beiden Stoessen ist $v=(0{,}25,0{,}1875,0{,}5625,0)$. Damit naehern sich sowohl Paar1--2 als auch Paar3--4 bei Nullspalt an. Das Listing waehlt wegen seines ersten Minimums Paar1--2; nach genau drei Ereignissen erhaelt es $(0{,}203125,0{,}234375,0{,}5625,0)$. Die Musterloesung waehlt Paar3--4 und erhaelt $(0{,}25,0{,}1875,0{,}140625,0{,}421875)$. Beide Zahlenfolgen sind Ergebnisse verschiedener sequenzieller Kontaktregeln; das Stossgesetz allein legt bei Mehrfachkontakt keine eindeutige Reihenfolge fest. **Korrektur:** Anfangsspalte oder Kontaktaufloesungsregel vorgeben und Aufgabe, Listing und Loesung daran ausrichten. Der offizielle Referenzkern mit positiven Anfangsspalten besteht separat Impuls-, Nichtueberlappungs- und Endgeschwindigkeitspruefungen.


### B3R-08 * P2 * Eine feste Geschwindigkeitsgrenze unterschlaegt langsame C12-Stoesse

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 264--269](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L264-L269) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 266--271](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L266-L271)

Das Listing ignoriert `rel_v <= 1e-12` ohne Bezug zum verbleibenden Horizont. Mit $x=(0,2)$, $v=(10^{-12},0)$, $r=0{,}5$, $e=1$, $T=2\cdot10^{12}$ meldet es null Kollisionen und endet mit beiden Zentren bei x=2. Tatsaechlich kollidieren die Kugeln bei $10^{12}$ und enden bei x=(1,3). Das ist ein Gegenbeispiel zum unbeschraenkten Eingabevertrag, keine Aussage ueber den normalen Lehrmassstab. **Korrektur:** positive Relativgeschwindigkeit mathematisch behandeln oder eine toleranzabhaengige Nichtueberlappungs-/Horizontgarantie explizit festlegen. Der Referenzkern besitzt eigene deklarierte Terminierungstoleranzen; dieser Befund wird nicht pauschal auf ihn uebertragen.


### B3R-09 * P2 * Der zweite Huepfball-Aufprall ist weder doppelte Nullstelle noch Zeno-Naehe

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 138--149](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L138-L149) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 140--151](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L140-L151); [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 330--335](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L330-L335) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 332--337](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L332-L337)

Fuer die dort genannten Daten liegt der zweite Aufprall bei 3,997961 s, der Zeno-Grenzpunkt bei 27,129019 s. Direkt vor dem zweiten Aufprall ist $\dot y=-e\sqrt{2gy_0}\approx-12{,}6064$ m/s, also ungleich null: die Flugparabel schneidet den Boden transversal. Der behauptete Verlust einer doppelten Nullstelle nahe der Haeufung erklaert diesen fruehen Fehler nicht. Zudem kann blosses Vorzeichen-Bracketing eine tangentiale doppelte Nullstelle gerade nicht zuverlaessig erkennen. **Korrektur:** fruehen Crossing-Fehler, tangentiale Beruehrung und spaete Zeno-Akkumulation getrennt erklaeren; den historischen Rooterfehler nur mit seinem tatsaechlichen Trace begruenden.


### B3R-10 * P2 * Superdense-Zeit ordnet Ereignisse; sie beweist keine Deadlockfreiheit

**Fundstelle:** [book/canonical/band3/ch25_argesim_hybride_des_systeme.tex, Z. 22--28](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch25_argesim_hybride_des_systeme.tex#L22-L28) * [book/canonical/band3/ch25_argesim_hybride_des_systeme.tex, Z. 24--30](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch25_argesim_hybride_des_systeme.tex#L24-L30); [book/canonical/band3/ch25_argesim_hybride_des_systeme.tex, Z. 134](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch25_argesim_hybride_des_systeme.tex#L134) * [book/canonical/band3/ch25_argesim_hybride_des_systeme.tex, Z. 136](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch25_argesim_hybride_des_systeme.tex#L136); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 254--259](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L254-L259) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 254--259](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L254-L259)

Ein Mikroindex m beschreibt kausale Stufen. Zwei Ereignisse mit identischem (t,m) benoetigen weiterhin Konfliktregel, Prioritaet oder Batch-Semantik. Umgekehrt kann eine totale Ordnung (t,Prioritaet,Sequenz) ohne separat benannten Mikroindex deterministisch sein. Vor allem verhindert "Freigaben vor Anforderungen" keinen globalen Wartezyklus: Greifen fuenf Philosophen zunaechst je ihre linke Ressource, warten sie danach zyklisch auf die rechte, obwohl alle Ereignisse streng geordnet waren. Bei der C02-Aufgabe entscheidet zusaetzlich, ob eine zunaechst blockierte Anforderung nach der Freigabe erneut aktiviert wird. **Korrektur:** Determinismus, Kausalordnung, Deadlockfreiheit und Verhungerungsfreiheit getrennt formulieren; fuer die letzten beiden ein Ressourcenprotokoll und dessen Voraussetzungen nachweisen. v12 ergaenzt beim Kalender wichtige Konflikt-/Tie-Hinweise, laesst den falschen globalen Schluss im Haupttext und in der Loesung aber stehen.


### B3R-11 * P2 * main-Scheduler akzeptiert NaN-Zeit und negative Mikrostufen

**Fundstelle:** [book/canonical/band3/ch25_argesim_hybride_des_systeme.tex, Z. 219--236](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch25_argesim_hybride_des_systeme.tex#L219-L236) * v12: Passage ersetzt; siehe Versionsbewertung.

`schedule(float('nan'),0,...)` passiert den Vergleich mit der Vergangenheit, wird ausgefuehrt und setzt die Uhr auf NaN. Ein zukuenftiges Ereignis (1,-1) wird ebenfalls akzeptiert, obwohl $m\in\mathbb N_0$ definiert ist. **Korrektur fuer ausfuehrbaren Code:** endliche physikalische Zeit, nichtnegative ganzzahlige Mikrostufe und gueltigen Endhorizont pruefen; zeitliche/kausale Monotonie als Vertrag testen. v12 ersetzt dieses Python-Listing durch Pseudocode und ergaenzt Hinweise zu exakter Zeitrepraesentation, Zeno-Schutz und dynamischer Prioritaet. Deshalb ist dies ein reproduzierbarer main-Listingfehler, kein weiterhin vorhandener v12-Pythonfehler. Der mathematische Pseudocode setzt den gueltigen Wertebereich voraus.


### B3R-12 * P2 * Das feste epsilon verletzt die TVD-Eigenschaft des Minmod-Listings

**Fundstelle:** [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 230--246](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L230-L246) * [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 232--248](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L232-L248); [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 119--122](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L119-L122) * [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 121--124](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L121-L124)

Das Listing veraendert das Steigungsverhaeltnis mit `slope_l + 1e-15`. Bei negativer Steigung kann der Nenner dadurch sehr klein werden; die resultierende Rekonstruktion ist nicht mehr die behauptete Zweisteigungs-Minmod-Funktion. Reproduzierbar mit $c=10^{-15}(1{,}11,1{,}11,1{,}10,0,0)$, v=1, Deltax=1, D=0 und Euler-h=0,5: Das neue Maximum ist $1{,}1325\cdot10^{-15}$ statt $1{,}11\cdot10^{-15}$. Die totale Variation einschliesslich Nullrand waechst von $2{,}22$ auf $2{,}265$ in Einheiten $10^{-15}$, obwohl die im Text genannte CFL-Grenze erfuellt ist. Derselbe physikalische Zustand mit anderer Konzentrationseinheit erhaelt eine andere begrenzte Steigung. **Korrektur:** direkt `minmod(a,b)` mit Vorzeichenpruefung und `min(abs(a),abs(b))` verwenden; keine dimensionsfremde additive Konstante. Der eigentliche C19-Kern verwendet einen anderen, vorzeichengeprueften Limiter; sein Massenbilanztest besteht.


### B3R-13 * P2 * Die Green-Quadratur besitzt keinen allgemeinen Hochgenauigkeitsvertrag

**Fundstelle:** [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 184--223](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L184-L223) * [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 186--225](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L186-L225)

Am Standardpunkt (5,0), t=10 d liefert die feste 400-Punkt-Quadratur 45.021,624911 gegenueber unabhaengig adaptiv integrierten 45.021,623099; fuer diesen Fall ist sie gut. In Quellnaehe gilt das nicht: mit v=0, D=eta=b=m_dot=t=1 und x=10^(-8) ist der analytische Wert $E_1(x^2/4)/(4\pi)=2{,}9961268324$, das Listing liefert 1,2660735669, also 57,74 % relativen Fehler. Selbst n=4000 liefert nur1,63254. **Korrektur:** Genauigkeits-/Abstandsbereich nennen und Konvergenzkontrolle, adaptive Quadratur oder logarithmische Variable einsetzen. Die Formulierung "exakte Green-Quadratur" verwechselt exakten Integralkern und numerische Auswertung. Der ausfuehrliche Referenzkern verwendet eine andere Quadratur; dieser Befund richtet sich gegen das Lehrlisting und sein Versprechen.


### B3R-14 * P2 * Peaceman-Rechenbeispiel und Zellflaechenaenderung sind falsch

**Fundstelle:** [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 174--179](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L174-L179) * [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 176--181](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L176-L181); [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 130](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L130) * [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 132](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L132)

Wird $r_e/r_w$ von8 auf4 halbiert, gilt $\ln4/\ln8=2/3$, nicht1/2. Der Druckunterschied bei gleichem Fluss sinkt auf zwei Drittel; die Injektivitaet bei gleichem Druckunterschied steigt um Faktor1,5, nicht2. Dieser Befund war bereits im Ueberblick F08 enthalten und bleibt in beiden Staenden bestehen. Beim Halbieren von Deltax und Deltay sinkt die Zellflaeche auf ein Viertel; der Text sagt "vervierfacht". Die lokale Quellrate vervierfacht sich, nicht die Flaeche. **Korrektur:** Quotienten und Bezugsgroesse explizit hinschreiben. Der Aufgabenwert +0,931 % wird korrekt berechnet; 45.085,52 gegenueber45.021,6231 bedeutet dagegen rund0,142 %, nicht0,16 %.


### B3R-15 * P2 * Der Peaceman-Druckradius ist kein universeller Punktkorrektor fuer C19R

**Fundstelle:** [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 105--111](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L105-L111) * [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 107--113](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L107-L113); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 300--311](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L300-L311) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 300--311](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L300-L311)

Die logarithmische radiale Brunnenrelation setzt eine entsprechende lokale stationaere, radialsymmetrische Gleichung voraus. Der stromabwaerts gelegene Sensor (5,0) einer transienten advektiv-dispersiven Fahne erfuellt diese Voraussetzungen im Allgemeinen nicht. Dort ist die Green-Loesung glatt; die Singularitaet liegt an der idealisierten Quelle, nicht an jedem Sensor. Die richtige und im Kapitel bereits verfuegbare Operation ist, dieselbe Beobachtungsgroesse auf beiden Seiten zu vergleichen: Zellmittel gegen Integral ueber genau diese Zelle bzw. Sensorfunktional gegen den entsprechenden Referenzwert. **Korrektur:** Peaceman als separates Brunnenmodell kennzeichnen. Eine Konzentrationskorrektur aus dem passenden advektiv-dispersiven Green-Kern herleiten; aus dem Druckradius keine allgemeine Extrapolationsformel fuer den Punktsensor behaupten.


### B3R-16 * P2 * -1.190,48 ist eine Differenz zweier positiver Loesungen, kein Unterschwinger

**Fundstelle:** [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 103--105](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L103-L105) * [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 105--107](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L105-L107); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 313--323](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L313-L323) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 313--323](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L313-L323); [labs/revisionspruefung/experiments/druckfahne.py, Z. 151--176](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/revisionspruefung/experiments/druckfahne.py#L151-L176) * [labs/revisionspruefung/experiments/druckfahne.py, Z. 151--176](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/labs/revisionspruefung/experiments/druckfahne.py#L151-L176)

Das Archiv `c19_quellprojektion.json` liefert bei Deltax=0,25 m: bilinear44.134,3873566; verbreitert42.943,9073475; beide Feldminima0. Die Differenz **verbreitert-bilinear** ist -1.190,4800091. Genau das prueft auch `druckfahne.py`. Der Haupttext und die Musterloesung deuten diese Zahl faelschlich als negative Konzentration bzw. bilinearen Unterschwinger, den Glaettung beseitige. Tatsaechlich waechst hier der absolute Punktreferenzfehler durch die Verbreiterung von887,236 auf2.077,716 mg/m^(3). Positive bilineare Interpolationsgewichte koennen aus nichtnegativen Stuetzwerten keine negative Konzentration erzeugen. **Korrektur:** als Sensitivitaet gegenueber Quellverbreiterung und veraenderten zweiten Momenten ausweisen; Massenerhaltung bleibt richtig, Positivitaets- oder Genauigkeitsgewinn folgt daraus nicht.


### B3R-17 * P2 * Der HWBB-Algorithmus verwendet die falsche Wandlaenge fuer die Skalierung

**Fundstelle:** [book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex, Z. 28--35](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L28-L35) * [book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex, Z. 30--37](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L30-L37); [book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex, Z. 110--115](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L110-L115) * [book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex, Z. 112--117](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L112-L117)

Der Text definiert korrekt: Wandknotenmodell L=N-1, Half-Way Bounce-Back mit N Fluidknoten L=N. Der spaetere Algorithmus kombiniert HWBB dennoch mit den N-1-basierten Parametern und der exakten Vierertaktung 257->65. Bei nominal Re1000 entsteht so effektiv Re1003,90625 auf dem Feingitter und Re1015,625 auf dem Grobgitter. Der geometrisch richtige Zeitfaktor ist257/65~=3,953846 statt4; fuer350.000 Feinticks waeren88.521,4 Grobticks dieselbe dimensionslose Zeit, nicht87.500. **Korrektur:** Randkonvention einmal waehlen und in nu,tau,t*, Koordinateninterpolation und Uebergabetaktung konsistent verwenden. Aufgabe III.5.1 ist bei explizitem Wandknotenvertrag rechnerisch korrekt. Das main-LBM-Listing selbst besteht den lokalen Massen-/Endlichkeitscheck; das beweist keine korrekte physikalische Parametrisierung.


### B3R-18 * P2 * CP2-Abweichungen werden staerker kausal erklaert als die Vergleiche erlauben

**Fundstelle:** [book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex, Z. 75--84](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L75-L84) * [book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex, Z. 77--86](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L77-L86); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 365--367](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L365-L367) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 365--367](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L365-L367)

Der Unterschied15,77 % zwischen zwei diskretisierten Feldern isoliert keinen Mach-Effekt. Gleichzeitig aendern sich raeumlicher Operator, Randlage, Eckbehandlung und gegebenenfalls Geometrieskalierung. Ebenso beweist die sehr kleine QSS4--DOP853-Differenz im Vollmodell nicht, dass die18,26 % eines Rank24-ROM ausschliesslich Projektionsabschneidung sind: ROM-Closure, reduzierte Dynamik und dortige Integrationsfehler sind gesondert zu pruefen. Die Musterloesung III.5.4 formuliert dies wesentlich besser als Hypothese und nennt ROM-DOP853 sowie Rangsweep als Kontrollen. **Korrektur:** diese vorsichtige Formulierung auch im Haupttext verwenden. Ein Mach-Sweep bei konstantem Re mit separater Gitter-/Randpruefung und eine Projektionsoracle in derselben Norm wuerden den Ursachenanteil eingrenzen. Die publizierten Vollgitter- und Timingwerte wurden hier aus Quellen geprueft, nicht durch neue350.000-Tick-Rechnungen erzeugt.


### B3R-19 * P2 * Karp--Flatt und Weak Scaling werden ueberinterpretiert

**Fundstelle:** [book/canonical/band3/ch28_parallelisierungsstudien.tex, Z. 30--36](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch28_parallelisierungsstudien.tex#L30-L36) * [book/canonical/band3/ch28_parallelisierungsstudien.tex, Z. 32--38](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch28_parallelisierungsstudien.tex#L32-L38); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 380--399](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L380-L399) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 380--399](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L380-L399)

Die Formeln stimmen, die Ursachenschluesse nicht allgemein. Ein konstantes effektives Karp--Flatt-f kann auch aus einem passend skalierten Overhead entstehen; ein wachsender Wert beweist keinen bestimmten superlinearen Kommunikationsmechanismus. Gegenmodell: ohne seriellen Anteil, aber mit $o_p/T_1=\alpha(1-1/p)$ ist das effektive f konstantalpha. Ebenso identifiziert ein gemessenes S<1 weder GIL noch SMT als Ursache. Bei den konkreten Threadzahlen ist der aggregierte Zusatzaufwand tatsaechlich gross: S2=0,0602705, E2=0,0301353, O2=1,00381 s, f2=32,1837. Das ist eine Diagnose, keine Ursachenisolation.

Die Weak-Scaling-Loesung sagt ausserdem "pro Arbeiter mehr": Tatsaechlich ist $E_{weak}(2)=0,56295<1$ und $E_{weak}(4)=0,31052<1$; nur der Gesamtdurchsatz $pE$ liegt ueber eins. **Korrektur:** "mehr Gesamtdurchsatz bei geringerem Durchsatz je Arbeiter". Aussagen zum GIL auf die verwendete CPython-Konfiguration beschraenken; Profiling, Affinitaet und kontrollierte Varianten liefern die Ursache.


### B3R-20 * P2 * Die Rollback-Speedup-Schranke braucht ein Kostenmodell

**Fundstelle:** [book/canonical/band3/ch28_parallelisierungsstudien.tex, Z. 176--182](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch28_parallelisierungsstudien.tex#L176-L182) * [book/canonical/band3/ch28_parallelisierungsstudien.tex, Z. 178--184](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch28_parallelisierungsstudien.tex#L178-L184)

Aus dem blossen Anteil verworfener Ereignisse folgt keine universelle Speedup-Obergrenze $S_p\le p q_{eff}$. Beispiel:10 nuetzliche Ereignisse kosten je100 Einheiten,90 verworfene nur je1. Dann q=0,1 und p=8 ergaebe die behauptete Grenze0,8; bei ideal verteilter Gesamtarbeit ist jedoch $S=8\cdot1000/1090=7,33945$ moeglich. **Korrektur:** gleichartige Ereigniskosten ausdruecklich voraussetzen oder $q_{eff}$ aus gemessener nuetzlicher Arbeit geteilt durch Gesamtarbeit bilden. Kosten von Rollback, Zustandskopie, Antimessages und Synchronisation separat bilanzieren. Die historische91,7%-Ereignisquote bleibt ein nuetzlicher Befund, aber ist allein keine kostenunabhaengige Laufzeitschranke.


### B3R-21 * P2 * Das Pool-Listing erfuellt das vorher erklaerte Messprotokoll nicht

**Fundstelle:** [book/canonical/band3/ch28_parallelisierungsstudien.tex, Z. 217--234](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch28_parallelisierungsstudien.tex#L217-L234) * [book/canonical/band3/ch28_parallelisierungsstudien.tex, Z. 219--236](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch28_parallelisierungsstudien.tex#L219-L236)

Das Listing misst je nur einen Aufruf, ohne die im Kapitel verlangten Warmups und Wiederholungsmediane. `os.environ.setdefault('OMP_NUM_THREADS','1')` setzt einen bestehenden Wert nicht zurueck; die Gegenprobe mit vorab8 ergibt anschliessend weiterhin8. Die reine Python-Testfunktion nutzt zwar selbst kein BLAS, der allgemeine Hinweis "Threads begrenzen" ist damit aber nicht umgesetzt. **Korrektur:** das Beispiel ausdruecklich als Funktions-/Overhead-Demonstration bezeichnen oder Wiederholungen, Rohzeiten, Median und tatsaechliche Threadpool-Kontrolle implementieren. Der kleine Reviewlauf mit vier Aufgaben*1.000Iterationen auf zwei Workern besteht die Ergebnisgleichheit. Seine Laufzeiten sind kein Nachweis der im Buch genannten Speedups.


### B3R-22 * P2 * Die exakte C03-Modusloesung gilt nicht waehrend endlicher Schaltflanken

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 36--48](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L36-L48) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 38--50](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L38-L50)

Der affine Matrixexponential-Propagator ist fuer konstantes $A_k$ korrekt. Im Referenzmodell besitzt der Schalter aber endliche Anstiegs-/Abfallzeiten, und TaskC variiert diese ausdruecklich. Waehrend der Rampe ist R(t) und damit A(t) zeitabhaengig; die konstante Modusformel ist dort nicht die exakte Loesung. **Korrektur:** Idealflanke bzw. konstante Teilintervalle kennzeichnen; die Rampensegmente separat integrieren oder einen passenden zeitabhaengigen Referenzpropagator angeben. Die vorhandenen C03-Tests vergleichen gerade auch die endlichen Flanken mit unabhaengiger Rampenintegration und bestehen.


### B3R-23 * P2 * RATTLE-Eigenschaften und C07-Stiftkontakt benoetigen getrennte Gueltigkeitsangaben

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 69--80](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L69-L80) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 71--82](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L71-L82); [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 148](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L148) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 150](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L150); [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 297](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L297) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 299](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L299)

C07 wird mit viskoser Daempfung eingefuehrt. Die uebliche Symplektizitaet von RATTLE gilt fuer das entsprechend holonome Hamilton-System, nicht pauschal fuer den gesamten dissipativen, geschalteten Ablauf. Zudem belegt ein fester Pendel-Mannigfaltigkeitstest allein nicht den eventlokalisierten Wechsel des Drehpunkts samt Geschwindigkeitsreset. Der gelesene C07-Referenzkern verwendet eine polare hybride Integration; das RATTLE-Minilabor behandelt ein Pendel mit festem Zwang. **Korrektur:** konservativen RATTLE-Abschnitt, Daempfungsbehandlung und Stiftkontakt einzeln spezifizieren. Den behaupteten Fehler4,45*10^(-16) mit dem tatsaechlichen Messfunktional und dem konkreten geschalteten Lauf verbinden; je nach radialem Abstand oder quadratischem Zwangsresiduum sind auch die Einheiten verschieden. Der numerische Wert wird hier mangels zugeordnetem Trace nicht als widerlegt bewertet, sondern als unzureichend belegte Uebertragung.


### B3R-24 * P2 * SCARA hat zwei Drehkoordinaten und eine translatorische Achse

**Fundstelle:** [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 85--91](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L85-L91) * [book/canonical/band3/ch24_argesim_klassische_systeme.tex, Z. 87--93](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch24_argesim_klassische_systeme.tex#L87-L93)

Der Text nennt qinR^(3) "drei Gelenkwinkel" und alle Ableitungen Winkelgeschwindigkeiten. Im beschriebenen SCARA-Modell ist q3 jedoch eine Hubkoordinate: Der Kern vergleicht q3 mit einer Hindernishoehe und enthaelt fuer die dritte Achse $T_3-m_3g$ geteilt durch eine effektive Masse. **Korrektur:** generalisierte Koordinaten $(\theta_1,\theta_2,z)$ und Geschwindigkeiten $(\dot\theta_1,\dot\theta_2,\dot z)$ verwenden; gemischte Einheiten sowie Motor-/Getriebeumrechnung erlaeutern. Das kompakte Matrixsystem bleibt als Darstellung in generalisierten Koordinaten moeglich.


### B3R-25 * P3 * Kleine Formulierungen erzeugen unnoetig starke mathematische Versprechen

**Fundstelle:** [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 162](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L162) * [book/canonical/band3/ch23_methodik_vergleichsstudien.tex, Z. 164](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L164); [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 81](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L81) * [book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex, Z. 83](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L83); [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 239--251](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_p1_loesungen.tex#L239-L251) * [book/canonical/appendices/appE_band3_p1_loesungen.tex, Z. 239--251](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_p1_loesungen.tex#L239-L251)

Mehrere Stellen sollten praezisiert werden: RMSE/sigma entdeckt nicht "jeden" Implementierungsfehler, sondern die im beobachteten Signal sichtbaren Abweichungen. Die Sweby-Ungleichung psi(r)<=min(2r,2) gilt fuer r>=0; fuer r<0 setzt ein TVD-Limiter psi=0. Hoeffding ist nicht "voraussetzungsfrei", sondern verteilungsarm unter Unabhaengigkeit und sicheren Schranken;42 CLT-Replikationen sind eine asymptotische Planung, keine allgemeine finite99%-Garantie. In der Diodenloesung ist R_(2)I_(s) eine Spannung in V statt A. "442Innenpunkte" im CP2-Grenzabschnitt muss442Zeit-/Fensterkontrollen heissen. Bei C07 sollte Drehimpuls ausdruecklich um den neuen Drehpunkt gemeint sein. **Korrektur:** jeweils Variable, Messgroesse, Voraussetzungen und Gueltigkeitsbereich in denselben Satz aufnehmen.


### B3R-26 * P3 * Das Vorwort verwechselt Modellzahl, Konfigurationen und Vollstaendigkeit der NO-Taxonomie

**Fundstelle:** [book/canonical/band3/00_frontmatter.tex, Z. 31--33](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/00_frontmatter.tex#L31-L33) * [book/canonical/band3/00_frontmatter.tex, Z. 31--33](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/00_frontmatter.tex#L31-L33); [book/canonical/band3/00_frontmatter.tex, Z. 80--84](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/00_frontmatter.tex#L80-L84) * [book/canonical/band3/00_frontmatter.tex, Z. 80--84](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/00_frontmatter.tex#L80-L84)

"Alle zehn Neural-Operator-Klassen" bezeichnet keine abgeschlossene wissenschaftliche Taxonomie: Gemeint sind zehn im Projekt ausgewaehlte Implementierungsfamilien; DeepONet, PINO und extern eingeordnete Architekturen werden zusaetzlich behandelt. "57-Modell-Katalog" verwechselt die57Loeserkonfigurationen der Vergleichssuite mit den24ARGESIM-Katalogproblemen bzw. ausgewaehlten Teilfaellen. Auch1.513Laeufe sind nicht1.513verschiedene mathematische Modelle. **Korrektur:** "die zehn hier untersuchten Operatorfamilien", "57Loeserkonfigurationen" und "1.513historische Laeufe" verwenden. Das Vorwort sollte die in spaeteren Kapiteln belegten Fehlergrenzen, Zertifikatsannahmen und experimentellen Statusangaben vorwegnehmen, statt gepruefte Allgemeingueltigkeit zu suggerieren.


## Einzelpruefung der 30 Aufgaben III.1--III.6

"OK mit Annahme" bedeutet: Die Rechnung stimmt innerhalb des angegebenen Modells; die Einschraenkung gehoert zur Aufgabenstellung oder Loesung.

| Aufgabe | Ergebnis | Begruendung / Korrektur |
|---|---|---|

| III.1.1 | OK | Budgets 0.006/0.0005/0.0018; S=10/9, daher accuracy_miss. |

| III.1.2 | TEXTKORREKTUR | Ratios und Loesung korrekt; L3 hat allein hoechste Siegesquote 0.4, nicht geteilt. B3R-01. |

| III.1.3 | OK | Nichtdominiert A/B/C/E; zulaessige Front C/E. |

| III.1.4 | OK | Alle 35 ganzzahligen Aufteilungen enumeriert: (2,1,1,0) minimiert maximalen Halbfehler auf 2; uniform 3. |

| III.1.5 | OK_MIT_ANNAHME | DP-/Intervallargument korrekt; mittlere 1.5 Ablesungen setzt Gleichverteilung der vier Szenarien voraus; Hoeffding 738 unabhaengige Replikationen. |

| III.2.1 | TEXTKORREKTUR | 4,725,000 und 2,857,949 sind Stabilitaetsabschaetzungen. Behauptung real gemessener Schrittzahl in Loesung entfernen. B3R-05. |

| III.2.2 | OK_MIT_ANNAHME | Sprungwerte und Umkehrwinkel fuer starren Stab korrekt; Loesung weist zutreffend auf erschlaffenden flexiblen Faden hin. |

| III.2.3 | KORREKTUR | Kollision3 im Listing 1--2, in Musterloesung3--4. Gleichzeitigkeit nicht spezifiziert; SIR-Rechnung korrekt. B3R-07. |

| III.2.4 | EINHEIT_KORRIGIEREN | Ball- und Faltpunktzahlen korrekt. R2*Is hat Volt, nicht Ampere (Loesung166). |

| III.2.5 | BEGRIFFE_KORRIGIEREN | Gewichtete Bilanz und Newtonzahlen korrekt; C01-Defektzentren statt Lithiumatome; bei P-Lf!=0 keine Erhaltungsinvariante. B3R-04. |

| III.3.1 | OK_MIT_ANNAHME | Ein-Tank-Linearisierung; 35.1556s ist strikte obere Grenze/Supremum, am Rand Pol=-1; kein Nachweis fuer volle Fuzzy-Zweitankstrecke. |

| III.3.2 | OK_MIT_PRAEZISIERUNG | Beide angegebenen Mikro-/Prioritaetsfolgen sind gueltig; eine explizite totale Prioritaet kann auch ohne separaten Mikroindex deterministisch sein. B3R-10. |

| III.3.3 | OK | 13 Sendungen, 12 Ankuenfte, 23 Auslieferungen; Bestaende660/50/94, geliefert506, Gesamt1310. |

| III.3.4 | TEXTKORREKTUR | 679 und asymptotische CLT-Planung42 korrekt. Hoeffding braucht Unabhaengigkeit und sichere Schranken; nicht voraussetzungsfrei. |

| III.3.5 | KORREKTUR | a) Release-before-acquire beweist keine globale Deadlockfreiheit; erneute Aktivierung blockierter Anforderungen spezifizieren. b) gekoppelte ZOH-Matrix und Spektralradius korrekt. B3R-10. |

| III.4.1 | OK | dxmax0.5; Pe4; zentrale Loesung -0.5, Upwind1/6. |

| III.4.2 | OK | Explizit anisotrope Variante: Rmax1.3376/d, hmax0.7476076555d. |

| III.4.3 | OK | Quellrate vervierfacht; injizierte Masse bleibt1,728,000mg. |

| III.4.4 | MODELLGRENZE | Arithmetik +0.931%/-2.037% korrekt. Radialer Peaceman-Druckradius ist kein allgemeiner Sensor-Punktkorrektor fuer transiente Konzentration. B3R-15. |

| III.4.5 | KORREKTUR | Zerlegung und Massenerhaltung korrekt. -1190.48 ist breit-bilinear, kein negativer Konzentrationsausreisser; gegenteilige Wirkung im Archiv. B3R-16. |

| III.5.1 | OK_MIT_GEOMETRIE | nu0.0256,tau0.5768,Ma0.13856,128000Ticks nur fuer Wandknotenabstand N-1; HWBB verlangt N. B3R-17. |

| III.5.2 | OK | Ordnungen1.16067/1.04727; Loesung formuliert Ursachen ausdruecklich nur als moegliche Beitraege. |

| III.5.3 | OK_MIT_ANNAHME | w=4.46998456e-8, Produkt3.306652e-10; gilt unter der ausdruecklich genannten lokalen Felddifferenzannahme. |

| III.5.4 | PRAEZISIERUNG | ROM-Ursache ist Hypothese. Gleicher ROM mit DOP853 sowie Rangsweep sinnvoll; Projektion, Closure und Zeitfehler getrennt pruefen. B3R-18. |

| III.5.5 | OK_MIT_NORMVERTRAG | Euler reproduziert G; exakter Hilfs-ODE-Fluss im Allgemeinen nicht. POD-Untergrenze nur fuer identischen Unterraum und gleiche Norm/Gewichte. 442 sind Zeitkontrollen. |

| III.6.1 | TEXTKORREKTUR | Kennzahlen korrekt. Konkreter enormer Mehraufwand belegt; Ursache GIL nicht allein aus Quotient identifiziert. B3R-19. |

| III.6.2 | TEXTKORREKTUR | Kennzahlen korrekt; mehr Gesamtdurchsatz, nicht mehr pro Arbeiter. SMT-Kausalitaet benoetigt kontrollierte Messung. B3R-19. |

| III.6.3 | OK | 43.21/117.50/22.88micros sind Gesamtlaufzeit pro gezaehlter Vektor-RHS, keine isolierte RHS-Latenz; Loesung grenzt richtig ab. |

| III.6.4 | OK_MIT_PRAEZISIERUNG | Halo369360/147744B,60% weniger. Bounded Time Window kann Rollbacks reduzieren; garantiert ohne weitere Bedingungen nicht exakt deren Vermeidung. |

| III.6.5 | OK_MIT_EVIDENZGRENZE | IPC76,383,552/50,041,200B; MPI17.192/30.1448GB korrekt. Laufzeitursache Packing/Cache bleibt kontrolliert zu pruefende Erklaerung. |


## Sprache, Einfuehrungen und didaktischer Aufbau III.1--III.6

Die v12-Absaetze "Erst verstehen" verbessern den Zugang: Sie fuehren einen beobachtbaren Konflikt ein, bevor Messzahlen und Methodenfamilien folgen. Die anschliessenden Leitfragen bleiben allerdings stark mit nachtraeglichen Ergebnissen beladen. Ein Anfaenger kann "15,77 %", "0,000391 %", QSS4, DOP853, Hankel und350.000Ticks noch nicht sinnvoll einordnen, bevor Modell, Zielgroesse und Beobachtungsgitter definiert sind. Pro Einstieg sollte deshalb eine Kernfrage stehen; genaue Vergleichswerte gehoeren nach der Definition ihres Nenners, ihrer Norm und ihres Datenstands.

**Konkrete Ersatzfassungen als redaktioneller Vorschlag, nicht als Repositoryaenderung:**

**III.1:** "Zwei Loeser bearbeiten dieselbe Aufgabe. Einer ist schneller, verfehlt aber das Genauigkeitsziel. Fuer einen fairen Vergleich legen wir zuerst Modell, Referenzgroessen und Toleranzen fest. Erst die bestandenen Laeufe vergleichen wir nach Kosten; fehlgeschlagene Laeufe bleiben bei der Erfolgsquote sichtbar."

**III.2:** "Eine geringe Zahl von Zustaenden macht ein Simulationsproblem nicht automatisch einfach. Sehr unterschiedliche Zeitskalen, Schaltbedingungen und Zwangsbedingungen stellen eigene Anforderungen an den Loeser. An neun ARGESIM-Modellen pruefen wir deshalb zunaechst die mathematische Struktur und danach geeignete Verfahren."

**III.3:** "Gleichzeitige Ereignisse koennen unterschiedliche Folgezustaende erzeugen, wenn ihre Konfliktregel unklar bleibt. Wir legen fest, welche Zustaende vor einer Anforderung bereits aktualisiert sein muessen. Eine solche Ereignisordnung macht den Ablauf nachvollziehbar; Deadlockfreiheit pruefen wir zusaetzlich am Ressourcenprotokoll."

**III.4:** "Beim Transport einer geloesten Substanz sind Konzentration, transportierte Masse und Sensorwert verschiedene Pruefgroessen. Eine Rechnung kann Masse erhalten und trotzdem negative Konzentrationen oder ungenaue Sensorwerte liefern. Wir untersuchen raeumliche Fluesse, Zeitschrittgrenzen und die Unterscheidung zwischen Punktwert und Zellmittel."

**III.5:** "Eine bewegte Deckelwand setzt die Fluessigkeit in einer geschlossenen Kavitaet in Bewegung. Um zwei numerische Beschreibungen zu vergleichen, muessen Reynolds-Zahl, Wandpositionen, Beobachtungszeiten und Auswertungsnorm uebereinstimmen. Erst dann lassen sich Unterschiede durch Zeitintegration, raeumliche Aufloesung und Modellreduktion untersuchen."

**III.6:** "Zusaetzliche Rechenkerne koennen Laufzeit sparen, aber auch Start-, Kommunikations- und Wartekosten verursachen. Wir messen deshalb Gesamtlaufzeit und Arbeitsmenge gemeinsam. Aus Speedup und Effizienz erkennen wir eine Skalierungsgrenze; deren Ursache pruefen wir anschliessend mit passenden Kontrollmessungen."

In den Ergebnisteilen sollten "garantiert", "exakt", "ausschliesslich", "immer" und kausale Formulierungen wie "ausgeloest durch" nur mit passendem Nachweis stehen. Statt "Exaktheit" ist bei einer numerischen Referenz haeufig "unter der ausgewiesenen Toleranz geprueft" richtig. Historische Resultate brauchen Datensatz, Revision und konkrete Konfiguration. Bei deutschsprachigen Erklaerungen helfen durchgehend "Zeitschritt", "Mikrostufe", "Referenzwert", "Messgroesse" und "bestanden"; unvermeidliche API-/Methodennamen duerfen unveraendert bleiben.

## Was in III.1--III.6 bestaetigt wurde

Das zweistufige Ereignis-/Genauigkeitstor, der konstante Problemnenner im Leistungsprofil und die absolute/relative Budgetform sind sinnvoll. Minimax-Mittelpunkt und harmonischer relativer Minimax-Schaetzer stimmen. Die C01-Bilanz, C03-Matrix in konstanten Modi, C05-Schaltfolge und affine Semigruppeneigenschaft, C07-Geschwindigkeitssprung sowie C12-Impuls-/Dissipationsgesetz wurden algebraisch bzw. numerisch bestaetigt. Die ZOH-Stabilitaetsrechnung ist fuer das ausdruecklich reduzierte Ein-Tank-Modell korrekt; die gekoppelte Zweitank-Musterloesung gibt den passenden Spektralradiusvertrag an. Auch Quellmassen-Skalierung, C19R-Standardreferenz, Hermite-Gewicht, lokale LBM-Massenbilanz, Halo-/IPC-Arithmetik und die Kennzahlformeln halten den angegebenen Pruefungen stand.

Besonders brauchbar sind die bereits vorhandenen Abgrenzungen zwischen Gesamtzeit pro gezaehlter Vektor-RHS und isolierter RHS-Latenz, zwischen diskretem LBM-Schritt und dem Fluss einer Hilfs-ODE sowie zwischen empirischem Rangfehler und einer Oracle-Projektionsuntergrenze. Diese Praezision sollte auf die uebrigen Ergebnisinterpretationen uebertragen werden.

## Teil B -- Kapitel III.7--III.12

## Tiefenreview Band III.7--III.12: Neural Operators, UQ, ROM, Zustandsschaetzung und MPC

Stand: 7. Dezember 2026. Dieser Teilbericht umfasst die Kapitel III.7--III.12, ihre 24 Aufgaben mit Musterloesungen, die sechs abgedruckten Python-Bloecke und die unten ausgewiesenen Implementierungen. Er ergaenzt den frueheren Ueberblicksreview; fruehere Befunde sind ausdruecklich gekennzeichnet. Die Untersuchung veraendert keine Repositorydateien.

## 1. Bezugsstaende und Aussagegrenzen

| Snapshot | Commit |
|---|---|
| main | `8957cd9029ee66ba9d1eb9c313633b455290eff0` |
| v12 | `626456e6f2127167b7db0e244ca22726bf40cd48` |

Im Folgenden beziehen sich `ch29` bis `ch34` auf die vollstaendigen Pfade unter `book/canonical/band3/`:

| Kuerzel | Datei | Zeilen main / v12 |
|---|---|---:|
| ch29 | `ch29_sciml_grundlagen_c18.tex` | 436 / 438 |
| ch30 | `ch30_neural_operators.tex` | 590 / 759 |
| ch31 | `ch31_fehler_ood_uq_hybrid.tex` | 359 / 361 |
| ch32 | `ch32_modellreduktion_zustandsschaetzung.tex` | 428 / 430 |
| ch33 | `ch33_mpc_kranregelung_c13.tex` | 377 / 379 |
| ch34 | `ch34_methodenwahl_forschungsfragen.tex` | 308 / 310 |

Alle sechs Haupttexte und der zugehoerige Loesungstext `book/canonical/appendices/appE_band3_loesungen.tex` wurden vollstaendig gelesen. Fuer v12 wurden saemtliche Unterschiede einschliesslich des 20-Karten-Atlas gelesen und der unveraenderte Text mit main abgeglichen. In ch29 und ch31--34 verschieben sich die hier genannten inhaltlichen Fundstellen durch den zusaetzlichen Einstieg um **+2 Zeilen**. In ch30 gilt bis einschliesslich main:92 ebenfalls **+2**; ab main:93 lautet die Verschiebung **+169**. Die Loesungen und alle hier geprueften Python-Implementierungen sind in beiden Staenden gleich. Die einzelnen SHA-256-Werte und die exakten uebereinstimmenden Zeilenbloecke stehen in `source_manifest.json` und `version_comparison.json`.

Die Untersuchung prueft Mathematik, Herkunft der Aussagen, Quellcode, tatsaechlich ausfuehrbare kleine Beispiele und gezielte Gegenproben. Sie ist keine erneute Trainings- oder Performancekampagne. Torch ist in der Reviewumgebung nicht installiert. Darum wurden die Torch-Listings aus III.8 und III.9 nicht fachlich durch Ausfuehrung abgenommen. Ihre Importabbrueche werden als **fehlende optionale Abhaengigkeit**, nicht als Implementierungsfehler gezaehlt. Aussagen zu den Torch-Klassen beruhen auf vollstaendiger Codelektuere und ausdruecklich bezeichneten unabhaengigen algebraischen Gegenproben. Die vollstaendige visuelle Abnahme der Abbildungen liegt beim Hauptreview.

## 2. Ergebnis und Priorisierung

Der Text enthaelt viel sorgfaeltige und brauchbare Substanz: Die Unterscheidung zwischen Ein-Schritt-Vorhersage und freiem Rollout, der getrennte Konformkalibrierungssplit, die Warnung vor Interpretationen der Snapshot-Energie als allgemeiner Dynamikgarantie und die Voraussetzungen des Offset-free-Satzes sind fachlich wertvoll. Die vollstaendigen kleinen Handrechnungen sind ueberwiegend korrekt. Die ausgefuehrten C18-, POD- und C13-Listings reproduzieren ihre Kernaussagen. Die vier kleinen Labore ME15--18 bestehen ihre eigenen 22 Kontrollen je Snapshot.

Die wichtigsten Korrekturen betreffen den Unterschied zwischen mathematisch beschriebenen Schutzmechanismen und tatsaechlich implementierter Funktion. `HybridCorrectedSolver` besitzt weder die behauptete Nebenbedingungsprojektion noch ein duales Fehlerzertifikat. Beim MPC existieren dagegen konkrete ausfuehrbare Gegenbeispiele fuer eine vorzeitig als geloest zurueckgegebene Optimierung, still gelockerte harte Nebenbedingungen, einen nicht stationaeren Zielwert nach Clipping und einen nicht ausgeloesten Fallback bei NaN-Vorhersagen. Diese Punkte sollten vor einer Darstellung als verifizierte oder fehlergesicherte Referenz beseitigt werden.

Prioritaeten: **P1** bedeutet eine zentrale unzutreffende Sicherheits-/Nachweisaussage. **P2** kennzeichnet fachlich relevante Fehler oder reproduzierte Vertragsabweichungen. **P3** betrifft didaktische und terminologische Praezisierungen. Die Prioritaet bewertet die vorliegende Lehr- und Referenzsoftware; sie unterstellt keinen Einsatz an einer realen Anlage.

| ID | Prioritaet | Kurzbefund | Herkunft |
|---|---|---|---|
| B3A-01 | P1 | Fehlerzertifikat und Projektion des Hybrid-Solvers sind nicht implementiert | alter F01, erneut verifiziert |
| B3A-02 | P2 | Nicht-finites Mischgewicht loest nicht zuverlaessig den Fallback aus | neu |
| B3A-03 | P2 | OOD-Spektralstatistik erfasst nur eine Richtung und keinen parametrischen Cutoff | neu |
| B3A-04 | P2 | FNO-Fehlerzerlegung laesst interne Diskretisierungs-/Aliasfehler aus | alter F04 |
| B3A-05 | P2 | Ungerade Eingabespiegelung allein erzwingt keine Dirichlet-Ausgabe | alter F05 |
| B3A-06 | P2 | Lokale Gauss-NLL-UQNO wird mit dem publizierten Quantiloperator vermischt | alter F06 |
| B3A-07 | P2 | Modale DST-Projektion ist fuer zugelassene kleine Gitter nicht korrekt | neu |
| B3A-08 | P2 | Amortisierte Batchzeit wird als allgemeine Anfragezeit verwendet | alter F11, praezisiert |
| B3A-09 | P2 | Aufloesungseffekt und seine Ursache sind im Versuch nicht isoliert | alter F10 |
| B3A-10 | P2 | Gemeinsamer Benchmark aller Familien und allgemeine Rangfolge zu weit behauptet | alter F12 |
| B3A-11 | P2 | Hybridfehler und Fallbackdiagnostik stammen aus verschiedenen OOD-Proben | neu |
| B3A-12 | P2 | Vollstaendige Steuerbarkeit wird faelschlich als notwendige LQR-Voraussetzung bezeichnet | alter F09 |
| B3A-13 | P2 | PBH-Ergebnis steuert das tatsaechliche Beobachtbarkeitsurteil nicht | neu |
| B3A-14 | P2 | Versprochene PSD-Pruefungen im KF/EKF fehlen | neu |
| B3A-15 | P2 | Abfall der Singulaerwerte einer wandernden Front mit Rangfehler verwechselt | neu |
| B3A-16 | P2 | MPC-Abbruch anhand kleiner Iterationsaenderung akzeptiert deutlich falsches QP-Ergebnis | neu |
| B3A-17 | P2 | Projektor lockert unloesbare harte Ratenbedingungen still | neu |
| B3A-18 | P2 | Stationaere Zielwertberechnung verwendet Solve/Least-Squares plus Clipping | neu |
| B3A-19 | P2 | C13-Fallback ignoriert NaN-Praediktionsfehler | neu |
| B3A-20 | P2 | Deterministische Fehlerschranken nichtlinearer Zeit-PDE werden pauschal als offen bezeichnet | neu |
| B3A-21 | P2 | Musterloesung III.11.4 garantiert Sensor-Offsetfreiheit ohne ausreichende Voraussetzungen | neu |
| B3A-22 | P3 | C18-Abhaengigkeiten und konkret verwendetes Trainingsverfahren nicht klar getrennt | neu |

## 3. Neural Operators, Fehler und wissenschaftliche Darstellung

### B3A-01 -- P1: Die beschriebenen Zertifikate gehoeren nicht zur implementierten Hybrid-Klasse

**Fundstellen:** ch31 main:112--150, 160, 222--230 / v12:114--152, 162, 224--232; `argesim_benchmarks/solvers/sciml/operators.py:993--1109` in beiden Staenden.

Der Text erklaert ausdruecklich, `HybridCorrectedSolver` verbinde drei Bausteine: physikalische Basis plus Residuum, OOD-Ueberblendung und eine konforme Nebenbedingungsprojektion samt dualem Fehlerzertifikat. Der Algorithmus nimmt Pruefung und Rueckfall auf Basis dieser Bedingungen auf. Die Klasse implementiert aber ausschliesslich den ersten Teil und eine heuristische Mischregel aus Eingangsenergie und Spektrum. Ihr Konstruktor besitzt keine Projektion, kein System `K`, keinen dualen Zeugen, keine zertifizierte Stabilitaetskonstante und kein Fehlerbudget. Im vollstaendigen Vorwaertspfad gibt es keinen solchen Aufruf. Der Docstring nennt dennoch einen `error-bounded fallback`.

Die Formeln zur gewichteten affinen Projektion und zum linearen dualen Zertifikat sind unter den angegebenen Voraussetzungen korrekt. Die Identitaet `Q(u)-q = d^(T)K^(-1)r` begruendet jedoch keine Garantie fuer einen Aufruf der vorhandenen Klasse. Ein geringer beobachteter Feldfehler und ein Eingangs-OOD-Score ersetzen weder diesen Nachweis noch eine validierte Fehlerschranke des Rueckfallverfahrens.

**Korrektur:** Vorhandene Klasse als empirisch abgesicherten Residualhybrid mit heuristischem OOD-Monitor beschreiben. Die dritte Stufe ausdruecklich als mathematischen Erweiterungsentwurf kennzeichnen oder eine konkrete Schnittstelle fuer Projektion, primal/duale Residuen, zertifizierte Stabilitaetskonstante und Akzeptanzbudget implementieren. Der Text sollte zeigen, welcher Rueckfall welche Genauigkeit fuer welche Problemklasse garantiert. Der optionale Fall `fallback_fn=None` muss als ungesicherter Betrieb erkennbar bleiben.

**Nachweisgrenze:** Vollstaendige Klassenlektuere; kein Torch-Lauf. Dies ist eine direkt im Quellcode belegte fehlende Funktion, kein aus fehlendem Torch abgeleiteter Verdacht. Die neueren Atlasbeschriftungen und die ausdruecklich externe PCM-Abbildung in ch31:158 machen die Herkunft einzelner Ideen deutlicher, beheben aber die konkrete Klassenbehauptung nicht.

### B3A-02 -- P2: NaN im Score oder Gewicht kann die Abschaltung umgehen

**Fundstellen:** ch31 main:132--137 / v12:134--139; `operators.py:1030--1041,1050--1100`.

Der Text verlangt ausdruecklich den harten Rueckfall bei nicht-finiter Ausgabe **oder nicht-finitem Gewicht**. Im Code wird nur `hybrid_raw` auf Finitheit geprueft. Ist dieser Wert endlich, bleibt ein NaN in `alpha_pre` als NaN in `alpha` erhalten. Die Entscheidungsbedingung lautet `(~finite_hybrid) | (alpha < 0.999)`. Der Vergleich mit NaN ist falsch; fuer eine endliche Hybridausgabe wird der Fallback dann nicht ausgewaehlt. Die Funktion gibt das Hybridergebnis samt NaN-Gewicht zurueck.

Dies benoetigt nicht einmal zwingend eine nicht-finite Eingabe: Endliche float32-Werte der Groessenordnung `1e30` koennen in RMS-Quadraten oder Spektralleistungen ueberlaufen; ein Anteil `inf/inf` erzeugt NaN. Eine physikalische oder gelernte Abbildung kann zugleich weiterhin endliche Werte liefern. Die unabhaengige NumPy-Gegenprobe reproduziert die IEEE-Vergleichslogik und den Ueberlauf, fuehrt ausdruecklich **nicht** das Torch-Modul aus.

Ausserdem werden Basis und Residualnetz bereits in Zeilen 1070--1072 fuer alle Eingaben ausgewertet. Selbst bei zuvor bestimmtem `alpha=0` findet daher keine vorgelagerte ausschliessliche klassische Auswertung statt. Das ist fuer Laufzeit und moegliche Ausnahmen des Residualnetzes relevant.

**Korrektur:** Score, Eingaben, Gewicht und Ausgaben explizit pruefen; ungueltige Gewichte auf harten Rueckfall setzen. Falls Abschaltung vor teurem oder nicht zulaessigem Netzaufruf Teil des Vertrags sein soll, diese Faelle vor der Netzauswertung partitionieren. Ausnahmen und Fehlversuche im Kostenprotokoll erfassen.

### B3A-03 -- P2: Der beschriebene zweidimensionale spektrale Monitor entspricht nicht seiner Berechnung

**Fundstellen:** ch31 main:119--122, 157--162 / v12:121--124, 159--164; `operators.py:1017--1041`.

Der Text beschreibt einen Hochfrequenzanteil oberhalb einer parametrischen, am Trainingsband kalibrierten Modengrenze `k_cut`. Die Klasse besitzt diesen Parameter nicht. Sie nimmt die Haelfte der Laenge der **letzten** FFT-Achse als Trennindex und summiert nur ueber den entsprechenden letzten-Achsen-Ausschnitt. Frequenzen in der ersten Raumrichtung werden nicht begrenzt.

Auf einem 64*64-Gitter haben `cos(x_(1))` und `cos(12x_(1))` denselben RMS-Wert und in der letzten Richtung ausschliesslich die Nullmode. Der verwendete Hochfrequenzanteil ist fuer beide exakt null. Damit kann eine erhebliche Frequenzverschiebung in der ersten Richtung den beschriebenen Score unveraendert lassen. Die algebraische Gegenprobe ist in `targeted_checks.py` dokumentiert.

**Korrektur:** Entweder die tatsaechliche anisotrope Kennzahl samt Blindstelle beschreiben oder einen expliziten physikalischen/parametrischen Frequenzbereich fuer beide Achsen definieren. Bei verschiedenen Gittern muss die Grenze zur physikalischen Wellenzahl und zum trainierten Modenband passen. Eine blosse mittlere Energieaenderung ist keine allgemeine OOD-Erkennung. Besonders die Formulierung in Loesung III.9.4, der Monitor erkenne steile Kanten sofort, sollte entsprechend bedingt werden.

### B3A-04 -- P2: Die Fehlerzerlegung enthaelt nicht den Diskretisierungsfehler im Inneren des Netzes

**Fundstellen:** ch30 main:69--92 / v12:71--94. Primaerquelle: [Lanthaler, Stuart, Trautner, Discretization Error of Fourier Neural Operators](https://arxiv.org/abs/2405.02221), insbesondere die ausdruecklich getrennte Fehlerquelle zwischen kontinuierlicher FNO-Definition und Gitterimplementierung.

Die dargestellte Dreieckszerlegung fuer kontinuierliche Abbildungen und projizierte Eingaben ist algebraisch zulaessig. Der Schluss, Gitterverfeinerung reduziere lediglich den Term fuer die Abtastung der niedrigen Eingangmoden, ist fuer die tatsaechlich mehrschichtige diskrete FNO-Auswertung zu eng. Nichtlinearitaeten erzeugen neue Frequenzen; nachfolgende diskrete Fourieroperationen koennen diese aliasieren. Dieser Fehler kann auch bei exakt repraesentiertem Eingang auftreten.

**Konkrete Gegenprobe:** Eingang `a(x)=cos(3x)`, behaltene Moden `|k|<=3`; zwischen Spektralschritten werde quadriert. Dann ist `a^(2)=(1+cos(6x))/2`. Auf acht periodischen Knoten aliasiert Mode 6 auf Mode -2 und bleibt mit Amplitude 0,5 im beibehaltenen Band. Auf 16 Knoten ist Mode 6 aufgeloest und wird beim anschliessenden Abschneiden entfernt. Der Eingang ist auf beiden Gittern exakt repraesentierbar. Der dritte, ausschliesslich eingangsbezogene Term kann also null sein, waehrend die Ausgaben verschieden sind.

**Korrektur:** Kontinuierlichen Operator `Gtheta` und diskrete Umsetzung `Gtheta,N` unterscheiden und einen Term wie `||Gtheta(P_Ka)-I_NGtheta,N(S_Na)||` ergaenzen. Regularitaet, Quadratur, Antialiasing und die Behandlung der Nichtlinearitaet nennen. Die zutreffende Parseval-Abbruchschranke bleibt bestehen. Fuer Punktabtastung eines allgemeinen `L^(2)`-Elements muss zusaetzlich eine geeignete regulaere Repraesentantenklasse oder eine Zellmittel-Repraesentation vereinbart werden.

ME15 besteht seine Gitterprobe, widerlegt diesen Befund aber nicht: Dort folgt die einzelne nichtlineare Aktivierung erst auf den letzten Spektralschritt. Genau die erneute Fourierauswertung nach einer Nichtlinearitaet wird damit nicht geprueft.

### B3A-05 -- P2: Ungerade Fortsetzung ist ohne Paritaetserhaltung kein Randvertrag

**Fundstellen:** ch30 main:92, 387--404, 527 / v12:94, 556--573, 696.

Die ungerade Spiegelung eines Eingangs kann dessen Sinusdarstellung herstellen. Ein allgemeiner gelernter komplexer Fouriermultiplikator muss diese Paritaet jedoch nicht erhalten. Auch Bias und nicht ungerade Aktivierungen koennen den Unterraum verlassen.

Die im Kapitel selbst durchgerechnete Vierpunktfolge `(0,1,0,-1)` zeigt dies besonders anschaulich: Multiplikation der positiven Frequenz mit `i` und reelle Ruecktransformation liefert `(1,0,-1,0)`. An beiden Dirichlet-Endpunkten stehen dann `1` und `-1`. Die Fourier-Handrechnung ist korrekt; gerade sie widerlegt eine unbedingte Randgarantie durch Eingabespiegelung.

**Korrektur:** Spiegelung als Behandlung der Eingangsdaten erklaeren und zusaetzlich paritaetserhaltende Schichten, eine explizite Sinus-Ausgabebasis oder eine harte Randprojektion verlangen. Periodizitaet, Paritaet und Dirichlet-Randwert sind drei verschiedene Eigenschaften.

### B3A-06 -- P2: UQNO-Prototyp und zitierte Methode klar auseinanderhalten

**Fundstellen:** ch30 main:107,165--177,280 / v12:276,334--346,449; `operators.py` Klasse `UQNO2d`; `sciml_operator_study.py` Trainings- und Kalibrierungspfad.

Das lokale Modell verwendet einen gemeinsamen FNO-Rumpf, Mittelwert- und positiven Skalenkopf, heteroskedastische Gauss-NLL und eine anschliessende eigene Split-Conformal-Kalibrierung. Diese Konstruktion ist mathematisch plausibel. Ihre Darstellung unter der direkten Referenz `ma2024uqno` und die Tabellenbeschreibung des Originals als Quantil-/Varianzkopf verwischen jedoch die Methode des zitierten Beitrags. [Ma, Azizzadenesheli, Anandkumar](https://arxiv.org/html/2402.01960v2) entwickeln einen Quantiloperator mit entsprechender Quantil-Lernaufgabe und einer Risiko-/Funktionskalibrierung; dies ist nicht dieselbe Architektur- und Lossbeschreibung wie die lokale Gauss-NLL-Variante.

**Korrektur:** Den lokalen Namen beibehalten, aber ausdruecklich als eigene heteroskedastische FNO-Baseline mit separatem Conformal-Wrapper kennzeichnen. Originale Kalibrierungsgroesse, Quantilloss und lokale `sample_max`-Abdeckung in getrennten Zeilen erklaeren. Die lokale endliche Rangquantilregel und ihr Austauschbarkeitsvorbehalt sind fuer sich korrekt und werden durch diese Herkunftskorrektur nicht ungueltig.

### B3A-07 -- P2: Die behauptete modale Exaktheit setzt aufloesbare, eindeutige DST-Moden voraus

**Fundstellen:** ch30 main:253--254,285 / v12:422--423,454; `operators.py:928--991`.

Das Kapitel laesst quadratische Gitter mit `H>=3` zu und beschreibt eine exakt normierte DST-I-Projektion. Die voreingestellte Modenmenge enthaelt allerdings Wellenzahlen bis 3. Fuer `H` Knoten einschliesslich beider Raender duerfen DST-I-Moden nur aus `1,...,H-2` stammen. Der Code prueft weder diese Bedingung noch doppelte Moden.

**Gegenprobe:** Bei `H=3` gibt es nur einen Innenknoten je Achse. Die diskreten Moden `(3,1)` und `(1,3)` sind jeweils das Negative der Mode `(1,1)`; Moden mit einer 2 verschwinden. Schon bei Zeithorizont null rekonstruiert der Code aus `phi_(11)` den Wert `3phi_(11)`, obwohl der Propagator die Identitaet sein muesste. Der Gramrang ist 1. Bei `H=5` sind die sechs voreingestellten Moden unabhaengig; dieselbe Kontrolle rekonstruiert bis auf Rundung die Identitaet.

**Korrektur:** `1<=m_k,n_k<=H-2`, eindeutige Moden und ausreichende Gittergroesse pruefen; fuer die aktuelle Standardmodenliste mindestens `H=5` verlangen. Bei allgemeiner Basis ist eine Gram-/Massenmatrix statt der konstanten DST-Normierung noetig. Die Gegenprobe ist eine unabhaengige NumPy-Auswertung derselben Sinusbasis und keine Torch-Ausfuehrung.

Zusaetzlich ist die dokumentierte Positivitaetsabbildung in main:254 nicht vollstaendig elementweise: `operators.py:977` wendet `softplus` auf **alle** Diffusivitaeten an, sobald irgendeine negativ ist. Ein positiver Parameter springt dann mit um. Eine durchgehend glatte positive Parametrisierung waere fachlich und numerisch klarer als der dokumentierte unstetige Zweig; positive Initialisierung garantiert nicht, dass Training den negativen Bereich nie erreicht.

### B3A-08 -- P2: Batchdurchsatz pro Feld ist keine gemessene Einzelanfragelatenz

**Fundstellen:** ch30 main:367,372,436,487--507 / v12:536,541,605,656--676; `sciml_operator_study.py:348--350,419--422`.

Der Treiber misst einen Aufruf auf dem gesamten Testbatch und teilt die Dauer durch dessen Feldzahl. Das gilt **sowohl fuer die klassische Referenz als auch fuer die Netzmodelle**. Ein frueherer Verdacht einer unterschiedlichen klassischen Einzelmessung und neuronalen Batchmessung ist daher ausdruecklich zurueckzunehmen.

Die verbleibende Kritik ist enger: Ein so bestimmter Mittelwert misst amortisierten Durchsatz unter dem konkreten Batchmuster. Er belegt weder Einzelanfragelatenz noch eine harte Echtzeitgrenze. Der relevante Code enthaelt fuer diese Messstelle auch keine Wiederholung mit Median oder ausgewiesenen Warm-up-Ausschluss. Die nachfolgenden Break-even-Zahlen gelten daher nur unter einem entsprechend gleichen Auslastungs- und Batchmuster.

**Korrektur:** Batchgroesse und Messstatistik direkt an Tabelle und Achse nennen, `Zeit je Feld im Batch` schreiben und bei Aussagen ueber einzelne Onlineanfragen eine separate Batch-1-Messung mit Wiederholungen verwenden. Die gemessenen Relationen duerfen als Ergebnisse des konkreten Versuchs stehenbleiben.

### B3A-09 -- P2: "Genau deshalb" ist durch den Gitterversuch nicht nachgewiesen

**Fundstellen:** ch30 main:222,365 / v12:391,534; `sciml_operator_study.py:325--341`.

Die Rechnung, dass ein unskalierter Laplace-Pixelstencil auf `x^(2)+y^(2)` den Wert `4h^(2)` statt `4` liefert, ist richtig. Dass **genau dieser Mechanismus** den beobachteten Fehleranstieg von `LocalNO2d` verursacht, ist damit nicht bewiesen. Das grobe Testensemble entsteht aus Seed 42201 und dem Holdoutsplit; fuer das feinere Gitter werden 24 neue Felder mit Seed 42299 erzeugt. Somit aendern sich Gitter und Stichprobe gleichzeitig. Auch das konkrete gelernte 3*3-Filter ist nicht notwendig ein Laplace-Stencil.

**Korrektur:** Den Stencil als moeglichen Mechanismus bzw. Risiko darstellen. Fuer eine kausale Zuordnung dieselben kontinuierlichen Anfangsfelder auf beiden Gittern auswerten, klassische Resampling-/Interpolationskontrollen hinzufuegen und den lokalen Zweig gezielt ablatieren oder skaliert vergleichen. Die bereits vorhandene Beschraenkung auf ein Indiz bei glatten Feldern ist gut, sollte aber auch die Ursache nicht staerker formulieren.

### B3A-10 -- P2: Familienvergleich und klassische Referenz benoetigen eine engere Bezeichnung

**Fundstellen:** ch30 main:17,365--367,517,535,548 / v12:19,534--536,686,704,717; `sciml_operator_study.py:126--155,325--341,515--575`.

Die Einleitung verspricht den systematischen Vergleich saemtlicher zehn Klassen auf identischen Benchmarkdaten. Der Treiber unterscheidet jedoch einen Gittervergleich und einen gesonderten Punktwolkentest fuer FNOGNO/GINO mit anderem Stichprobenumfang und anderer Feldkonstruktion. Die zusaetzlichen Transformationskerne stammen wiederum aus Vorstudien. Diese Ergebnisse lassen sich sinnvoll nebeneinander dokumentieren, bilden aber keine einzige kontrollierte Rangliste aller Architekturen.

Ebenso ist `Strang-FD` im untersuchten aktuellen Gittertreiber kein Finite-Differenzen-Laplaceoperator: Der Code propagiert DST-I-Moden mit den kontinuierlichen Eigenwerten `pi^(2)(m^(2)+n^(2))`. Ein FD-Eigenwert waere gitterabhaengig und enthielte Sinusfaktoren. Der Text nennt den Loeser an anderer Stelle selbst spektral. Der Name ist deshalb fuer den tatsaechlichen Algorithmus irrefuehrend.

Die Schlussfolgerung, klassische und modale Verfahren gewaennen auf kleinen und mittleren Gittern "meist" auch in Gesamtkosten, geht ueber diese wenigen kleinen, glatten und ueberwiegend strukturbekannten Beispiele hinaus. Die positiven Resultate rechtfertigen Aussagen ueber die geprueften Konfigurationen, keine allgemeine Familienordnung. Entsprechend ist auch die kategorische Aussage in Loesung III.8.4, reine Lernoperatoren scheiterten bei zwoelf Trainingsbeispielen zwingend, durch ein Datenbudget allein nicht begruendet.

**Korrektur:** Versuchsmengen, Datenverteilungen, Lernbudgets und Literatur-/Prototypstatus getrennt auffuehren; Referenz als spektrales DST-I-Strang-Verfahren bezeichnen. Aussagen auf die gemessenen Konfigurationen begrenzen. Der v12-Atlas tut dies in seiner Einleitung bereits vorbildlicher: Die 20 Karten werden explizit nicht als 20 gleichwertig implementierte oder am Dortmunder Zylinder trainierte Verfahren verkauft.

### B3A-11 -- P2: OOD-Fehler und OOD-Mischgewicht gehoeren nicht zur selben Probe

**Fundstellen:** ch31 main:162,167,274 / v12:164,169,276; `sciml_operator_study.py:340--342,424,455--465`.

Der HF-Fehler wird auf `x_ood_hf` berechnet. Das berichtete OOD-Mischgewicht und die Zahl der Fallbackauswertungen entstehen dagegen auf `x_ood_amp = 2.5*x_ood_hf`. Es wird also zusaetzlich die Amplitude veraendert. Die Begleitinterpretation verbindet die Werte so, als sei die geringere Gewichtung der Schutz fuer genau denselben HF-Test. Zudem hat dieses OOD-Ensemble **24 Felder**, waehrend der Text `22 von 23` schreibt; nur das In-Distribution-Testset hat 23 Felder.

**Korrektur:** Die zweite Probe als `HF + Amplitudenfaktor 2,5` kennzeichnen und `22/24` angeben. Fuer einen direkten Schutz-/Fehlernachweis Feldfehler, Gewicht und Rueckfallquote auf derselben Probe protokollieren. Aus dem Quellcode laesst sich der Unterschied ohne erneutes Training eindeutig ableiten.

## 4. Modellreduktion und Zustandsschaetzung

### B3A-12 -- P2: Fuer stabilisierende LQR-Regelung genuegt Stabilisierbarkeit

**Fundstellen:** ch32 main:142 / v12:144; zum bereits richtigen Gegenstueck ch33 main:60 / v12:62; `solvers/control/mpc.py:70--87` und `estimators.py:117--175`.

Vollstaendige Steuerbarkeit wird als notwendige LQR-Voraussetzung bezeichnet. Sie ist fuer beliebige Polvorgabe noetig, fuer eine stabilisierende LQR-Loesung aber staerker als erforderlich. Unter den ueblichen Gewichtsvoraussetzungen genuegen Stabilisierbarkeit und Detektierbarkeit des gewichteten Zustandspaars.

**Ausgefuehrte Gegenprobe:** `A=diag(0.5,0.8)`, `B=(1,0)^(T)`, `Q=I`, `R=1`. Die Steuerbarkeitsmatrix hat Rang 1. Der zweite, nicht steuerbare Modus ist bereits stabil. Das eigene `dlqr` liefert `K=(0.2655644371,0)` und geschlossene Eigenwerte `0.2344355629` und `0.8`; die Riccati-Residual- und Stabilitaetspruefung bestehen.

**Korrektur:** "hinreichende, fuer beliebige Polvorgabe notwendige Voraussetzung" schreiben und fuer LQR auf die bereits korrekt formulierten Bedingungen in III.11 verweisen.

### B3A-13 -- P2: Die Software berechnet PBH, entscheidet aber ausschliesslich nach der Kalman-Matrix

**Fundstellen:** ch32 main:125--129,289,358 / v12:127--131,291,360; `estimators.py:76--113,291--293`; `mpc.py:609--613`.

Der Text motiviert ausdruecklich PBH als Alternative zur schlecht konditionierten Matrix `[C;CA;...]`. `observability_diagnostics` berechnet beide Kennzahlen, setzt `is_observable` aber ausschliesslich auf `rank(observability_matrix)==n`. Dieses Flag entscheidet anschliessend auch darueber, ob Beobachter- und Offset-free-Konstruktion zugelassen werden.

**Ausgefuehrte Gegenprobe:** Fuer 18 Zustaende sei `A` die obere Verschiebungsmatrix mit Eintraegen 0,1 auf der ersten Nebendiagonale, `C=e_(1)^(T)`. Alle Eigenwerte sind null. Die PBH-Matrix hat orthogonale Spalten mit Singulaerwerten 1 und 0,1; ihr Minimum ist robust 0,1. Die Kalman-Matrix hat dagegen Diagonalwerte `1,10^(-1),...,10^(-17)`. Die verwendete Toleranz ergibt Rang 15 und `is_observable=False`, obwohl das Paar exakt beobachtbar ist und die gerade empfohlene PBH-Probe robust besteht.

**Korrektur:** Einheitenbewusste, explizit tolerierte PBH- oder Schur/Staircase-Entscheidung verwenden und die Kalman-Matrix als separate Konditionsdiagnose behalten. Widersprueche sollten sichtbar werden, statt ein vermeintlich einheitliches Bool-Ergebnis zu liefern. Die kleine gedruckte Ackermann-Gegenkontrolle liefert korrekt `L=(0.9,0.24)^(T)` und Pole 0,4/0,5.

### B3A-14 -- P2: Dokumentierte PSD-Pruefung im KF/EKF fehlt

**Fundstellen:** ch32 main:187,290,357 / v12:189,292,359; `estimators.py:25--32,387--404,412--428,462--473,496--515`.

Der Algorithmus verspricht nach der Joseph-Aktualisierung eine explizite Pruefung auf positive Semidefinitheit. Die Implementierung symmetrisiert lediglich. Bereits `Q`, `R` und `P0` werden nur auf quadratische Form und endliche Eintraege geprueft, nicht auf Symmetrie, PSD beziehungsweise positive Definitheit. Bei EKF fehlen zusaetzlich mehrere Dimensionsabgleiche.

**Ausgefuehrter Vertragsnachweis:** Skalar `A=C=1`, `P0=1`, `Q=-2`, `R=2`. Sowohl KF als auch EKF akzeptieren das ungueltige `Q`; nach einem Schritt ist die zurueckgegebene Kovarianz `-2`. Das ist ausdruecklich ein Test der versprochenen Eingangs-/Kovarianzvalidierung, **kein** Gegenbeispiel zur Kalman-Theorie unter ihren gueltigen PSD-Voraussetzungen. Mit gueltigen Daten stimmen die zwei gedruckten Kalman-Schritte bis zur angegebenen Rundung.

**Korrektur:** Eingangskovarianzen pruefen und zulaessige Rundungstoleranzen dokumentieren; danach die behauptete Laufzeitkontrolle umsetzen oder die Beschreibung auf die tatsaechlich ausgefuehrte Symmetrisierung begrenzen. Fuer die hergeleiteten Standardformeln sollte die wechselseitige Unkorreliertheit von Prozess- und Messrauschen ausdruecklich genannt werden: "gemeinsam gausssch und weiss" spezifiziert allein noch nicht alle Kreuzkovarianzen.

### B3A-15 -- P2: Singulaerwertabfall und Rangfehler haben unterschiedliche Exponenten

**Fundstellen:** ch32 main:342 / v12:344.

Die Aussage ueber wandernde scharfe Fronten nennt ein Singulaerwertspektrum `sigma_k~k^(-1)/^(2)`. Ein elementares, genau loesbares Gegenbeispiel ist die Snapshotfamilie `X(x,t)=1_{x<t}` auf `[0,1]^(2)`, also die Front einer reinen Translation. Der zugehoerige Volterraoperator besitzt

\[
\sigma_k=\frac{1}{\pi(k-1/2)}\sim k^{-1}.
\]

Dies folgt aus dem Eigenproblem des Kerns `min(s,t)`: Die Randbedingungen des zweiten Ableitungsproblems liefern halbzahlig verschobene Sinusmoden und Eigenwerte `1/[pi^(2)(k-1/2)^(2)]`. Erst die **Wurzel der quadratischen Restsumme** verhaelt sich wie `1/(pisqrtr)`. Der Text verwechselt also das Spektrum mit dem optimalen Rang-r-Fehler bzw. verwandten Breitenargumenten.

Eine unabhaengige 128*128-Snapshot-SVD bestaetigt die ersten sechs kontinuierlichen Singulaerwerte mit unter 0,6 % Abweichung. Die allgemeine qualitative Folgerung -- lineare POD benoetigt bei Transport mehr Moden als bei stark glaettender Diffusion -- bleibt richtig.

**Korrektur:** Fuer dieses klassische Frontbeispiel `sigma_k~k^(-1)` und `E_r~r^(-1)/^(2)` getrennt angeben; fuer andere Frontfamilien die jeweilige Norm, Parametermenge und Voraussetzungen nennen.

## 5. MPC, Nebenbedingungen und Rueckfall

### B3A-16 -- P2: Kleine Iterationsaenderung wird mit geloestem QP verwechselt

**Fundstellen:** ch33 main:91--101,249 / v12:93--103,251; `mpc.py:212--218,484--535`.

Der beschraenkte FISTA-Zweig beendet die Optimierung, sobald die Aenderung der Steuerfolge relativ klein ist. Bei kleiner Schrittweite `1/L` kann die Aenderung jedoch schon im ersten Schritt klein sein, obwohl der Gradient weit von null liegt. `MPCSolution` hat keinen Konvergenz-/Infeasibilitaetsstatus; der Aufrufer erhaelt das Ergebnis als optimale Folge.

**Ausgefuehrtes gueltiges konvexes Beispiel:** `N=1`, `A=B=I_(2)`, Terminalgewicht `I_(2)`, Eingangsgewicht `diag(1,10^(8))`, `x0=(-1,0)`, Grenzen `[-1,1]`. Daraus folgen `H=diag(2,100000001)` und `g=(-1,0)`. Das eindeutige zulaessige Optimum ist `(0.5,0)`. Der Standardabbruch liefert nach **einer** Iteration `(9.9999999e-9,0)`, bei Gradient `~=(-0.99999998,0)`. Der reduzierte Zielfunktionswert ist etwa `-1e-8` statt `-0.25`.

**Korrektur:** Skalierten projizierten Gradienten oder KKT-Residual pruefen, Konvergenzstatus/Feasibilitaet im Ergebnis zurueckgeben und den Regler auf nicht konvergierte Loesungen reagieren lassen. Kleine Stellwertaenderung allein ist kein geeignetes Optimalitaetszertifikat. Die Positivkontrolle mit den exakt gedruckten QP-Gewichten liefert dagegen korrekt `(1,85/81)`; damit wird der Befund vom funktionierenden Handbeispiel abgegrenzt.

### B3A-17 -- P2: Unzulaessige harte Beschraenkungen werden still gelockert

**Fundstellen:** ch33 main:143,153,249 / v12:145,155,251; `mpc.py:110--208`, insbesondere 125--126 und 205--206.

Wenn sich Box- und Ratenintervall nicht schneiden, ersetzt `_project_box_and_rate` das unloesbare Intervall durch die reine Box. Es wird keine Infeasibilitaet gemeldet. Dies betrifft sowohl den ersten Schritt als auch den abschliessenden sequentiellen Reparaturdurchlauf.

**Ausgefuehrte Gegenprobe:** `u_prev=0`, zwei Schritte, `0<=u<=1`, `0.6<=Deltau<=1`. Die Einzelintervalle sind ordentlich definiert, aber der Horizont ist unloesbar: Der zweite Wert muesste mindestens 1,2 sein. Der Projektor liefert `(0.6,1.0)` zurueck; die zweite Differenz ist 0,4 und verletzt die angeblich harte Untergrenze.

**Korrektur:** Unloesbarkeit explizit feststellen und melden; eine bewusste Relaxation braucht eigene Slackvariablen, Prioritaeten und Ergebniskennzeichnung. Die symmetrischen C13-Standardraten aus den abgedruckten Laeufen sind von diesem konkreten Gegenbeispiel nicht betroffen. Es betrifft den weiter gefassten oeffentlichen Vertrag von `MPCConstraints` und Projektor.

### B3A-18 -- P2: Zielberechnung entspricht nicht dem beschriebenen beschraenkten Newton-Verfahren

**Fundstellen:** ch33 main:131,248 / v12:133,250; `mpc.py:647--662`; `crane_c13.py:232--245`.

Der Algorithmus behauptet, das stationaere Zielsystem bei aktiven Eingangs- oder Ausgangsschranken mit einem semiglatten Newton-Verfahren zu loesen. Die generische Implementierung verwendet stattdessen `lstsq`, die C13-Variante `solve`; anschliessend wird nur der Eingangsanteil geclippt. Der Zustand wird dabei nicht neu bestimmt. Das tatsaechlich vorhandene semiglatte Newton-Verfahren gehoert zum **Trajektorien-QP ohne harte Stellgrenzen mit weichen Ausgangsgrenzen**, nicht zur Zielberechnung.

**Ausgefuehrte Gegenprobe:** `A=0.5`, `B=Bd=C=1`, Sollausgang 10, geschaetzte Stoerung 0, Stellgrenze 1. Der Code gibt `x_ss~=10`, `u_ss=1` zurueck. Die stationaere Gleichung hat Residuum `(1-A)x_ss-Bu_ss~=4`. Der maximal erreichbare positive stationaere Zustand ist 2. Das zurueckgegebene Paar ist somit kein Gleichgewicht.

**Korrektur:** Unzulaessiges Ziel zurueckweisen oder ein eigenes beschraenktes Target-QP mit ausdruecklich definierten Prioritaeten/Slackvariablen loesen; anschliessend Residual und Feasibilitaet des Zielpaars pruefen. Im Text die beiden Optimierungsprobleme sauber trennen. Der Satz in main:120--127 setzt korrekt eine zulaessige innere Zielloesung voraus; er wird durch das Gegenbeispiel ausserhalb dieser Voraussetzungen nicht widerlegt.

### B3A-19 -- P2: C13-Schutzlogik reagiert nicht auf NaN-Vorhersagen

**Fundstellen:** ch33 main:143--153,247 / v12:145--155,249; `crane_c13.py:409,530--558`; `mpc.py:766--794,897--915`.

Der generische `NeuralOperatorMPC` enthaelt fuer einen vorhandenen internen Fallback bereits eine Pruefung auf nicht-finiten Praediktionsfehler. Der C13-Aufbau uebergibt aber absichtlich `fallback_controller=None` und verwaltet den physikalischen Fallback im aeusseren Simulationswrapper. Dieser prueft ausschliesslich `surrogate_error > residual_threshold`. Bei NaN ist die Bedingung falsch.

**Ausgefuehrte Gegenprobe:** Ein regulaer gebauter C13-Surrogatregler mit vorhandenem Offset-free-Fallback erhaelt nur im Arbeitsspeicher eine Rolloutfunktion, die einen korrekt geformten, vollstaendig mit NaN gefuellten Vorhersagetensor liefert. Nach drei Abtasttakten betraegt die Fallbackzahl null; die gespeicherte Vorhersage ist weiterhin nicht-finit. Die Optimierung behaelt den alten endlichen Stellwert bei, sodass der Fehler nicht automatisch ueber einen NaN-Stellwert sichtbar wird.

**Korrektur:** Ergebnis, Rollout, Kosten, Gradient und Praediktionsfehler auf Finitheit pruefen; bei ungueltiger Prognose noch im aktuellen Takt den synchronisierten Fallback auswaehlen. Den gemeinsamen Guard zentralisieren, damit Wrapper und generischer Pfad nicht unterschiedliche Faelle behandeln. Der normale gedruckte Mismatch-Lauf mit 217 Rueckfaellen ist erfolgreich; er deckt den hier geprueften Fehlerpfad nicht ab.

## 6. Offene Fragen, Uebungen und Verstaendlichkeit

### B3A-20 -- P2: Die offene Forschungsfrage ist zu allgemein formuliert

**Fundstellen:** ch34 main:217 / v12:219.

Aus OOD-Fehlern und dem Verlust konformer Abdeckung wird geschlossen, a-posteriori-Fehlerschranken ohne Austauschbarkeitsannahme blieben fuer nichtlineare Zeit-PDE offen. Das vermischt statistische Abdeckung mit deterministischen Residual-/Stabilitaetsabschaetzungen. Fuer zahlreiche nichtlineare PDE existieren solche Schranken; auch [Mishra und Molinaro](https://arxiv.org/abs/2006.16144) entwickeln Fehlergrenzen fuer neuronale Approximationen anhand der PDE-Stabilitaet.

Eine elementare eigene Gegenrechnung genuegt bereits: Sei `u_t-Deltau+u^(3)=0` mit homogenen Dirichlet-Raendern, und sei eine hinreichend regulaere Approximation `v` mit denselben Randbedingungen gegeben. Fuer `r=v_t-Deltav+v^(3)` und `e=v-u` gilt

\[
\frac12\frac{d}{dt}\|e\|_2^2+\|\nabla e\|_2^2+
\int_\Omega(v^3-u^3)(v-u)=\langle r,e\rangle.
\]

Wegen der Monotonie der Kubikfunktion ist der Integralterm nichtnegativ. Damit folgt nach der ueblichen Regularisierung bei `||e||=0`

\[
\|e(T)\|_2\le\|e(0)\|_2+\int_0^T\|r(t)\|_2\,dt.
\]

Die Abschaetzung ist deterministisch und benoetigt keine Austauschbarkeit. Ihre numerisch zertifizierte Auswertung, Schaerfe und Kosten sind eigene Fragen.

**Korrektur:** Die tatsaechlich offene Frage auf kostenguenstige, scharfe und praktisch auswertbare Langzeitgarantien fuer die konkret betrachteten nichtlinearen, gegebenenfalls turbulenten Operatorfamilien begrenzen. Den grundlegenden Unterschied zwischen distributioneller Abdeckung, deterministischer Residualschranke und empirischem OOD-Monitor ausdruecklich erklaeren.

### B3A-21 -- P2: Musterloesung III.11.4 verspricht trotz nicht abgebildeter Stoerung Offsetfreiheit

**Fundstellen:** ch33 main:372--375 / v12:374--377; Loesungen:245--247 in beiden Staenden.

Die Aufgabe gibt keine Zahl von Thermistoren vor. Die Loesung fuehrt zwei Sensoren und daraus `n_d<=2` ein, ohne dies als eigene Annahme auszuweisen. Schwerer wiegt der abschliessende Satz: Selbst wenn die reale Stoerung im abgeschnittenen orthogonalen Komplement liegt und falsch abgebildet wird, zwinge der Regler die gemessenen Thermistoren auf den Sollwert. Das folgt weder aus POD noch aus der blossen Verwendung eines Offset-free-MPC.

Die in III.11 korrekt genannten Voraussetzungen muessen weiter gelten: Der stationaere Effekt auf die geregelten Groessen muss durch das erweiterte Modell darstellbar sein, das Paar ausreichend beobachtbar bzw. detektierbar, das Ziel zulaessig und der geschlossene Kreis stabil. Eine nicht repraesentierte raeumliche Stoerung kann auch die Sensorregelung verzerren. Umgekehrt bedeutet exakte Sensorregelung allein keine Garantie fuer unbeobachtete Hotspots.

**Korrektur:** Mit allgemeiner Sensorzahl `p` formulieren oder zwei Sensoren ausdruecklich annehmen. Den letzten Satz bedingen: "Selbst wenn die gemessenen Temperaturen unter den Offset-free-Voraussetzungen ihren Sollwert erreichen, koennen entfernte ungemessene Knoten verfehlt werden." Damit bleibt die didaktisch wichtige Unterscheidung zwischen beobachteten und unbeobachteten Temperaturen erhalten.

### B3A-22 -- P3: C18-Beispiel und tatsaechlich eingesetztes Training besser zuordnen

**Fundstellen:** ch29 main:296,302--323 / v12:298,304--325; `models/_c18_recurrent.py:12--131`; `models/c18_nonlinear_identification.py`.

Das konkrete Listing verlangt laut Text NumPy und Torch, laeuft aber ohne Torch. Die C18-Identifikation verwendet im Kern Standardbibliothekscode; NumPy wird fuer die anschliessend importierte Splitdiagnostik benoetigt. Das rekurrente Netz wird mittels vorwaerts fortgepflanzter Parametersensitivitaeten und gedaempftem Gauss--Newton trainiert. BPTT ist ein anderer, grundsaetzlich passender Trainingsweg, wird aber durch die direkte Nachbarschaft des Algorithmus zum Listing als dessen Umsetzung nahegelegt.

**Korrektur:** Allgemeine Methodenbeschreibung und konkreten C18-Pfad unterscheiden: "Hier: vollstaendiger Output-Feedback-Rollout, Vorwaertssensitivitaeten, gedaempftes Gauss--Newton; andere Netze: autodifferenziertes BPTT." Die eigene zentrale Differenzenpruefung bestaetigt die implementierten Sensitivitaeten mit maximal `2.50e-11` Abweichung. Der Torch-Hinweis gehoert zu den anschliessenden Operatorbeispielen.

Die 50-Epochen-Ausfuehrung liefert fuer die parallele ANN `0.93735`; die staerker trainierte Tabellenkonfiguration hat einen anderen Wert. Das ist kein nachgewiesener Rechenfehler, sollte aber durch die jeweilige Epocheneinstellung direkt nachvollziehbar sein. Die C18-Provenienz wird im Text und in der Ausgabe korrekt als Digitalisierung der offiziellen Grafik und nicht als wiedergefundener Originaldatensatz ausgewiesen.

### Weitere konkrete redaktionelle Praezisierungen

- **Loesung III.7.4, Zeile 71:** Die Aufgabe sagt nicht, dass Teacher Forcing verwendet wurde. Dies als zusaetzlichen moeglichen Fehlerfall kennzeichnen. Die sichere erste Ursache ist das Mischen ueberlappender Fenster; als zweite lassen sich fehlende unabhaengige Messfahrten bzw. fehlende Pruefung der nichtstationaeren Verteilung diskutieren.
- **Loesung III.8.4, Zeile 118:** Fuer ein raeumliches Ausgabefeld heisst die relevante Rotationspruefung gewoehnlich **Aequivarianz**, also `G(Ra)=R G(a)`, nicht Invarianz `G(Ra)=G(a)`. Ob die physikalische Aufgabe rotationssymmetrisch ist, haengt auch von Geometrie, Koeffizienten und Forcing ab. Der lokale SFNO-Prototyp wird im Haupttext bereits zutreffend als nicht rotationsaequivariant eingeordnet.
- **Loesung III.9.4, Zeile 157:** Eine affine Lagrange-Projektion erzwingt allein keine Positivitaet. Das Massenbeispiel `v=(-1,2)`, `A=(1,1)`, `d=1` bleibt unter der affinen Projektion unveraendert und negativ. Fuer nichtnegative Konzentrationen braucht die vorgeschlagene Massen-/Positivitaetsprojektion zusaetzliche Ungleichungen bzw. eine entsprechend definierte konvexe Menge. Die Loesung nennt diese Moeglichkeit, sollte sie aber nicht mit der linearen Gleichheitsprojektion identifizieren.
- **Loesung III.12.3, Zeile 286:** `OMP_NUM_THREADS=1` beschraenkt die Threadzahl; es setzt keine CPU-Affinitaet. "Thread-Pinning" entsprechend aendern oder konkrete Affinitaetseinstellungen nennen. Commit, Seed und SHA-256 sind Provenienz-/Integritaetsmerkmale, keine digitale Signatur.
- **Einleitungen und Schlussfolgerungen:** Formulierungen wie "saemtliche", "lueckenlos", "fehlergesichert", "haushoch" und "meist" sollten jeweils zum tatsaechlich nachgewiesenen Umfang passen. Sie erschweren hier vor allem die Trennung von Lehrmodell, Prototyp, gemessenem Einzelfall und Literaturmethode. Die neuen v12-Einstiege und der Statussatz am Anfang des Bildatlas helfen; fuer jeden Operator sollte diese Trennung konsequent bis zu Tabelle und Bildunterschrift fortgefuehrt werden.

## 7. Aufgaben- und Handrechnungspruefung

Alle 24 Aufgaben wurden mit ihrer Loesung verglichen. `exercise_checks.csv` enthaelt pro Aufgabe die exakten main-/v12-Quellzeilen, Loesungszeilen, Pruefart, Ergebnis und gegebenenfalls Befundzuordnung. Die ueberwiegend numerischen Aufgaben wurden unabhaengig nachgerechnet; konzeptionelle Aufgaben sind als analytisch/redaktionell geprueft gekennzeichnet.

| Kapitel | Wesentliche unabhaengige Kontrolle | Ergebnis |
|---|---|---|
| III.7 | ARX-Normalmatrix und Loesung `161/173`, `923/1730`; Rolloutgrenzen `0.04942354`, `0.2`, `1.02443583`; Break-even 5000 | Zahlen korrekt; Aufgabe 4 enthaelt unbelegte Teacher-Forcing-Annahme in der Loesung |
| III.8 | 65 536 versus 4 416 Spektralparameter; Dreiecksabbruch 4.7944 %; `S12=0.221545325` versus `E12=0.222055181` | Numerik korrekt; Aequivarianzterminus und pauschale Kleindatenaussage in Loesung 4 praezisieren |
| III.9 | Konformraenge 9/8 und Intervall `[2.29,2.71]`; Wellenrotation `-0.809017` versus Reset `+0.669346`; duale Korrektur exakt 1 | Rechnungen korrekt; Schutzentwurf in Loesung 4 von tatsaechlich vorhandenem Code und positiver Projektion abgrenzen |
| III.10 | POD-Energie 110.0425, Rang-2-Fehler 1.02102889; Galerkin `Ar=-1`; Riccati `P-=0.173160056`, `K=0.519750351`; PBH-Zeilenrangbeweis `n_d<=p` | Alle vier Loesungen fachlich korrekt |
| III.11 | Windgleichgewicht; QP-Optimum `(0.5,-35/162)` mit gueltigem KKT-Vorzeichen; Lastpositionsverschiebung `200/981` | Aufgaben 1--3 korrekt; Loesung 4 benoetigt Voraussetzungen gemaess B3A-21 |
| III.12 | Kostencrossover `p>2/3`, beide Leistungsprofile; Break-even 40 und kein FNO-Break-even | Rechnungen korrekt; Methodenwahl als konditionale Planung, Thread-/Signaturterminologie praezisieren |

Die Handbeispiele wurden ebenfalls kontrolliert: die DFT-Vierpunktrechnung, der exponentielle Zweifeld-Propagator, die lineare duale Residualidentitaet, die Ackermann-Auslegung, beide Joseph-Kalman-Schritte und das vollstaendige Zwei-Schritt-QP samt aktivem KKT-Multiplikator. Insbesondere das QP-Beispiel erklaert fachlich korrekt, weshalb einfaches Clipping des unbeschraenkten Optimums falsch ist. Genau diese Einsicht sollte auch bei der stationaeren Zielwertberechnung angewandt werden.

Die diskrete Riccati-Gleichung in III.10.3 verwendet eine Praediktionskovarianz; die Zahlen sind dazu konsistent. Die Sinuskoeffizientenenergie in III.8.2 ist `2/3`, waehrend die ungewichtete raeumliche `L^(2)`-Energie wegen `integralsin^(2)=1/2` entsprechend `1/3` betraegt. Der relative Fehler ist unveraendert. Die Loesung bezeichnet ausdruecklich die Energie in den Koeffizienten; deshalb wurde dies nicht als Fehler gewertet.

## 8. Tatsaechliche Ausfuehrung und Coverage

### Originale Python-Bloecke

| Kapitel | main / v12 Zeilen | Ergebnis je Head | Wichtige Ausgabe |
|---|---|---|---|
| III.7 | 305--323 / 307--325 | PASS, exit 0 | ARX 0.93299; Parallel-ANN 0.93735; dynamische ANN frei 0.92642, ein Schritt 0.99890 |
| III.8 | 446--472 / 615--641 | optionales Torch fehlt, exit 1 | `ModuleNotFoundError: No module named 'torch'` |
| III.9 | 237--262 / 239--264 | optionales Torch fehlt, exit 1 | gleicher Importabbruch |
| III.10 | 296--329 / 298--331 | PASS, exit 0 | POD Rang 4, Energie 0.999643; beobachtbar, PBH-Minimum 0.0708 |
| III.11 | 255--284 / 257--286 | PASS, exit 0 | Standardoffset 0.4954 m; Offset-free 0.0020 m; `d_hat=-39.78 N`; 217 Rueckfaelle |
| III.12 | 123--133 / 125--135 | COMMENT_ONLY, exit 0 | ausschliesslich Kommentare, keine ausgefuehrte Studienpipeline |

Pro Head wurden sechs Originalbloecke behandelt, davon drei fachlich ausgefuehrt, zwei wegen optionaler Abhaengigkeit blockiert und ein Kommentarblock als solcher erkannt. Alle zwoelf Bloecke sind syntaktisch gueltig. Rohstdout, stderr, Exitcode, Zeit, Quellspanne und Codehash stehen in `runs/{main,v12}/listing_runs.json`.

### Gezielte Gegenproben und Mini-Labore

`targeted_checks.py` enthaelt **19 begrenzte Pruefgruppen**, je Head alle bestanden. Darin bedeutet PASS, dass ein ausdruecklich formulierter Gegenbefund oder eine Positivkontrolle reproduziert wurde. Es sind **keine 19 bestandenen Produktkorrektheitstests**. Die Datei enthaelt tatsaechliche Aufrufe der NumPy-Kernimplementierungen sowie getrennt markierte analytische/NumPy-Zeugen fuer die nicht ausfuehrbaren Torch-Pfade. Jede Gruppe protokolliert ihre konkreten Werte.

ME15--18 wurden vor Ausfuehrung vollstaendig gelesen und jeweils auf beiden Heads ausserhalb des Repositorys gestartet. Alle acht Programmlaeufe endeten mit exit 0 und Status PASS. Ihre insgesamt 22 Selbstpruefungen je Head betreffen elementaren FNO-Transfer, POD/Eckart--Young/Galerkin, Kalman-Schaetzung und exakt geloestes kleines MPC. ME16 erreicht beim Rang-3-ROM etwa `1.22e-15` Abweichung zum Vollmodell; ME18 bestaetigt das gedruckte QP-Optimum und einen beschraenkten 20-Schritt-Regelkreis. Diese kleinen positiven Kontrollen sind keine Trainingsstudie und keine allgemeine Stabilitaetsgarantie.

### Vollstaendig gelesene Kernimplementierungen

Unter `argesim_benchmarks/` wurden vollstaendig gelesen: `solvers/sciml/operators.py` (1187 Zeilen), `solvers/sciml/diagnostics.py` (350), `models/c18_nonlinear_identification.py` (761), `models/_c18_recurrent.py` (131), `solvers/control/estimators.py` (522), `solvers/control/rom.py` (319), `solvers/control/mpc.py` (916), `solvers/control/crane_c13.py` (605), `experiments/sciml_operator_study.py` (775) und `experiments/mpc_crane_study.py` (266). Zu den vier Mini-Laboren wurden die vollstaendigen `run.py`-Dateien gelesen. Das Quellmanifest erlaubt die eindeutige Zuordnung zu beiden Heads.

Nicht vollstaendig neu geprueft oder ausgefuehrt wurden die grossen Legacy-Trainingslabore fuer C18-FNO, Modaloperatoren, Kavitaet und alternative Transformationskerne. Deren zitierte historische Laufzeiten, Trainingsergebnisse und Skalierungsstudien wurden daher nicht als unabhaengig reproduziert bezeichnet. Die vollstaendige visuelle Abnahme aller Figuren sowie der Anhang-D-Literatur-/Kernelabgleich folgen im separaten Reviewabschnitt. Es fand kein Torch-Download, kein grosses Training, kein vollstaendiger CFD-Lauf und kein PDF-Build statt.

## 9. Empfohlene Bearbeitungsreihenfolge

Zuerst sollte der Text wahrheitsgetreu an den aktuellen Funktionsumfang von Hybrid, Schaetzer und MPC angepasst werden. Parallel sind fuer die ausfuehrbaren Kernfehler die hier vorhandenen kleinen Reproduktionen als Ausgangspunkt fuer Korrekturen geeignet: NaN-Guard, QP-Optimalitaetsstatus, Infeasibilitaet des Projektors, konsistente stationaere Zielberechnung und konsistentes PBH-Urteil. Danach lassen sich die mathematischen Darstellungen zu FNO-Diskretisierung, Randbedingungen, Frontspektrum und deterministischen PDE-Schranken korrigieren.

Die experimentellen Zahlen sollten anschliessend jeweils mit Datensatz, Aufloesung, Batchgroesse, Lernbudget und Modellstatus verbunden werden. Der Leser kann dann nachvollziehen, was die Untersuchung tatsaechlich zeigt, welche Merkmale einer publizierten Methode im lokalen Prototyp erhalten bleiben und welche Aussagen erst ein weiterer Versuch belegen muesste. Die vorhandenen korrekt ausgefuehrten Handbeispiele und kleinen Labore bieten dafuer eine gute Grundlage.

## Quellenregister fuer den Detailteil III.7--III.12

Die angegebenen Zeilen im Detailteil sind ueber diese festgeschriebenen Dateien direkt ueberpruefbar. Die Zeilenverschiebungen zwischen main und v12 sind dort ausdruecklich dokumentiert.

| Datei | main | v12 |
|---|---|---|
| `argesim_benchmarks/experiments/mpc_crane_study.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/experiments/mpc_crane_study.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/experiments/mpc_crane_study.py) |
| `argesim_benchmarks/experiments/sciml_operator_study.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/experiments/sciml_operator_study.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/experiments/sciml_operator_study.py) |
| `argesim_benchmarks/models/_c18_recurrent.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/_c18_recurrent.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/models/_c18_recurrent.py) |
| `argesim_benchmarks/models/c18_nonlinear_identification.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/c18_nonlinear_identification.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/models/c18_nonlinear_identification.py) |
| `argesim_benchmarks/solvers/control/crane_c13.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/control/crane_c13.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/control/crane_c13.py) |
| `argesim_benchmarks/solvers/control/estimators.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/control/estimators.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/control/estimators.py) |
| `argesim_benchmarks/solvers/control/mpc.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/control/mpc.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/control/mpc.py) |
| `argesim_benchmarks/solvers/control/rom.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/control/rom.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/control/rom.py) |
| `argesim_benchmarks/solvers/sciml/diagnostics.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/sciml/diagnostics.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/sciml/diagnostics.py) |
| `argesim_benchmarks/solvers/sciml/operators.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/sciml/operators.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/sciml/operators.py) |
| `book/canonical/appendices/appE_band3_loesungen.tex` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band3_loesungen.tex) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band3_loesungen.tex) |
| `book/canonical/band3/ch29_sciml_grundlagen_c18.tex` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch29_sciml_grundlagen_c18.tex) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch29_sciml_grundlagen_c18.tex) |
| `book/canonical/band3/ch30_neural_operators.tex` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch30_neural_operators.tex) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch30_neural_operators.tex) |
| `book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex) |
| `book/canonical/band3/ch32_modellreduktion_zustandsschaetzung.tex` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch32_modellreduktion_zustandsschaetzung.tex) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch32_modellreduktion_zustandsschaetzung.tex) |
| `book/canonical/band3/ch33_mpc_kranregelung_c13.tex` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch33_mpc_kranregelung_c13.tex) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch33_mpc_kranregelung_c13.tex) |
| `book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex) |
| `docs/quality/grand_revision/traceability/data/m4_mpc_crane_study.json` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/quality/grand_revision/traceability/data/m4_mpc_crane_study.json) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/docs/quality/grand_revision/traceability/data/m4_mpc_crane_study.json) |
| `docs/quality/grand_revision/traceability/data/m4_sciml_operator_study.json` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/quality/grand_revision/traceability/data/m4_sciml_operator_study.json) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/docs/quality/grand_revision/traceability/data/m4_sciml_operator_study.json) |
| `docs/quality/grand_revision/traceability/manifests/m4_mpc_crane_study.json` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/quality/grand_revision/traceability/manifests/m4_mpc_crane_study.json) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/docs/quality/grand_revision/traceability/manifests/m4_mpc_crane_study.json) |
| `docs/quality/grand_revision/traceability/manifests/m4_sciml_operator_study.json` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/quality/grand_revision/traceability/manifests/m4_sciml_operator_study.json) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/docs/quality/grand_revision/traceability/manifests/m4_sciml_operator_study.json) |
| `labs/_mini_experiments/me15_elementary_neural_operator/run.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/_mini_experiments/me15_elementary_neural_operator/run.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/labs/_mini_experiments/me15_elementary_neural_operator/run.py) |
| `labs/_mini_experiments/me16_pod_model_reduction/run.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/_mini_experiments/me16_pod_model_reduction/run.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/labs/_mini_experiments/me16_pod_model_reduction/run.py) |
| `labs/_mini_experiments/me17_kalman_estimation/run.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/_mini_experiments/me17_kalman_estimation/run.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/labs/_mini_experiments/me17_kalman_estimation/run.py) |
| `labs/_mini_experiments/me18_mpc_receding_horizon/run.py` | [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/_mini_experiments/me18_mpc_receding_horizon/run.py) | [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/labs/_mini_experiments/me18_mpc_receding_horizon/run.py) |

## Redaktionelle Leitlinie und Bearbeitungsfolge

Die wiederkehrende Schwierigkeit ist die fehlende Trennung zwischen **mathematischem Entwurf, tatsaechlich implementiertem Vertrag, erfolgreich ausgefuehrtem Beispiel und allgemeiner Schlussfolgerung**. Ein knappes Lehrlisting darf vereinfachen; seine Voraussetzungen und fehlenden Fehlerpfade muessen dann erkennbar sein. Ein empirischer OOD-Monitor sollte nicht als deterministisches Fehlerzertifikat bezeichnet werden. Eine Klassenbezeichnung allein belegt keine originalgetreue Umsetzung der gleichnamigen Literaturmethode.

Empfohlene Reihenfolge: zuerst unzutreffende Garantien und ausfuehrbare Vertragsfehler, dann falsche Messinterpretationen und mathematische Aussagen, danach Widersprueche zwischen Aufgabe, Loesung und Listing. Anschliessend sollten Einleitungen und Bildunterschriften auf genau denselben Aussagebereich gebracht werden. Die neuen v12-Einstiege und die expliziten Statushinweise im Atlas sind eine nuetzliche Grundlage, muessen aber durchgaengig mit dem tatsaechlichen Code uebereinstimmen.

Das Nachweispaket enthaelt die vollstaendigen Aufgaben-, Kapitel- und Listinginventare, Quellhashes, Originalauszuege, unveraenderte Laufprotokolle, kleine unabhaengige Rechenproben und die hier genannten historischen Datenauszuege. Die Reproduktionen liegen ausserhalb der untersuchten Checkouts. Es wurden keine Korrekturen oder Nachrichten in GitHub veroeffentlicht.

### Wesentliche Primaerquellen

- [ARGESIM C01](https://www.argesim.org/benchmarks/c01): physikalische Bedeutung der Defektaggregate.
- [Dolan und More, Benchmarking optimization software with performance profiles](https://doi.org/10.1007/S101070100263): Definition des festen Problemraums und der Leistungsprofile.
- [Lanthaler, Stuart, Trautner, Discretization Error of Fourier Neural Operators](https://arxiv.org/abs/2405.02221): eigener Diskretisierungsfehler zwischen kontinuierlicher FNO-Abbildung und Gitterimplementierung.
- [Ma, Azizzadenesheli, Anandkumar, Calibrated Uncertainty Quantification for Operator Learning via Conformal Prediction](https://arxiv.org/html/2402.01960v2): Quantiloperator und kalibrierte Risikoaussage der publizierten UQNO-Methode.
- [Mishra und Molinaro, Estimates on the generalization error of physics-informed neural networks for approximating PDEs](https://arxiv.org/abs/2006.16144): PDE-Stabilitaet und deterministische Fehlerabschaetzungen auch fuer nichtlineare Beispiele.

**Status:** Band-III-Tiefenreview abgeschlossen. Separate Berichte ergaenzen die vollstaendige Pruefung der Anhaenge A--F, der Bibliografien sowie saemtlicher Abbildungen und Bildunterschriften.
