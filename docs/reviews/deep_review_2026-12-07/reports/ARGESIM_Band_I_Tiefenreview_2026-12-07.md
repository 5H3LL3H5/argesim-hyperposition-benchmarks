> ASCII-Lesefassung. Das unveraenderte UTF-8-Original liegt in `original_reviews_utf8.zip`. Die Lesefassung ersetzt keine Originalevidenz; Unicode-Zeichen sind ausgeschrieben.

# ARGESIM Band I -- Tiefenreview von Herleitungen, Aufgaben, Beispielen und Python-Code

**Stand: 7. Dezember 2026.** "band1q" wurde im Auftrag als Band I verstanden. Gegenstand sind die zehn Kapitel einschliesslich Vorwort, Aufgaben, Musterloesungen, Buch-Listings und der dazugehoerigen ausgewaehlten Implementierungen. Der vorausgegangene Review von Band I--III wurde als Ausgangspunkt verwendet; bereits bekannte Befunde werden unten getrennt ausgewiesen.

## 1. Gesamturteil

Band I besitzt einen brauchbaren didaktischen Aufbau und viele sorgfaeltig nachrechenbare Beispiele. Die zehn Python-Listings laufen, die geprueften Rechentabellen sind weitgehend reproduzierbar, und mehrere schwierige Gegenbeispiele sind gut gewaehlt. **Vor einer fachlichen Freigabe sollten jedoch die hier belegten 16 zusaetzlichen P2-Befunde korrigiert werden.** Hinzu kommen kleinere sprachliche und didaktische Praezisierungen sowie vier bereits bekannte Themen aus dem vorherigen Review.

Die zentralen Probleme sind konkrete falsche Aussagen, unvollstaendige Voraussetzungen und Unterschiede zwischen beschriebenem Algorithmus und tatsaechlich angebotenem Code. Erfolgreiche Normalfalllaeufe verdecken unter anderem einen fehlenden Zeitfortschrittsschutz im Heun-Lehrcode, eine skalenabhaengige Stabilitaetsklassifikation und eine ungenaue Referenz in der Ausloeschungsgrafik. Zwei besonders wichtige begriffliche Grenzen werden mehrfach ueberschritten: **Fehlerschranke gegenueber tatsaechlichem Fehler** und **lokale Steuerungstoleranz gegenueber globaler Genauigkeitsgarantie**.

P2 bedeutet hier einen sachlichen oder implementierungsbezogenen Fehler beziehungsweise eine wesentliche fehlende Voraussetzung, die Lernende zu einer falschen Folgerung fuehren kann. P3 bezeichnet kleinere Benennungs-, Einheiten- oder Darstellungsprobleme. Diese Einstufung ist eine Review-Priorisierung, keine Betriebsrisikobewertung des gesamten Repositories.

## 2. Gepruefte Staende und Umfang

| Stand | Commit | Rolle |
|---|---|---|
| `main` | `8957cd9029ee66ba9d1eb9c313633b455290eff0` | vollstaendiger Hauptreview |
| `rev/v12-visual-didactics` | `626456e6f2127167b7db0e244ca22726bf40cd48` | Vergleich aller betroffenen Quellen und gesonderte Pruefung der Ergaenzungen |

Beide Staende wurden ueber die GitHub-Verbindung identifiziert. Alle Fundstellen sind nach Commit fixiert. Die zehn Listings, die beiden Loesungsdateien und die manifestierten Solver-/Labordateien sind zwischen den Staenden byteidentisch. Die vorhandenen Befunde sind deshalb auch im v12-Stand vorhanden. Die Kapitel enthalten dort jeweils einen neuen Einfuehrungsabsatz; I.3 enthaelt zusaetzlich eine umfangreichere DFT-/FFT-Erklaerung. Deren Normierung, Filterbeispiel und Algorithmus wurden gesondert geprueft und nicht als fehlerhaft befunden.

| Pruefobjekt | Umfang und Ergebnis |
|---|---|
| Text | Vorwort, alle zehn Kapitel und beide Band-I-Loesungsdateien vollstaendig gelesen |
| Aufgaben | **40 Aufgaben und 40 Musterloesungen** geprueft; 80 Standzuordnungen dokumentiert |
| Markierte Handbeispiele | 15 in main, 16 in v12; zusaetzliche ungerahmte Rechnungen ebenfalls im Kapitelkontext geprueft |
| Algorithmuskaesten | 10 in main, 11 in v12 |
| Python-Buchlistings | **10/10 erfolgreich ausgefuehrt**; alle 20 Auszuege syntaktisch geprueft, main/v12 jeweils identisch |
| Zugehoerige Labore | **19 zuvor gelesene Entry-Points erfolgreich ausgefuehrt** |
| Vorhandene Regressionstests | **33 Tests, 0 Fehler, 0 Fehlschlaege, 0 uebersprungen** |
| Eigene kleine Kontrollen | 40 Aufgabenarithmetiken, zusaetzliche positive Kontrollen und **13 gezielte negative Proben**; mehrere Unterfaelle je Probe |
| Abbildungen | Vier vorhandene PDFs gerendert und visuell geprueft; Generator zur Ausloeschung zusaetzlich rechnerisch kontrolliert |
| Laufzeitumgebung | Python 3.12.16; kleine begrenzte Laeufe, keine Solver- oder Buch-Builds |

Die 13 negativen Proben entsprechen nicht 13 unabhaengigen Hauptbefunden: Beispielsweise umfasst die Heun-Probe drei Vertragsverletzungen; andere Hauptbefunde folgen direkt aus Gleichungsableitungen oder dem Primaerquellenvergleich. Die 33 Regressionstests sind eine gezielte Auswahl, nicht die gesamte Testsuite.

**Grenzen:** Keine vollstaendige visuelle Pruefung des gesetzten Gesamtbands, kein vollstaendiger Audit aller Repositorymodule, keine grossen CFD-/Trainingsexperimente, keine neue Performancekampagne und kein Lauf des optionalen IDAS-Backends. C13 wurde nur fuer die hier verwendete Bilanzgegenprobe geprueft; C21 und CP2 wurden in diesem Tiefenreview nicht vollstaendig neu auditiert. Die normalen Beispiele bestaetigen ihre konkreten Faelle, nicht beliebige Eingaben. Das Repository wurde nicht geaendert.

## 3. Neue Hauptbefunde im Ueberblick

| ID | Prioritaet | Befund | Fundstelle |
|---|---|---|---|
| R01 | P2 | Die Grafik zur Ausloeschung verwendet eine zu ungenaue Referenz | [main, Z. 816--831](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/figures/band1/generate_band1_figures.py#L816-L831) * [v12, Z. 816--831](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/figures/band1/generate_band1_figures.py#L816-L831) |
| R02 | P2 | Der Heun-Code erfuellt den unmittelbar zuvor beschriebenen Integratorvertrag nicht | [main, Z. 480--492](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch05_ode_explizit.tex#L480-L492) * [v12, Z. 482--494](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch05_ode_explizit.tex#L482-L494) |
| R03 | P2 | Die Gleichgewichtsklassifikation haengt von der Zeiteinheit ab | [main, Z. 367--381](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex#L367-L381) * [v12, Z. 369--383](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex#L369-L383) |
| R04 | P2 | Das ULP-Beispiel demonstriert den behaupteten EventBracket-Fall nicht | [main, Z. 452--456](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L452-L456) * [v12, Z. 757--761](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch03_mathematische_grundlagen.tex#L757-L761) |
| R05 | P2 | Die Zusammenfassung zur ODE-/DAE-Einteilung widerspricht dem RC-Beispiel | [main, Z. 518--530](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L518-L530) * [v12, Z. 520--532](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L520-L532) |
| R06 | P2 | Eine a-priori-Fehlerschranke wird als tatsaechlicher Quadraturfehler interpretiert | [main, Z. 305](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L305) * [v12, Z. 307](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch03_mathematische_grundlagen.tex#L307) |
| R07 | P2 | C01 wird physikalisch als Lithium-Atombilanz fehlgedeutet | [main, Z. 121--135](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L121-L135) * [v12, Z. 123--137](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L123-L137); [main, Z. 66--69](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L66-L69) * [v12, Z. 66--69](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band1_p1_loesungen.tex#L66-L69); [main, Z. 141](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L141) * [v12, Z. 141](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band1_p1_loesungen.tex#L141) |
| R08 | P2 | Der Airy-/Riccati-Einschluss wird an der oberen Grenze nach innen gerundet | [main, Z. 428--436](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch05_ode_explizit.tex#L428-L436) * [v12, Z. 430--438](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch05_ode_explizit.tex#L430-L438) |
| D01 | P2 | Ein Newton-Residual ist falsch ausgerechnet | [main, Z. 367](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L367) * [v12, Z. 369](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L369) |
| D02 | P2 | Langsame Konvergenz der eingefrorenen Newton-Iteration wird als Divergenz bezeichnet | [main, Z. 103](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L103) * [v12, Z. 105](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L105) |
| D03 | P2 | Die Kroneckerform des Radau-Newton-Systems benoetigt eine zusaetzliche Annahme | [main, Z. 231--244](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L231-L244) * [v12, Z. 233--246](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L233-L246) |
| D04 | P2 | Die notwendige Singularitaet bei direkter BDF-Anwendung auf Index 3 ist falsch | [main, Z. 386](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L386) * [v12, Z. 388](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L388) |
| D05 | P2 | Die RATTLE-Schnittstelle setzt Startkonsistenz voraus, prueft sie aber nicht | [main, Z. 319--336](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L319-L336) * [v12, Z. 321--338](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L321-L338); [main, Z. 74--128](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/dae.py#L74-L128) * [v12, Z. 74--128](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/dae.py#L74-L128) |
| D06 | P2 | C^(1)-Regularitaet begruendet keine quadratischen Taylorreste | [main, Z. 133--166](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch09_hybride_systeme.tex#L133-L166) * [v12, Z. 135--168](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch09_hybride_systeme.tex#L135-L168) |
| D07 | P2 | Allgemeine Guard-Isolierung und implementierte StateThreshold-Suche muessen getrennt werden | [main, Z. 263--280](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch09_hybride_systeme.tex#L263-L280) * [v12, Z. 265--282](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch09_hybride_systeme.tex#L265-L282); [main, Z. 197--223](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/hybrid.py#L197-L223) * [v12, Z. 197--223](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/hybrid.py#L197-L223); [main, Z. 243--258](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/hybrid.py#L243-L258) * [v12, Z. 243--258](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/hybrid.py#L243-L258) |
| D08 | P2 | Loesung I.10.4 verwechselt lokale Toleranzsteuerung mit globaler Fehlergarantie | [main, Z. 312--316](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L312-L316) * [v12, Z. 312--316](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band1_loesungen.tex#L312-L316) |

## 4. Begruendung und konkrete Korrekturen

### R01 -- Die Grafik zur Ausloeschung verwendet eine zu ungenaue Referenz

**P2 * Fundstelle:** [main, Z. 816--831](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/figures/band1/generate_band1_figures.py#L816-L831) * [v12, Z. 816--831](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/figures/band1/generate_band1_figures.py#L816-L831)

Im Generator fuer Abbildung I.3, Panel B, wird fuer $1-\cos x$ nur

$$r_6(x)=\frac{x^2}{2}-\frac{x^4}{24}+\frac{x^6}{720}$$

verwendet. Der Kommentar behauptet mehr als 40 genaue Stellen. Eine Decimal-Praezision von 60 Stellen macht den abgeschnittenen Tayloransatz jedoch nicht zu einer entsprechend genauen Funktionsreferenz.

Bei $x=0{,}1$ zeigt die daraus erzeugte Kurve fuer die stabile Formel $2\sin^2(x/2)$ einen relativen Fehler von **$4{,}9639\cdot10^{-11}$**. Eine unabhaengig bis zur Konvergenz ausgewertete 80-stellige Reihe fuer denselben binaeren Eingabewert ergibt tatsaechlich **$7{,}55\cdot10^{-17}$**. Fast der gesamte dargestellte Fehler stammt hier aus der Referenz. Die vorhandene PDF wurde angesehen; der irrefuehrende Anstieg ist in ihr sichtbar.

**Korrektur:** Referenz mit kontrolliertem Rest auswerten, den Eingabewert eindeutig festlegen (`Decimal.from_float` fuer denselben Binary64-Wert), Differenzen in hoher Praezision bilden und erst anschliessend fuer die Darstellung konvertieren. Grafik und zugehoerige Nachweise neu erzeugen. Das allgemeine Beispiel zur katastrophalen Ausloeschung bleibt sinnvoll; die aktuelle quantitative Gegenueberstellung ist teilweise falsch.

**Nachweis:** `root_counterchecks.json: F-FIGURE-CANCELLATION-ORACLE; figures/fig_I_03_numerics_foundations.png`.

### R02 -- Der Heun-Code erfuellt den unmittelbar zuvor beschriebenen Integratorvertrag nicht

**P2 * Fundstelle:** [main, Z. 480--492](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch05_ode_explizit.tex#L480-L492) * [v12, Z. 482--494](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch05_ode_explizit.tex#L482-L494)

Der Algorithmuskasten verlangt eine maximale Schrittzahl, einen Test auf $t+h=t$ und endliche Zustaende. Der anschliessende `integrate_heun`-Helfer besitzt diese Pruefungen nicht.

Fuer **endliche Daten und eine positive Schrittweite**, $t_0=10^{16}$, $t_{end}=10^{16}+2$, $h=1$, gilt in Binary64 $t_0+h=t_0$. Bei einer konstanten rechten Seite bleibt die Schleife stehen. Der Review hat dies mit einem nach neun RHS-Aufrufen abbrechenden Pruefobjekt begrenzt reproduziert; es wurde keine unkontrollierte Endlosschleife gestartet.

Ausserdem liefert eine rechte Seite mit einer statt zwei Komponenten bei $y_0=(1,2)$ den Zustand `(1.0,)`: `zip` schneidet die laengere Folge still ab. Eine unendliche Steigung fuehrt zu `(inf,)`, ohne als Fehler gemeldet zu werden.

**Korrektur:** Endlichkeit und positive Schrittweite pruefen; vor jedem Schritt Zeitfortschritt und Schrittbudget pruefen; bei jeder Stufe exakt passende Zustandsdimension und endliche Werte verlangen. Alternativ den vorhandenen validierten Integrationsrahmen fuer Heun verwenden. Die geprueften Euler-/RK4-Implementierungen erkennen den Zeitstillstand korrekt. Der Befund betrifft den **Lehrcode**, nicht einen nachgewiesenen Fehler dieser Produktionssolver.

**Nachweis:** `root_counterchecks.json: F-HEUN-CONTRACT; ch05 listing`.

### R03 -- Die Gleichgewichtsklassifikation haengt von der Zeiteinheit ab

**P2 * Fundstelle:** [main, Z. 367--381](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex#L367-L381) * [v12, Z. 369--383](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex#L369-L383)

Fuer $J=\operatorname{diag}(1,-1)$ liefert `classify_2x2` korrekt einen Sattelpunkt. Fuer $\widetilde J=10^{-7}J$ liefert derselbe Code "Nicht-hyperbolischer Grenzfall (det = 0)". Die Eigenwerte sind jedoch exakt $\pm10^{-7}$; positive Skalierung der Zeit aendert den Stabilitaetstyp nicht.

Ausloeser ist die absolute Schwelle `abs(det) <= 1e-12`. Spur und Determinante haben zudem verschiedene Skalierung und bei dimensionaler Zeit verschiedene Einheiten. Ein kleiner Zahlenwert der Determinante ist kein mathematischer Nachweis fuer eine Null-Eigenwertsituation.

**Korrektur:** Skalenbezug und numerische Unsicherheit ausdruecklich modellieren. Eine unsichere numerische Klassifikation muss als solche ausgegeben werden; sie darf nicht `det = 0` behaupten. Fuer zuverlaessig aufgeloeste Matrizen sollte die Klassifikation bei positiver Zeitskalierung gleich bleiben. Die normalen Pendelbeispiele im Listing liefern richtige Ergebnisse.

**Nachweis:** `root_counterchecks.json: F-CLASSIFICATION-SCALE`.

### R04 -- Das ULP-Beispiel demonstriert den behaupteten EventBracket-Fall nicht

**P2 * Fundstelle:** [main, Z. 452--456](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L452-L456) * [v12, Z. 757--761](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch03_mathematische_grundlagen.tex#L757-L761)

Das Listing verwendet $g(s)=s-1$ mit Endpunkten `1.0 +/- 1e-15`. Die tatsaechliche Breite betraegt $2{,}1094\cdot10^{-15}$, waehrend die ULP oberhalb von 1 etwa $2{,}2204\cdot10^{-16}$ betraegt. Der Kommentar ueber eine Klammer unterhalb von $10^{-16}$ ist falsch. Da die Nullstelle 1 exakt darstellbar ist, liefert der Aufruf erwartungsgemaess die Zahl `1.0`, kein `EventBracket`.

**Korrektur:** Zwei benachbarte Gleitkommazahlen waehlen und eine dazwischenliegende, nicht darstellbare Nullstelle mit rationaler Referenz definieren. Im Review ergab dies `[1.0, 1.0000000000000002]` mit Diagnose `time_resolution`. Das Repository enthaelt in `detektion.py`, Z. 32--49, bereits eine geeignete zusaetzliche Probe, die erfolgreich lief. Die Wurzelsuche selbst ist durch diesen Befund nicht widerlegt.

Im Pseudocode sollten ausserdem der Erfolg bei exakt $g(s)=0$ und der Fehlerpfad nach Erschoepfung von `maxiter` explizit erscheinen. Die Erhaltung einer *strikten* Vorzeichenklammer kann fuer eine exakt gefundene Nullstelle nicht die naechste Aktion sein.

**Nachweis:** `root_counterchecks.json: F-ULP-DEMO; agent_6_10/execution/detektion.txt`.

### R05 -- Die Zusammenfassung zur ODE-/DAE-Einteilung widerspricht dem RC-Beispiel

**P2 * Fundstelle:** [main, Z. 518--530](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L518-L530) * [v12, Z. 520--532](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L520-L532)

Der Merksatz unterscheidet "aufloesbar => ODE" und "nicht aufloesbar => DAE". Das ist als Klassifikation der vorliegenden Gleichungen falsch. Schon das vorher korrekt eingefuehrte RC-System

$$C\dot u-i=0,\qquad u+Ri-U=0$$

ist eine Index-1-DAE, obwohl sich $i=(U-u)/R$ fuer $R\ne0$ unmittelbar eliminieren laesst. Erst **nach der Elimination** entsteht eine aequivalente ODE fuer $u$.

Der Modellierungsalgorithmus, Z. 364, kann als Vorschlag gelesen werden, bei moeglicher Elimination eine reduzierte Darstellung zu waehlen. Merksatz und Zusammenfassung formulieren daraus jedoch eine unzutreffende mathematische Alternative. Die SUNDIALS-IDA-Dokumentation beschreibt ausdruecklich Index-1-Probleme, bei denen die algebraischen Groessen eindeutig durch die differentiellen Groessen bestimmt sind [S3].

**Ersatz:** "Eine Residualform mit algebraischen Bindungen ist eine DAE. Lassen sich die algebraischen Groessen eindeutig eliminieren, kann unter den entsprechenden Regularitaetsannahmen eine aequivalente reduzierte ODE formuliert werden. Die Wahl der Formulierung richtet sich auch nach Schnittstellen, Konsistenzbedingungen und numerischen Eigenschaften."

**Nachweis:** `Manueller Abgleich des RC-Residuals, Algorithmus Z. 364 und Merksatz; S3`.

### R06 -- Eine a-priori-Fehlerschranke wird als tatsaechlicher Quadraturfehler interpretiert

**P2 * Fundstelle:** [main, Z. 305](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L305) * [v12, Z. 307](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch03_mathematische_grundlagen.tex#L307)

Die Herleitung $|E_n|\le1000/(6n^2)$ ist richtig. Daraus folgen 41 Trapeze als hinreichende Anzahl fuer eine Garantie ueber diese Schranke. Falsch ist die Aussage, 32 Trapeze verfehlten deshalb das tatsaechliche Fehlerbudget.

Eine unabhaengige Referenz ueber die Fehlerfunktion ergibt:

| Teilintervalle | Tatsaechlicher Fehler in ml | Obere Schranke in ml |
|---:|---:|---:|
| 24 | 0,1064527572 | 0,2893518519 |
| 25 | 0,0981064160 | 0,2666666667 |
| 32 | **0,0598781601** | 0,1627604167 |
| 41 | 0,0364749887 | 0,0991473329 |

**Ersatz:** "Mit der hergeleiteten Schranke sind 41 Teilintervalle ausreichend, um das Budget zu garantieren. Fuer 32 Teilintervalle reicht diese Schranke nicht zur Zertifizierung; der konkrete Fehler kann trotzdem kleiner als das Budget sein." Das ist besonders wichtig, weil der Band gerade den Unterschied zwischen Referenz, Budget und Nachweis lehren will.

**Nachweis:** `root_counterchecks.json: F-QUADRATURE-BOUND`.

### R07 -- C01 wird physikalisch als Lithium-Atombilanz fehlgedeutet

**P2 * Fundstelle:** [main, Z. 121--135](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L121-L135) * [v12, Z. 123--137](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L123-L137); [main, Z. 66--69](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L66-L69) * [v12, Z. 66--69](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band1_p1_loesungen.tex#L66-L69); [main, Z. 141](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L141) * [v12, Z. 141](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band1_p1_loesungen.tex#L141)

Die offizielle ARGESIM-Beschreibung betrifft Defektaggregate in Alkalihalogeniden. Die zugehoerige physikalische Modellierung verwendet unter anderem F-Zentren und deren Aggregate in bestrahltem LiF [S1, S2]. Der Text fuehrt die Zustaende zunaechst selbst als Defektkonzentrationen ein, nennt $3r+2m+f$ anschliessend aber den gesamten Bestand an Lithium-Atomen.

Die richtige Identitaet

$$\frac{d}{dt}(3r+2m+f)=P-\gamma_f f$$

ist eine Bilanz der gewichteten **Defektkonzentration in F-Zentren-Aequivalenten**. Die Erzeugung solcher Defekte durch Bestrahlung erzeugt keine Lithium-Atome. Konzentration und absolute Atomzahl duerfen ebenfalls nicht ohne Volumenbezug gleichgesetzt werden.

Die Validierung in Loesung I.1.4 nennt allgemein bestrahlte Lithiumproben und unmittelbar messbare Kurven aller drei Zustaende. Hier fehlt das Beobachtungsmodell: Fuer die in [S2] beschriebene Desorptionsinterpretation muss die zugehoerige Flussgroesse, etwa $\gamma_f f$ unter den genannten Modellannahmen, einer passenden Messgroesse an LiF gegenuebergestellt werden. Andere Messmethoden koennen zusaetzliche Zustandsinformationen liefern, muessen aber konkret begruendet werden.

**Korrektur:** Zustandsbedeutung einmal praezise definieren, Bilanznamen in I.2 und beiden betroffenen Loesungen aendern, Messgleichung und Versuchsgegenstand im Validierungsplan angeben. Stationaerer Punkt, Gewichte, Skalierungsgesetze und Nichtnegativitaetsargument sind rechnerisch korrekt.

**Nachweis:** `root_counterchecks.json: I.1.4, I.2.4; primaere Quellen S1 und S2`.

### R08 -- Der Airy-/Riccati-Einschluss wird an der oberen Grenze nach innen gerundet

**P2 * Fundstelle:** [main, Z. 428--436](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch05_ode_explizit.tex#L428-L436) * [v12, Z. 430--438](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch05_ode_explizit.tex#L430-L438)

Die rationalen Reihenabschaetzungen liefern

$$0{,}455544526081476368975\ldots\le v(1)
\le0{,}455544526082269165684\ldots.$$

Beim Uebergang zum gedruckten Intervall wird die obere Grenze auf $0{,}455544526082$ abgerundet. Fuer einen garantierten Einschluss muss sie nach aussen gerundet werden, hier auf **$0{,}455544526083$**.

Der tatsaechliche Wert $v(1)\approx0{,}45554452608187356$ liegt zufaellig auch im engeren gedruckten Intervall. Der Befund lautet deshalb ausdruecklich: **Die angegebene Herleitung zertifiziert dieses engere Intervall nicht.** Es ist kein Nachweis, dass der tatsaechliche Wert ausserhalb des gedruckten Intervalls laege.

Die Schaltentscheidung bei $0{,}48\,\mathrm{m/s}$ bleibt eindeutig. Alternativ koennte eine weitere Reihengliedabschaetzung das engere Intervall begruenden. I.6 verwendet die rationale Abschaetzung und einen Dezimalwert mit Auslassungspunkten; dort wiederholt sich dieser Rundungsfehler nicht.

Zusaetzlich sollte in Z. 420 "keine elementare Stammfunktion" durch "keine elementare Loesung" ersetzt werden. Die zitierte Aussage von Hubbard und Lundell zur Riccati-Gleichung ist grundsaetzlich belegt [S6]; die mathematische Bezeichnung im Buch ist falsch.

**Nachweis:** `root_counterchecks.json: F-AIRY-OUTWARD-ROUNDING; primaere Quelle S6`.

### D01 -- Ein Newton-Residual ist falsch ausgerechnet

**P2 * Fundstelle:** [main, Z. 367](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L367) * [v12, Z. 369](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L369)

Direktes Einsetzen ergibt

$$G(17/27)=289/729+459/729-729/729=19/729
\approx0{,}0260631001.$$

Der gedruckte Wert $10/729\approx0{,}0137174$ ist falsch. Die Iterierte $17/27$, die Voll-Newton-Iterierte $13/21$ und deren Residuum $1/441$ sind richtig. Auch die zugehoerige Musterloesung I.7.2 enthaelt die korrekten Iterierten.

**Korrektur:** Nur den Residualwert und davon abhaengige Vergleiche aendern. Der Fehler liegt im Handbeispiel, nicht im ausgefuehrten Newton-Labor.

**Nachweis:** `agent_6_10/targeted_results.json: newton_wrong_residual`.

### D02 -- Langsame Konvergenz der eingefrorenen Newton-Iteration wird als Divergenz bezeichnet

**P2 * Fundstelle:** [main, Z. 103](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L103) * [v12, Z. 105](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L105)

Fuer die im Text gewaehlte eingefrorene Ableitung gilt

$$T(Y)=Y-\frac{10Y^2+Y-1}{21},\qquad
r=\frac{2}{1+\sqrt{41}}\approx0{,}2701562119.$$

Auf $Y\in[r,1]$ ist

$$T(Y)-r=(Y-r)\left(1-\frac{1+10(Y+r)}{21}\right).$$

Der Faktor liegt zwischen 0 und 1. Aus $Y_0=1$ folgt monotone lineare Konvergenz; asymptotisch betraegt der Faktor etwa **0,6950893**. Nach 40 Schritten ist das Residuum noch $6{,}8868\cdot10^{-7}$, nach 90 Schritten wird $10^{-14}$ erreicht.

**Ersatz:** "Die eingefrorene Newton-Iteration konvergiert in diesem Beispiel nur linear und erschoepft das Budget von 40 Iterationen, bevor die geforderte Toleranz erreicht ist." Das Labor meldet den Budgetabbruch korrekt. Eine Laufzeitbegrenzung darf nicht als mathematische Divergenz ausgelegt werden.

**Nachweis:** `agent_6_10/targeted_results.json: frozen_newton_converges`.

### D03 -- Die Kroneckerform des Radau-Newton-Systems benoetigt eine zusaetzliche Annahme

**P2 * Fundstelle:** [main, Z. 231--244](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L231-L244) * [v12, Z. 233--246](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L233-L246)

Fuer die Stufenresiduen

$$G_i(Y)=Y_i-y_n-h\sum_j a_{ij}f(t_n+c_jh,Y_j)$$

ergibt Differenzieren die Bloecke

$$\frac{\partial G_i}{\partial Y_j}=\delta_{ij}I-ha_{ij}J_j,
\qquad J_j=f_y(t_n+c_jh,Y_j).$$

Erst die vereinfachte Newton-Iteration mit einem **gemeinsamen** $J$ fuehrt zu $I_s\otimes I-hA\otimes J$ und zur beschriebenen Entkopplung ueber die Stufenmatrix. Bei einer konstanten linearen rechten Seite ist diese Form ebenfalls exakt.

**Korrektur:** Voll-Newton und vereinfachtes Newton vor der Matrixform unterscheiden; dieselbe Bedingung fuer die erwaehnte LU-Wiederverwendung bei ESDIRK nennen. Der gepruefte ESDIRK-Code friert den Jacobian tatsaechlich ein und passt damit zur qualifizierten Aussage. Es handelt sich um eine fehlende Voraussetzung in der Erklaerung, nicht um einen widerlegten Implementierungsschritt.

**Nachweis:** `Analytische Blockableitung; agent_6_10/Band_I_6_10_Tiefenreview.md; embedded23.py Z. 97--112`.

### D04 -- Die notwendige Singularitaet bei direkter BDF-Anwendung auf Index 3 ist falsch

**P2 * Fundstelle:** [main, Z. 386](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L386) * [v12, Z. 388](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L388)

Fuer das kartesische Pendel mit $m=\ell=1$, $g=0$, konsistentem Zustand $q=(1,0)$, $v=0$ und $\lambda=0$ ergibt ein Rueckwaerts-Euler-Schritt die Residuen

$$q-q_0-hv=0,\qquad v-v_0+h\lambda q=0,\qquad(q^Tq-1)/2=0.$$

Die 5*5-Iterationsmatrix bezueglich $(q_x,q_y,v_x,v_y,\lambda)$ ist

$$\begin{pmatrix}
1&0&-h&0&0\\0&1&0&-h&0\\0&0&1&0&h\\0&0&0&1&0\\1&0&0&0&0
\end{pmatrix},\qquad\det=-h^2\ne0.$$

Damit ist die behauptete notwendige Singularitaet widerlegt. Daraus folgt **keine allgemeine Eignung von BDF fuer beliebige Index-3-Systeme**: Konditionierung, Fehlerordnung, Konsistenz und die unterstuetzte Solver-Schnittstelle bleiben eigenstaendige Fragen. Ein ODE-RK45 benoetigt ausserdem zunaechst eine explizite rechte Seite; das ist ein anderer Einwand als eine singulaere DAE-Newton-Matrix.

**Korrektur:** Probleme hoher Indizes praezise und fallbezogen erklaeren. Die allgemeine DAE-Iterationsmatrix haengt sowohl von $F_y$ als auch von $F_{\dot y}$ ab, wie auch IDA dokumentiert [S3].

**Nachweis:** `agent_6_10/targeted_results.json: index3_bdf1_nonsingular; S3`.

### D05 -- Die RATTLE-Schnittstelle setzt Startkonsistenz voraus, prueft sie aber nicht

**P2 * Fundstelle:** [main, Z. 319--336](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L319-L336) * [v12, Z. 321--338](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L321-L338); [main, Z. 74--128](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/dae.py#L74-L128) * [v12, Z. 74--128](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/dae.py#L74-L128)

Fuer $g=0$, $\ell=1$, $h=T=0{,}1$ akzeptiert `solve_rattle_pendulum` den Start $q_0=(2,0)$, $v_0=(0,0)$. Der erste gespeicherte Zustand verletzt die Laengenbindung; der erste Schritt setzt die Position auf $(1,0)$. Ebenso wird bei $q_0=(1,0)$, $v_0=(0{,}2,0)$ die radiale Geschwindigkeit beim ersten Schritt entfernt. Der zweite Fall zeigt bei Vorwaerts-/Rueckwaertsintegration eine Abweichung von 0,2.

Diese Daten liegen ausserhalb der mathematischen Voraussetzungen des RATTLE-Verfahrens. Der Befund ist daher ein **API- und Dokumentationsvertrag**, kein Gegenbeispiel zur Symplektizitaet oder Zeitumkehrbarkeit auf zulaessigen Daten. Auf dem konsistenten Buchbeispiel lagen die Bindungsresiduen bei etwa $4{,}44\cdot10^{-16}$.

**Korrektur:** Konsistente Startposition und tangentiale Startgeschwindigkeit ausdruecklich verlangen und pruefen, oder eine gesondert aktivierbare Anfangsprojektion anbieten, die ihre Korrektur ausweist. Eine stille Projektion im ersten Schritt sollte nicht als unveraenderte Anfangswertaufgabe erscheinen. Auch die pauschale Behauptung, jeder DAE-Solver breche bei inkonsistenten Vorgaben sofort ab, ist zu stark: IDA besitzt unter passenden Voraussetzungen Verfahren zur konsistenten Initialisierung [S3].

**Nachweis:** `agent_6_10/targeted_results.json: rattle_initial_contract`.

### D06 -- C^(1)-Regularitaet begruendet keine quadratischen Taylorreste

**P2 * Fundstelle:** [main, Z. 133--166](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch09_hybride_systeme.tex#L133-L166) * [v12, Z. 135--168](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch09_hybride_systeme.tex#L135-L168)

Der Abschnitt setzt $C^1$ voraus und verwendet anschliessend Reste der Ordnung $O(\|\delta\|^2)$. Differenzierbarkeit liefert zunaechst nur $o(\|\delta\|)$.

Ein transversales Gegenbeispiel ist $g(s,u)=s$, $f^-=f^+=(1,0)$ und

$$R(s,u)=(s,u+|u|^{3/2}).$$

Das Reset ist $C^1$. Am Ursprung ist die Saltationsmatrix die Identitaet; der Rest in der zweiten Komponente betraegt aber $|\delta u|^{3/2}$. Sein Verhaeltnis zu $|\delta u|^2$ waechst unbegrenzt. Fuer $\delta u=10^{-2},10^{-4},10^{-6},10^{-8}$ ergeben sich die Verhaeltnisse 10, 100, 1000 und 10000.

**Korrektur:** Fuer quadratische Reste geeignete staerkere lokale Regularitaet, etwa $C^2$ beziehungsweise lokal Lipschitz-stetige erste Ableitungen, verlangen. Alternativ die Herleitung mit kleinen-o-Resten formulieren. Die eigentliche Saltationsformel und die ausgerechneten Beispiele wurden korrekt befunden; die Primaeruebersicht [S5] ordnet die Matrix als Sensitivitaet erster Ordnung ein.

**Nachweis:** `agent_6_10/targeted_results.json: C1_reset_remainder; S5`.

### D07 -- Allgemeine Guard-Isolierung und implementierte StateThreshold-Suche muessen getrennt werden

**P2 * Fundstelle:** [main, Z. 263--280](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch09_hybride_systeme.tex#L263-L280) * [v12, Z. 265--282](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch09_hybride_systeme.tex#L265-L282); [main, Z. 197--223](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/hybrid.py#L197-L223) * [v12, Z. 197--223](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/hybrid.py#L197-L223); [main, Z. 243--258](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/hybrid.py#L243-L258) * [v12, Z. 243--258](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/hybrid.py#L243-L258)

Betrachtet wurde die exakt quadratische Bahn

$$q(t)=(t-1/4)(t-3/4),\qquad q'=v,\qquad v'=2,$$

mit $q(0)=3/16$, $v(0)=-1$ und einem einzigen RK4-Schritt bis $t=1$. Beide Endpunkte haben positives $q$; dazwischen liegen zwei Nullstellen.

| Guard-Darstellung | Beobachtetes erstes Ereignis |
|---|---|
| `lambda t, x: x[0]` | keines; Integration bis 1 |
| `StateThreshold(0)` | $t\approx0{,}25$ |
| Callback mit `segment_span=0.5` | $t=0{,}25$ |

Die Engine isoliert innere Extrema fuer den entsprechenden Hermite-Koordinatenpolynomfall von `StateThreshold`. Allgemeine Callbacks werden nicht auf dieselbe Weise analysiert. Der API-Vertrag spricht bereits von geklammerten Schritten; deshalb ist dies vor allem eine **Reichweiten- und Lehrtextabweichung** und kein Beweis, dass die Engine ihren ausdruecklich eingeschraenkten Vertrag verletzt.

**Korrektur:** Isolierung und anschliessende Wurzellokalisierung getrennt beschreiben. Fuer Callbacks muss der Nutzer eine begruendete Segmentierung oder zusaetzliche Guard-Struktur liefern. Ein kleineres Raster allein liefert ohne weitere Voraussetzungen keine allgemeine Garantie. Im Lehrpseudocode ausserdem Mikroindex initialisieren und das angegebene Ereignisbudget tatsaechlich pruefen; die Engine besitzt eine entsprechende Maximalereignispruefung.

**Nachweis:** `agent_6_10/targeted_results.json: equivalent_guard_detection`.

### D08 -- Loesung I.10.4 verwechselt lokale Toleranzsteuerung mit globaler Fehlergarantie

**P2 * Fundstelle:** [main, Z. 312--316](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L312-L316) * [v12, Z. 312--316](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band1_loesungen.tex#L312-L316)

Die Loesung vergleicht $\Delta x^2\approx1{,}56\cdot10^{-4}$ unmittelbar mit `rtol=1e-10`. Dabei fehlen die Fehlerkonstante der raeumlichen Diskretisierung, die Loesungsskala, die absolute Toleranz und eine globale Zeitfehlerabschaetzung. Eine lokale dimensionslose Steuerungstoleranz ist kein globaler Fehler in der physikalischen Ausgangsgroesse [S4].

**Korrektur:** Zuerst eine gemeinsame Norm beziehungsweise Zielgroesse und ein dimensional korrektes Budget festlegen. Dann bei festem Ortsgitter zeitlich verfeinern und gegen die semidiskrete Loesung oder eine unabhaengige, kontrollierte Zeitreferenz vergleichen. Erst danach die raeumliche Verfeinerung bewerten.

Das Waerme-Listing im selben Kapitel macht genau diese Trennung gut: Es vergleicht zusaetzlich gegen die semidiskrete Referenz. Diese Methodik sollte die Musterloesung uebernehmen.

Ein L-stabiles implizites Verfahren ist fuer das betrachtete diffusive Problem eine gut begruendbare Wahl. "Erforderlich" ist ohne Ausschluss geeigneter IMEX- oder Exponentialverfahren zu stark. Auch eine TVD-Eigenschaft folgt nicht allein aus einem raeumlichen Limiter und einem beliebigen Radau-/BDF-Zeitverfahren; die vollstaendige Diskretisierung und ihre Bedingungen muessen angegeben werden.

**Nachweis:** `agent_6_10/exercise_review.json: ex:I_10_4; Waerme-Listing; S4`.

## 5. Aufgaben und Musterloesungen: vollstaendige Zuordnung

Die folgenden Ergebnisse gelten fuer beide geprueften Staende. "Korrekt" bezieht sich auf die formulierten Aufgaben und Voraussetzungen. Bei Forschungs-/Diskussionsaufgaben wurde auch die Begruendung geprueft; eine richtige Zahl allein genuegt dort nicht.

**Sachlich zu aendern sind I.1.4 und I.2.4 hinsichtlich der C01-Deutung, I.8.2 hinsichtlich einer Einheit und I.10.4 hinsichtlich der behaupteten Garantie.** I.3.2 und I.4.2 brauchen eine praezisere Benennung. Alle 40 Aufgaben haben eine auffindbare Musterloesung. Die vollstaendigen numerischen Kontrollen und die main/v12-Zeilen stehen im CSV-/JSON-Inventar des Nachweispakets.

| Aufgabe | Ergebnis | Unabhaengige Kontrolle / Anmerkung |
|---|---|---|
| [I.1.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch01_motivation_modellierung.tex#L424) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L11) | Korrekt | Ueberschusstemperatur 18,19591979 K; Eulerfehler relativ 0,17563936; falsche Zeitkonstante reproduziert. |
| [I.1.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch01_motivation_modellierung.tex#L435) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L41) | Korrekt | Tank nach 4 s: 10 l; 11 l nach 6 s; Wagenpositionen nach 1 s: 5 m und -1 m. |
| [I.1.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch01_motivation_modellierung.tex#L444) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L48) | Korrekt | Beschleunigungen -9,81 und -15,409512; relative Abweichung 57,08 %. Energiepruefung allein reicht nicht. |
| [I.1.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch01_motivation_modellierung.tex#L456) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L62) | Deutung korrigieren | Stationaerer Zustand und gewichtete Bilanz stimmen; physikalische Groesse und Messmodell siehe R07. |
| [I.2.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L538) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L78) | Korrekt | Zeitkonstante 600 s; Temperaturueberschuss nach 600 s: 18,963617 K; gespeicherte Energie 5689,085 J. |
| [I.2.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L549) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L102) | Korrekt | Anfangssteigungen -3 und +6 K/s, gemeinsames Gleichgewicht 18  degC. |
| [I.2.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L560) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L121) | Korrekt | Relative Steigungsfehler 1/21 und 1/5; rekonstruierte Zustaende 1 und 2; Rangverlust bei gleichen Raten. |
| [I.2.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch02_phaenomene_zu_modellen.tex#L570) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L132) | Deutung korrigieren | Stationaere Zustaende und Exponenten -1, -2, -3 stimmen; keine Gesamt-Lithium-Atomzahl, siehe R07. |
| [I.3.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L534) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L150) | Korrekt | Kleine Nullstelle: naiv 7,45058e-9, stabil 1e-8; Taylorabschaetzung 1/48 haelt. |
| [I.3.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L543) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L170) | Korrekt; Titel aendern | Singulaerwerte 5 und 0; Konditionsbeispiel stimmt. Aufgabe c) ist Gauss-, nicht Radau-Quadratur. |
| [I.3.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L553) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L200) | Korrekt | Projektionsfehler absolut 0,75, relativ 0,6; schwache Ableitung Norm^(2)=2; Fitparameter 19/14. |
| [I.3.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L563) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L215) | Korrekt | Optimale Schrittweiten der vorgegebenen Fehlermodelle und Aliasingfaelle nachgerechnet. |
| [I.4.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex#L469) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L240) | Korrekt | Startableitung (0,-1,4); Kontraktion fuer h=0,4; h=0,5 verletzt die strikte hinreichende Bedingung. |
| [I.4.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex#L478) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L262) | Korrekt; Titel aendern | Gleichgewichte 0, +/-1; am Ursprung Sattel, bei +/-1 Eigenwerte -0,2+/-1,4i; Doppelmuldenpotential. |
| [I.4.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex#L492) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L281) | Korrekt | Radialgleichung (r^(2))'=2alphar^(4) liefert die angegebenen Stabilitaetsaussagen. |
| [I.4.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex#L507) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L299) | Korrekt | Picard-Iterierte und Schranken geprueft; spezielle C^(2)-Loesungszweige der singulaeren Gleichung nachvollzogen. |
| [I.5.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch05_ode_explizit.tex#L598) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L316) | Korrekt | Euler 0, Heun 1/2, exakte Referenz e^(-1); erwartete Ordnung 2. |
| [I.5.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch05_ode_explizit.tex#L608) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L332) | Korrekt | Diskrete Energiefaktoren stimmen; Schwelle zwischen 401 und 402 Schritten reproduziert. |
| [I.5.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch05_ode_explizit.tex#L619) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L348) | Korrekt | Stabilitaetswerte -0,6 und -1,4; Positivitaetsgrenze h<=0,25; Heun liefert v(0,5)=0,125. |
| [I.5.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch05_ode_explizit.tex#L628) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_p1_loesungen.tex#L365) | Korrekt unter Vorgaben | RK4-Endwert 0,6666766393; Kostenrechnung folgt den ausdruecklich vorgegebenen Fehlerkoeffizienten. |
| [I.6.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch06_rk_adaptiv.tex#L507) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L22) | Korrekt | Mittelpunkt-Schritt 25/32 und Ordnung 2. |
| [I.6.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch06_rk_adaptiv.tex#L513) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L39) | Korrekt | Verkleinerter Schritt 0,1125; PI-Vorschlag 0,1419195323. |
| [I.6.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch06_rk_adaptiv.tex#L523) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L56) | Korrekt | Grobe hohe/niedrige Loesung beide 1/3; zwei Halbschritte 841/2304 zeigen die Schaetzerblindstelle. |
| [I.6.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch06_rk_adaptiv.tex#L533) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L80) | Korrekt; Rand praezisieren | Hermite-Maximum 368/243 bei 4/9; Endwerte garantieren keine Monotonie. "Strikt unter 1" gilt fuer die beschriebene wahre Kurve nur im Inneren. |
| [I.7.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L526) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L99) | Korrekt | Verstaerkungsfaktoren: Rueckwaerts-Euler 1/101, Trapezregel -49/51, Radau 1383/54683. |
| [I.7.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L532) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L113) | Korrekt | Iterierte der Musterloesung stimmen; der falsche Residualwert D01 steht im Kapiteltext. |
| [I.7.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L538) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L121) | Korrekt | BDF-Historienfehler nach Reset nachvollzogen; Neustart ist sachlich begruendet. |
| [I.7.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex#L547) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L137) | Korrekt | Endpunktdefekt null, normierter Mittelpunktdefekt 1/320; die Dense-Output-Gegenprobe stimmt. |
| [I.8.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L415) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L158) | Korrekt | Konsistenter RC-Start u_(0)=0 und u_dot_(0)=1; erster diskreter Strom 3/1625 A, Spannung 6/13 V. |
| [I.8.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L425) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L177) | Einheit korrigieren | Projektionszahlen stimmen; der skalare Faktor vor q hat Einheit 1/s, nicht m/s. |
| [I.8.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L435) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L189) | Korrekt | Projektionsradikand, Grenzschritt und Phasenfehler geprueft. |
| [I.8.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L445) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L200) | Korrekt | Jordan-Block-/Baumgarte-Rechnung und beschriebene Fehlerentwicklung geprueft. |
| [I.9.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch09_hybride_systeme.tex#L376) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L224) | Korrekt | Scheitel t=0,5 und isolierter Ruecktreffer t=1 nachgerechnet. |
| [I.9.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch09_hybride_systeme.tex#L386) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L231) | Korrekt | Bei 8 micros Restbudget und 0,5 m/s Mindestgeschwindigkeit sind 4 microm Hoehenbudget zulaessig. |
| [I.9.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch09_hybride_systeme.tex#L392) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L242) | Korrekt | Zeitabhaengige Schwelle/Reset: verschobenes Ereignis t=0,495, Zustand danach 1,2425. |
| [I.9.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch09_hybride_systeme.tex#L403) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L254) | Korrekt | Zeno-Resthoehe/-zeit und Minimum der Abbruchschranken nachgerechnet. |
| [I.10.1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch10_pde_mol_auswahl.tex#L379) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L279) | Korrekt | Temperatur 14,4; Gitterverfeinerung bei gleichem Zeitschritt liefert -6. Fuer gleiche Diffusionszahl muss Deltat auf ein Viertel sinken. |
| [I.10.2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch10_pde_mol_auswahl.tex#L390) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L287) | Korrekt | Upwind bei positiver Geschwindigkeit und Courantzahl 1 ergibt exakt U_neu[j]=U_alt[j-1]. |
| [I.10.3](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch10_pde_mol_auswahl.tex#L396) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L292) | Korrekt | Massenaenderungen -3/4, 1/2, -1/4, 1/2 summieren sich zu null; Pecletzahl 2 und maximale Schrittweite 1/16. |
| [I.10.4](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch10_pde_mol_auswahl.tex#L405) * [Loesung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band1_loesungen.tex#L313) | Begruendung korrigieren | Lokaltoleranz ist keine globale Zeitfehlergarantie; Methodenwahl weniger kategorisch begruenden, siehe D08. |

## 6. Was an Beispielen und Implementierungen bestaetigt wurde

Die folgenden positiven Ergebnisse begrenzen die Fehlerdiagnose. Sie sollen erhalten bleiben und koennen fuer die Korrekturen als Referenzen dienen.

| Kapitel | Ausgefuehrte Kontrolle | Ergebnis |
|---|---|---|
| I.1 | Sensorabkuehlung, Euler/RK4 | Gedruckte Endwerte und RHS-Zaehler reproduziert; RK4-Fehler etwa 4,87e-4 K |
| I.2 | Energie- und Modellbilanzen | Energieabweichung nach 10 s etwa -4,25e-10 J; stationaeres C01-RHS exakt null; verwendete C13-Gegenprobe bis etwa 1,78e-15 |
| I.3 | Differenzen, Kondition, Wurzeln | Gedruckte Tabellen reproduziert; eigentliche Brent-Grenzfalltests erfolgreich; DFT-/FFT-Zusatz in v12 korrekt |
| I.4 | Pendel und Linearisierung | Vergleichswerte fuer 5 deg, 30 deg und 90 deg reproduziert; stationaere Pendeltypen stimmen |
| I.5 | Euler/Heun/RK4-Konvergenz | Zuletzt beobachtete Ordnungen etwa 1,0074 / 2,0346 / 4,0376; alle acht RK4-Ordnungsbedingungen geprueft |
| I.6 | RK23 und DP54 | RK23: 31 Schritte, 2 Ablehnungen, Fehler 5,704e-7; DP54: 5/1, Fehler 8,717e-8; Hermite-Zwischenfehler 5,650e-6 |
| I.7 | Steifer Test, RK45/ESDIRK32 | RK45: 313/15 Schritte/Ablehnungen; ESDIRK32: 79/2; Endfehler etwa 2,27e-6 / 8,53e-7 |
| I.8 | RATTLE mit konsistentem Start | 1000 Schritte; maximale Bindungsresiduen 4,441e-16; Umkehrabweichungen etwa 1,11e-16 und 8,67e-19 |
| I.9 | Ball und Ereignisse | 56 Stoesse; Endzeit 7,874510841 s im Buchlisting; Labor mit engerer Root-Toleranz erwartungsgemaess leicht abweichend |
| I.10 | Waermegleichung, Raum-/Zeitfehler | Raumfehler bei 8/16/32 Innenpunkten etwa 3,008e-3 / 8,534e-4 / 2,272e-4; Zeitanteil jeweils etwa 7,2--7,4e-9 |

Die Laufdaten sind in den einzelnen stdout-Protokollen und den zusammengefuehrten JSON-Dateien enthalten. Besonders wertvoll sind die gezielte Blindstelle des eingebetteten RK-Schaetzers, die BDF-Historienproblematik nach einem Reset, die getrennte Betrachtung von RATTLE-Bindungen und Phase sowie die semidiskrete Waerme-Referenz. Diese Beispiele erklaeren Grenzen anhand ueberpruefbarer Gegenrechnungen.

### Abgeleitete Anforderungen an den Lehrcode

Fuer jede oeffentlich gezeigte Integrationsroutine sollten dieselben Voraussetzungen im Text, im Algorithmuskasten und im Code gelten: gueltiges Zeitintervall, positive endliche Schrittweite, feste Zustandsdimension, endliche Auswertungen, garantierter Zeitfortschritt und endliches Arbeitsbudget. Bei RATTLE gehoeren die zulaessigen Anfangszustaende dazu; bei der Ereignissuche gehoert der Isolierungsvertrag dazu. Wo ein Listing bewusst nur einen Spezialfall implementiert, muss dieser Spezialfall direkt an der Schnittstelle erkennbar sein.

Die vorhandenen kleinen Gegenbeispiele eignen sich als gezielte Regressionsfaelle nach einer Korrektur. Eine breitere Testsuite ist dafuer zunaechst nicht erforderlich. Mathematische Aenderungen wie die Radau-Blockableitung oder die Regularitaetsvoraussetzung benoetigen zusaetzlich eine fachliche Textpruefung; ein erfolgreicher Python-Lauf ersetzt sie nicht.

## 7. Sprache, Begriffe und didaktische Klarheit

Der Aufbau "Herleitung -> Handrechnung -> Algorithmus -> Code -> Kontrolle" ist nachvollziehbar. Die zusaetzlichen v12-Einstiege erleichtern die Orientierung. Die Hauptschwaeche liegt in zu starken Formulierungen: "exakt", "sicher", "beliebig genau", "jeder", "erforderlich" und "keine Garantien" werden an Stellen verwendet, an denen eine konkrete Voraussetzung oder eine begrenzte Aussage noetig waere.

| Fundstelle main | Problem | Praezisierung |
|---|---|---|
| Vorwort, Z. 53 | "Experiment und Validierung" bezeichnet numerische Vergleiche mit Referenzen. | "Numerisches Experiment und Verifikation"; Validierung gesondert mit Messdaten und Beobachtungsmodell. |
| I.2, Energiekommentar um Z. 484 | Etwa 4,25e-10 J wird als nahe Maschinengenauigkeit beschrieben. | Fehler im Rahmen der Integration und ihrer Toleranzen nennen; keine Roundoff-Naehe behaupten. |
| I.3, Z. 472 | Minimum des zentralen Differenzenfehlers wird mit exakt gleich grossen Fehleranteilen begruendet. | Als Groessenordnungsbalance formulieren; fuer Ah^(2)+B/h gilt am Minimum B/h=2Ah^(2). Eine grobe Tabelle lokalisiert keinen exakten Minimierer. |
| I.3, Aufgabe 2 | Titel "Radau-Quadratur", tatsaechlich frei gewaehlte Gauss-Knoten. | "Gauss-Quadratur" oder allgemeiner "Interpolationsquadratur". |
| I.4, Z. 117 | Der Testzustand bei t=1 soll jeden vertauschten Zustandsindex erkennen. | q(1)=q'(1)=e^(-1): genau dieser Tausch ist unsichtbar. Mehrere Zeitpunkte oder t=2 mit e^(-2)(4,0,-2) verwenden. |
| I.4, Z. 179 gegenueber 255--262 | Dasselbe gamma bezeichnet einmal die halbe und einmal die volle Daempfungsrate. | Einheitliche Konvention, z. B. delta=d/m und gamma=delta/2; kein isolierter Algebrafehler, aber Verwechslungsgefahr. |
| I.4, Z. 314--321 | hFD~=1,5e-8 fuer zentrale Differenzen passt nicht zur vorher erlaeuterten Groessenordnung epsilon^(1/3). | Skalierungsregel nennen; die im Python-Code verwendete Groessenordnung 1e-6 ist plausibler. |
| I.4, Aufgabe 2, Z. 479 | "Weiche Feder" beschreibt das bistabile Duffing-Beispiel unklar. | "Bistabiler Duffing-Oszillator mit Doppelmuldenpotential". |
| I.4, Phasenbild Panel A | Pfeilfeld gehoert zu c=0,8; zusaetzliche orange Kurve zu c=10. | Parameterzuordnung direkt in der Grafik kenntlich machen oder Panels trennen. |
| I.5, Leitfrage | Satzbau bei "Zwischensteigungen im Schrittverfahren zweiter und vierter Ordnung" ist schwer lesbar. | "Wie entstehen aus mehreren Zwischensteigungen Verfahren zweiter und vierter Ordnung?" |
| I.5, Energiepassagen | Dieselbe Einschraenkung wird mehrfach in langen Absaetzen wiederholt. | Vollstaendige Begruendung einmal; Merksatz kurz und mit Rueckverweis. |
| I.6.4, Loesung | Strikte Schranke unter 1 wird auch am Rand suggeriert. | Inneres Intervall und Randwert 1 getrennt nennen. |
| I.8, Z. 139 | (g, TB*g_dot) wird dimensionslos genannt, obwohl beide Komponenten m^(2) haben. | Durch ell^(2) skalieren oder "einheitlich skalierter Residualvektor" mit Einheit m^(2) schreiben. |
| I.8, Z. 289--291; Loesung I.8.2, Z. 179 | Projektionsfaktor (q^(T)w)/(q^(T)q) erhaelt m/s. | Faktor hat 1/s; erst das Produkt mit q hat m/s. |
| I.8, Z. 239 | "Position/Geschwindigkeit exakt" ueberschaetzt RATTLE. | Positions- und Geschwindigkeitsbindungen werden erfuellt; Bahn und Phase behalten Diskretisierungsfehler. |
| I.8, Z. 406 | "unreduzierte Index-1-Formulierung" widerspricht der erlaeuterten Reduktion. | "Auf Index 1 reduzierte, unstabilisierte Formulierung". |
| I.9, Z. 177 | Der Nenner "divergiert" beim Tangentialkontakt. | Nenner geht gegen null; der Quotient kann bei nicht kompensierendem Zaehler unbeschraenkt wachsen. |
| I.10, Z. 362 | Gitter-Spektralskalierung wird ohne Qualifikation als Steifigkeit bezeichnet. | Diffusive Eigenwertskala, Advektionsskala und explizite Schrittweitenrestriktion unterscheiden. Reine Advektion ist nicht automatisch dissipativ steif. |

Die hier zusammengefassten Fundstellen sind durch die Kapitelquellen im Quellenmanifest und durch den Teilbericht I.6--I.10 belegbar. Es handelt sich nicht um eine vollstaendige orthografische Korrektur jedes Satzes.

## 8. Bereits bekannte, erneut bestaetigte Punkte: Einfuehrung und Neural Operators

Die folgenden Themen waren bereits im Review von Band I--III enthalten und zaehlen nicht als neue Funde dieses Tiefenreviews.

### Einfuehrung: falsche Kausalitaet zwischen Kleinwinkelfehler und Loesungsdarstellung

Im Vorwort, Z. 11, wird die abnehmende Genauigkeit der Kleinwinkelformel mit der fehlenden elementaren Loesung des nichtlinearen Pendels erklaert. Der Modellunterschied entsteht aus **sin phi~=phi**. Die Art, in der die exakte Loesung dargestellt werden kann, ist dafuer nicht die Ursache. "Volle Physik" bezeichnet ausserdem ein idealisiertes Pendelmodell zu umfassend.

Die anschliessende Aussage in Z. 21, nichtlineare, gekoppelte oder verteilte Systeme haetten grundsaetzlich keine geschlossenen elementaren Loesungen, ist zu absolut. Schon einfache nichtlineare separierbare Gleichungen und lineare gekoppelte Systeme liefern Gegenbeispiele. Zweckmaessiger ist eine Aussage ueber haeufig fehlende oder praktisch unhandliche Formeln.

**Vorschlag fuer einen fachlich praeziseren Einstieg:**

> Bei kleinen Auslenkungen laesst sich die Pendelgleichung durch sin phi~=phi linearisieren. Dadurch entsteht eine einfache Formel fuer die Periodendauer. Mit wachsendem Startwinkel wird diese Modellvereinfachung ungenauer: Fuer ein ideales Pendel von einem Meter Laenge steigt die Periode von etwa 2,007 s bei 5 deg auf etwa 2,153 s bei 60 deg. Das nichtlineare Modell besitzt weiterhin eine exakte Referenz ueber ein elliptisches Integral. Die Abweichung der Kleinwinkelnaeherung von diesem Modell ist ein Modellunterschied; die Abweichung einer numerischen Rechnung von der Referenz desselben Modells ist ein numerischer Fehler.
>
> Viele technische Modelle lassen sich nicht mit einer einfachen, praktisch auswertbaren Loesungsformel behandeln. Numerische Verfahren berechnen dann Naeherungen fuer klar benannte Zielgroessen. Ihre Qualitaet beurteilen wir mit Referenzen, Konvergenzpruefungen und Fehlerbudgets. Ob das zugrunde liegende Modell das reale Experiment angemessen beschreibt, wird davon getrennt durch den Vergleich mit geeigneten Messdaten geprueft.

Die Periodenwerte wurden im Tiefenreview unabhaengig ueber die AGM-Darstellung des elliptischen Integrals nachgerechnet.

### I.3: Ableitung einer rationalen Funktion am Pol

Die Begruendung in Z. 305 spricht von verdoppelter Polordnung. Ein Pol der Ordnung m wird beim Ableiten zu einem Pol der Ordnung **m+1**. Die Nicht-Elementaritaet der Gaussfunktion-Stammfunktion bleibt richtig; der Beweisschritt ist zu berichtigen und der verwendete Liouville-Schluss sauber zu formulieren.

### I.6: Dense Output liefert Werte an beliebigen Zeitpunkten

Die Leitfrage in Z. 11 verspricht "beliebig genaue Messwerte". Dense Output liefert approximierte Loesungswerte an beliebig waehlbaren Zwischenzeitpunkten. Ihre Genauigkeit haengt vom Schritt, von der Integrationsmethode und vom Interpolanten ab. Es sind ausserdem berechnete Werte, keine Messwerte.

**Ersatz:** "... und zwischen den Schrittgrenzen Loesungswerte an frei waehlbaren Zeitpunkten mit kontrolliertem Interpolationsfehler bereitstellen?"

### I.10: Neural Operators fachlich genauer einfuehren

Z. 212 beschreibt die Operatoridee grundsaetzlich zutreffend. Die pauschalen Millisekunden- und Garantieaussagen muessen eingeschraenkt werden. Theorie ueber Approximation von Operatorfamilien beziehungsweise Diskretisierungsfehler existiert unter Voraussetzungen [S7, S8]. Daraus folgt keine automatische Zuverlaessigkeitsgarantie fuer ein bestimmtes trainiertes Modell. Umgekehrt ist "keine Garantien" als allgemeine Aussage ueber die gesamte Methodenklasse falsch.

**Vorschlag fuer einen Ersatzabsatz:**

> Neural Operators approximieren parametrisierte Abbildungen zwischen Funktionenraeumen, etwa von einem Koeffizienten- oder Anfangsfeld auf ein Loesungsfeld. Trainiert wird mit endlich vielen diskret repraesentierten Beispielen; Auswertung und Genauigkeit haengen unter anderem von Architektur, Trainingsdaten, Aufloesung und Zielgroesse ab. Nach dem Training kann die Auswertung fuer wiederholte Anfragen deutlich guenstiger als eine neue numerische Loesung sein. Konkrete Laufzeiten und der wirtschaftliche Vorteil muessen einschliesslich Hardware, Aufloesung, Genauigkeit sowie amortisiertem Daten- und Trainingsaufwand gemessen werden.
>
> Fuer bestimmte Operator- und Architekturklassen gibt es Approximations- und Fehleraussagen unter angegebenen Voraussetzungen. Diese ersetzen nicht die Pruefung des tatsaechlich trainierten Modells im vorgesehenen Einsatzbereich. Dazu gehoeren unabhaengige Testfaelle, physikalische und anwendungsbezogene Zielgroessen sowie Pruefungen ausserhalb der Trainingsverteilung. Wo es der Anwendungszweck verlangt, koennen Unsicherheitsbewertung und ein definierter Rueckfall auf einen ueberprueften Solver ergaenzt werden.

PINNs und Neural Operators sollten dabei als unterschiedliche, teilweise kombinierbare Ansaetze vorgestellt werden; ein Neural Operator muss nicht ausschliesslich datengetrieben trainiert werden. Der unmittelbar davor stehende QSS-Absatz sollte Laufzeitgewinne ebenfalls an Kopplungsstruktur, Quantisierung, Ereignisrate und gemessene Kosten binden. Fuer diese Arbeiten wurde kein neuer Band-III-Trainingstest ausgefuehrt.

## 9. Empfohlene Korrekturreihenfolge

1. **Referenzen und Lehrcode:** Ausloeschungsgrafik korrigieren; Heun-Vertrag schliessen; Gleichgewichtsklassifikation skalenbewusst machen; ULP-Demonstration durch den tatsaechlich erreichten Grenzfall ersetzen.
2. **Mathematische Aussagen:** Quadraturbudget, Newton-Residual und Konvergenzdiagnose, Radau-Voraussetzung, DAE-Aussagen, Saltationsrest und Airy-Rundung berichtigen.
3. **Aufgaben und Schnittstellen:** C01-Begriffe/Messmodell synchronisieren; RATTLE-Initialisierung und Guard-Isolierung dokumentieren; Einheit in I.8.2 und Begruendung in I.10.4 korrigieren.
4. **Didaktische Konsistenz:** Einfuehrung und NO-Absatz ersetzen; Bezeichnungen, Daempfungsparameter, Dense-Output-Sprache und P3-Liste abgleichen. Danach betroffene Zahlenbeispiele und die gezielten negativen Proben erneut ausfuehren.

Das sind konkrete Bearbeitungspakete; sie wurden im Rahmen dieses Reviewauftrags nicht in den Quelltext uebernommen. Es wurden keine Commits, Pull Requests oder oeffentlichen Review-Kommentare erzeugt.

## 10. Reproduzierbarkeit und Nachweise

Das begleitende ZIP enthaelt die exakten ausgefuehrten Listing-Auszuege, Quellhashes, Aufgaben- und Listing-Inventare, stdout-Protokolle, die begrenzten Gegenpruefungen, die ausgewaehlten Regressionstest-Ergebnisse und vier gepruefte Abbildungsansichten. Es enthaelt keine vollstaendige Kopie des Repositories und keine persoenlichen Schreibstilbeispiele.

Die Gegenpruefungen verwenden ueberwiegend `Fraction`, `Decimal` und elementare Referenzen, damit sie moeglichst unabhaengig von den zu pruefenden Solverpfaden bleiben. Aussagen ueber die Implementierung wurden zusaetzlich mit den tatsaechlichen Funktionen des fixierten Repository-Stands geprueft. Fuer die verwendeten Standardbibliotheks-Tests war keine pytest-Installation erforderlich. Die Reproduktionsaufrufe und Grenzen stehen in `README.md` des Pakets.

Der Review verwendet hoechstens zwei gleichzeitig arbeitende Agenten. Alle endgueltigen Befunde wurden vom Hauptreview konsolidiert; negative Gegenproben und Interpretationsgrenzen sind ausdruecklich getrennt.

## 11. Primaerquellen

- **[S1] ARGESIM, C01: Lithium Cluster Dynamics.** Offizielle Benchmark-Beschreibung, insbesondere Defektaggregate in Alkalihalogeniden: https://www.argesim.org/benchmarks/c01
- **[S2] Florian Judex u. a., MATHMOD 2006, Modellierung von Defektaggregaten und Lithiumdesorption.** Primaere Konferenzveroeffentlichung mit LiF-/F-Zentren-Kontext: https://www.argesim.org/fileadmin/user_upload_argesim/ARGESIM_Publications_OA/MATHMOD_Publications_OA/MATHMOD_2006_AR30/Sessions/PHYS/365_P_Florian_Judex.pdf
- **[S3] SUNDIALS IDA, Mathematical Considerations.** Konsistente Initialisierung, Index-1-Bedingung und Iterationsmatrix: https://sundials.readthedocs.io/en/latest/ida/Mathematics_link.html
- **[S4] SciPy, solve_ivp -- offizielle Dokumentation.** Lokale Fehlerschaetzung und Skalierung ueber atol/rtol; als fachliche API-Referenz verwendet, nicht als Behauptung ueber eine SciPy-Abhaengigkeit dieses Repositorys: https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html
- **[S5] Kong, Payne, Zhu und Johnson, Saltation Matrices: The Essential Tool for Linearizing Hybrid Dynamical Systems.** Primaere Veroeffentlichung, erste Sensitivitaet und Transversalitaet: https://arxiv.org/html/2306.06862v3
- **[S6] Hubbard und Lundell, A First Look at Differential Algebra.** Korollar 8.2 zur Riccati-Gleichung u'=t-u^(2): https://pi.math.cornell.edu/~hubbard/diffalg1.pdf
- **[S7] Kovachki u. a., Neural Operator: Learning Maps Between Function Spaces With Applications to PDEs.** JMLR 24, 2023: https://www.jmlr.org/papers/v24/21-1524.html
- **[S8] Primaerarbeit zu Diskretisierungsfehlern von Fourier Neural Operators.** https://arxiv.org/abs/2405.02221

Alle externen Quellen wurden am Reviewtag beziehungsweise im unmittelbar zugrunde liegenden Review vom selben Tag eingesehen. Die algebraischen Gegenbeispiele dieses Berichts sind eigene Nachrechnungen; Quellen werden fuer physikalischen Kontext, Definitionen und methodische Rahmenbedingungen verwendet.

### Zusaetzliche fixierte Quellen fuer die erneut bestaetigten Themen

- book/canonical/band1/00_frontmatter.tex: [main, Z. 11--23](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/00_frontmatter.tex#L11-L23) * [v12, Z. 11--23](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/00_frontmatter.tex#L11-L23)
- book/canonical/band1/00_frontmatter.tex: [main, Z. 45--54](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/00_frontmatter.tex#L45-L54) * [v12, Z. 45--54](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/00_frontmatter.tex#L45-L54)
- book/canonical/band1/ch03_mathematische_grundlagen.tex: [main, Z. 305](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch03_mathematische_grundlagen.tex#L305) * [v12, Z. 307](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch03_mathematische_grundlagen.tex#L307)
- book/canonical/band1/ch06_rk_adaptiv.tex: [main, Z. 11](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch06_rk_adaptiv.tex#L11) * [v12, Z. 13](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch06_rk_adaptiv.tex#L13)
- book/canonical/band1/ch10_pde_mol_auswahl.tex: [main, Z. 209--212](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band1/ch10_pde_mol_auswahl.tex#L209-L212) * [v12, Z. 211--214](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band1/ch10_pde_mol_auswahl.tex#L211-L214)
