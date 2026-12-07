> ASCII-Lesefassung. Das unveraenderte UTF-8-Original liegt in `original_reviews_utf8.zip`. Die Lesefassung ersetzt keine Originalevidenz; Unicode-Zeichen sind ausgeschrieben.

# ARGESIM Band II -- Tiefenreview von Mathematik, Implementierungen, Beispielen, Aufgaben und Text

**Datum:** 7. Dezember 2026. **Pruefgegenstand:** zwoelf kanonische Kapitel II.1--II.12 einschliesslich Vorwort, Mastereinbindung und aller 48 zugehoerigen Aufgaben/Musterloesungen. Dieser Bericht erweitert den vorangegangenen Gesamtueberblick; aeltere Befunde werden ausdruecklich als wiederbestaetigt gekennzeichnet.

## Ergebnis und Prioritaeten

Band II enthaelt zahlreiche nachvollziehbare Herleitungen und reproduzierbare Lehrbeispiele. Besonders die FSAL-Zaehlung, die Unterscheidung zwischen Endpunkt- und Messgitterfehler, die kleine RATTLE-Verifikation sowie die expliziten Referenzspuren sind brauchbar. Eine fachliche Freigabe als durchgehend verlaessliche Vorlage fuer produktionsreife Solver ist in diesem Stand jedoch nicht gerechtfertigt: Mehrere Algorithmen lassen notwendige Fehlerpfade offen, einige Beispiele stuetzen weitergehende Aussagen nicht, und Aufgaben-/Loesungswidersprueche bleiben bestehen.

Die hoechste Korrekturprioritaet haben die falsche lokale Zeitfortschreibung im QSS-Pseudocode und der fehlende Makrofortschritt im CMB-Grenzfall. Danach folgen die nicht weitergereichte EventBracket-Diagnose, die nicht erreichte GMRES-Ausgangstoleranz, IC-Fehldiagnosen, LIQSS-BDF-Iterations-/Aufwandsfehler und die belastbar falsche Interpretation des C++-RHS-Benchmarks. Diese Punkte benoetigen konkrete algorithmische oder textliche Aenderungen; reine sprachliche Glaettung reicht nicht.

### Fester Quellenstand

| Stand | Gepruefter Commit | Verwendung |
|---|---|---|
| `main` | `8957cd9029ee66ba9d1eb9c313633b455290eff0` | Vollstaendiger kanonischer Haupttext und Referenzcode |
| `rev/v12-visual-didactics` | `626456e6f2127167b7db0e244ca22726bf40cd48` | Vollstaendiger Kapitelvergleich, geaenderte Darstellungen und erneut ausgefuehrte Python-Listings |

Beide Branchkoepfe wurden ueber GitHub ueberprueft. Die Fundstellen sind an die Commits gebunden. Die Arbeitskopien wurden nicht geaendert. Die Beweisskripte, Compilerartefakte und Berichte liegen ausserhalb der Checkouts.

### Tatsaechliche Pruefabdeckung

| Bereich | Ergebnis und Grenze |
|---|---|
| Haupttext | Alle zwoelf Kapitel und die Einleitung gelesen; Formeln, Algorithmen, Handbeispiele und Grenzen geprueft |
| Uebungen | Alle 48 Aufgaben und alle 48 zugeordneten Loesungen einzeln geprueft; vollstaendige Matrizen weiter unten und im Nachweispaket |
| Python-Listings | `main`: 12 von 13 Bloecken laufen; ein als Python gesetzter API-Auszug ist nicht eigenstaendig ausfuehrbar. v12: 12 von 12 laufen; dort wurde der problematische Auszug durch mathematischen Pseudocode ersetzt |
| Weitere Python-Nachweise | Zehn kleine Lehrlabore ausgefuehrt; 50 relevante bestehende Unittests bestanden; gezielte Gegenproben auf beiden Quellstaenden |
| C++ | Alle vier genannten Programme mit GCC 14.2, C++20, `-O2 -Wall -Wextra -Werror` kompiliert; begrenzte Self-/Verify-Laeufe bestanden. Zusaetzlicher unabhaengiger DST-I-/Poisson-Test fuer Radix-2- und Bluestein-Pfade |
| Performance | Messmethoden, Zaehlgroessen, Originaldaten und kleine Funktionslaeufe geprueft; keine neue grosse Skalierungsstudie oder reproduzierte Hardware-Leistungszusage |
| Bilder | Inhaltliche Bildaussagen in den Kapiteln mitgeprueft, etwa das C19R-Sparsity-Muster. Die vollstaendige visuelle Einzelpruefung saemtlicher Abbildungen und Bildunterschriften aller Baende wird separat dokumentiert |
| Bibliographie / andere Anhaenge | Verwendete Primaerquellen gezielt abgeglichen; vollstaendige systematische Pruefung separat. Die Band-II-Loesungen aus Anhang E sind bereits vollstaendig Bestandteil dieses Berichts |

**Interpretation der Nachweise:** Ein bestandener Listinglauf bestaetigt nur dessen tatsaechlich ausgefuehrte Assertions und Ausgaben. Eine bestandene Gegenprobe bedeutet, dass die beschriebene Schwachstelle reproduziert wurde. "Gelesen" und "ausgefuehrt" sind im Inventar getrennte Angaben. Aussagen ueber globale Konvergenz, allgemeine Deadlockfreiheit oder Modellvaliditaet folgen nicht aus einem einzelnen erfolgreichen Lauf.

## Kapiteluebersicht

| Kapitel | Wesentlicher Pruefgegenstand | Wichtigste Bewertung |
|---|---|---|
| II.1 | RHS-Vertraege, Negativproben, Python/C++ | Interfacebeispiel laeuft; Allokation/Ordnung vermischt; RHS-Benchmark wegoptimiert |
| II.2 | RK-Paare, FSAL, PI, dichte Ausgabe | Zaehlungen und Aufgaben stimmen; h_min-Pseudocode und volle Hermite-Ordnung praezisieren |
| II.3 | Implizite Solver, Newton, LU, GMRES | Folgeregler reproduziert; fehlende Randfaelle und zu starke Implementierungszuschreibungen |
| II.4 | DAE, IC, Baumgarte, RATTLE | Konkrete Pendelrechnung besteht; IC-Diagnose und allgemeiner Symplektizitaetssatz zu weit |
| II.5 | Brent, hybride Resets, C21, Saltation | Ball und direkter ULP-Test bestehen; Laufzeitdiagnosen und Kontakt-/Simultanvertrag lueckenhaft |
| II.6 | DEVS, Closure, HyperTime, Scheduler | Formale Konstruktion und Relaisrechnung schluessig; Queue und Koordinator vermischt |
| II.7 | QSS1--4, lokale Polynome, Fehlersaetze | Relevanter Pseudocodefehler; perturbierte Doppelwurzel, Meldungsrate und Versuchparameter korrigieren |
| II.8 | LIQSS/mLIQSS, CheQSS, BDF-Hybrid | Kleine Listings laufen; letzte Newton-Korrektur und RHS-Statistik fehlerhaft behandelt |
| II.9 | Kalender, Lazy Cancellation, Hierarchien | Gewoehnliche Spuren stimmen; exakte Grosszeiten, Kompaktifizierungsaufgabe und Kostenmodell begrenzen |
| II.10 | CMB, Time Warp, GVT, Lookahead | Mikro-Lookahead kann Makrofortschritt blockieren; Pruefsumme ist kein vollstaendiger Aequivalenznachweis |
| II.11 | D2Q9, Randbedingungen, Massenbilanz | Momenten-/Randwertaufgaben weitgehend korrekt; Ursache von Massendrift genauer zuordnen |
| II.12 | AoS/SoA, Skalierung, MMS, Halos | MMS und Adressrechnung stimmen; Karp--Flatt-Kausalschluss und Halo-Musterloesung korrigieren |

## Detailpruefung II.1--II.6

Die folgenden Befunde beziehen sich auf den kanonischen Haupttext und die unmittelbar referenzierten Kerne. Die angegebenen Gegenproben wurden auf beiden festen Quellstaenden ausgefuehrt. "P2" bezeichnet einen fachlich oder praktisch relevanten Korrekturbedarf; zusaetzliche redaktionelle Punkte stehen anschliessend separat.

### B2-01 * P2 * Einfuehrung: Allokationsfreiheit, semantische Reinheit und durchsetzbare API-Pruefungen trennen

**Fundstellen:** [book/canonical/band2/ch11_softwarearchitektur.tex:9--15 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch11_softwarearchitektur.tex#L9-L15); [book/canonical/band2/ch11_softwarearchitektur.tex:11--17 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch11_softwarearchitektur.tex#L11-L17); [book/canonical/band2/ch11_softwarearchitektur.tex:365--383 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch11_softwarearchitektur.tex#L365-L383); [book/canonical/band2/ch11_softwarearchitektur.tex:367--385 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch11_softwarearchitektur.tex#L367-L385); [argesim_benchmarks/ivp.py:31--95 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/ivp.py#L31-L95); [argesim_benchmarks/ivp.py:31--95 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/ivp.py#L31-L95).

Die Leitfrage behauptet, dynamische Heap-Allokation zerstoere sofort die Konvergenzordnung. Das ist mathematisch falsch: Eine RHS kann fuer jede Auswertung temporaeren Speicher anlegen und trotzdem genau dieselben Funktionswerte liefern. Die Gegenprobe mit einer Listen-allokierenden RHS erzeugt bitgleiche RK4-Zustaende zur Tupelvariante. Allokation betrifft hier Aufwand, Laufzeitschwankungen und Echtzeiteignung. Konvergenz und Adaptionslogik werden gefaehrdet, wenn verborgene Aenderungen die spaeteren Funktionswerte beeinflussen.

Auch "erzwingen ... Wertsemantik" geht ueber die tatsaechliche API hinaus. `InitialValueProblem` prueft unter anderem Zeiten, Dimensionen und endliche Werte; ein gueltig konstruierter zustandsbehafteter Callback liefert im Nachweis am identischen Argument nacheinander `(1,)` und `(2,)`. Ein eingefrorenes Dataclass-Objekt friert die Closure des Callbacks nicht ein. Der im Kapitel gezeigte Einzeltest ist eine nuetzliche Probe, kein allgemeiner Reinheitsbeweis.

**Korrektur:** "Die RHS muss bei gleichen Eingaben gleiche numerische Ergebnisse liefern. Der Konstruktor und `evaluate` pruefen numerische Schnittstellenbedingungen. Allokationsfreiheit ist eine zusaetzliche Anforderung zeitkritischer C++-Kerne." Diagnostische Zaehler, die nicht in die Modellwerte zurueckwirken, getrennt vom unerlaubten modellwirksamen Zustand besprechen.

**Nachweis:** counterchecks: allocation_does_not_change_order; rhs_purity_not_enforced.

### B2-02 * P2 * C++-RHS-Benchmark misst eine wegoptimierte Berechnung

**Fundstellen:** [argesim_benchmarks/kernels/rhs_vertrag.cpp:186--209 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/kernels/rhs_vertrag.cpp#L186-L209); [argesim_benchmarks/kernels/rhs_vertrag.cpp:186--209 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/kernels/rhs_vertrag.cpp#L186-L209); [book/canonical/band2/ch11_softwarearchitektur.tex:334--350 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch11_softwarearchitektur.tex#L334-L350); [book/canonical/band2/ch11_softwarearchitektur.tex:336--352 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch11_softwarearchitektur.tex#L336-L352).

`run_bench` verwendet in jeder Iteration denselben Zustand `(1.2,-0.4)`. Die Van-der-Pol-RHS ist autonom; das variierende Zeitargument beeinflusst das Ergebnis nicht. GCC 14.2 erzeugt mit `-std=c++20 -O2` fuer die Schleife lediglich Laden des volatilen Akkumulators, Subtraktion einer Konstanten, Rueckschreiben und Schleifenzaehler. Es gibt dort keine wiederholte Auswertung des nichtlinearen Terms. Der volatile Ausgabewert verhindert nicht die Vorabberechnung der konstanten RHS.

Damit ist die Buchzahl von rund 352 Millionen RHS-Auswertungen/s durch diesen Versuch nicht als RHS-Durchsatz belegt. Der Quelltext kompiliert dagegen mit den angegebenen Flags einschliesslich `-Wall -Wextra -Werror`, und sein Self-Check besteht. Es handelt sich um einen Fehler der Messmethode, nicht um einen festgestellten Fehler des RHS-Werts.

**Korrektur:** Eingabedaten zur Laufzeit bereitstellen und variieren, passende Optimierungsbarrieren an Ein- und Ausgabe setzen, den optimierten Code kontrollieren und den Schleifenaufwand gesondert berichten. Auch der Google-Benchmark-Leitfaden warnt davor, dass eine Barriere am Ergebnis die Berechnung eines bekannten konstanten Ausdrucks nicht zwingend erhaelt.

**Nachweis:** cpp_compile.json; rhs_vertrag.s, Schleife .L117; C++ self-check PASS.

### B2-03 * P2 * Adaptiver Pseudocode wiederholt einen unzulaessigen Schritt an h_min

**Fundstellen:** [book/canonical/band2/ch12_ode_solver_adaptiv.tex:233--250 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch12_ode_solver_adaptiv.tex#L233-L250); [book/canonical/band2/ch12_ode_solver_adaptiv.tex:235--252 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch12_ode_solver_adaptiv.tex#L235-L252); [argesim_benchmarks/solvers/embedded23.py:150--174 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/embedded23.py#L150-L174); [argesim_benchmarks/solvers/embedded23.py:150--174 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/embedded23.py#L150-L174).

Nach einer Ablehnung wird die kleinere Schrittweite wieder auf `h_min` geklemmt. Ist der Fehlertest bereits bei `h_min` verletzt, aendert sich kein Eingang des naechsten Versuchs. Die Pseudocodeschleife kann denselben abgelehnten Schritt bis zum Gesamtbudget wiederholen; sie liefert nicht die versprochene unmittelbare Diagnose. Das Problem betrifft ebenso einen verbleibenden Endabschnitt unterhalb der Mindestschrittweite, wenn dieser den Fehlertest nicht besteht.

Die echte RK23-Implementierung enthaelt den fehlenden Fehlerpfad: Fuer $y'=-y$, $h_0=h_{\min}=0.1$, $\mathrm{atol}=10^{-8}$ und $\mathrm{rtol}=10^{-14}$ meldet sie `IntegrationError` mit `min_step`-Diagnose. Dieser positive Vergleich verhindert, dass aus dem Pseudocodefehler faelschlich ein Kernsolverfehler gemacht wird.

**Korrektur:** Vor erneuter Planung pruefen, ob der verworfene Versuch noch verkleinert werden kann; andernfalls mit einer expliziten Toleranz-/Zeitaufloesungsdiagnose abbrechen. **Bereits im Gesamtbericht als F03 erfasst; erneut bestaetigt.**

**Nachweis:** counterchecks: rk23_min_step_actual_guard; vorheriger F03-Gegenversuch.

### B2-04 * P2 * Kubische Hermite-Ausgabe erhaelt nicht allgemein die volle RK45-Ordnung

**Fundstellen:** [book/canonical/band2/ch12_ode_solver_adaptiv.tex:157--186 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch12_ode_solver_adaptiv.tex#L157-L186); [book/canonical/band2/ch12_ode_solver_adaptiv.tex:159--188 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch12_ode_solver_adaptiv.tex#L159-L188).

Die Aussage, innere Nullstellen oder Wendepunkte liessen sich mit "voller Ordnung" aus der beschriebenen Hermite-Ausgabe bestimmen, braucht eine klare Einschraenkung. Kubische Hermite-Interpolation mit exakten Endwerten und Ableitungen hat im Allgemeinen einen Innenfehler $O(h^4)$. Das folgt bereits aus der exakten Loesung $y(t)=t^4$: Am Mittelpunkt des Schritts $[0,h]$ ist der Fehler $h^4/16$. Halbierung reduziert ihn um 16, nicht um 32. Genauere RK45-Endwerte beseitigen diesen Interpolationsfehler nicht.

Bei einer einfachen transversalen Ereignisnullstelle wird der Zustandsfehler durch die Steigung des Guards in einen Zeitfehler uebersetzt. Ein Ereignislokalisierer kann daher die niedrigere Ordnung der verwendeten dichten Ausgabe erben, selbst wenn Brent sehr genau arbeitet.

**Korrektur:** Ordnung der Endwerte, Ordnung der konkreten kontinuierlichen Erweiterung und Genauigkeit der skalaren Wurzelsuche getrennt angeben. Fuer den Hermite-Interpolanten das bereits korrekt hergeleitete $h^4$-Budget verwenden.

**Nachweis:** counterchecks: hermite_loses_fifth_order.

### B2-05 * P2 * Band-LU-Pseudocode benoetigt Pivotisierung oder einen einschraenkenden Matrixvertrag

**Fundstellen:** [book/canonical/band2/ch13_implizit_jacobi_linear.tex:154--165 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L154-L165); [book/canonical/band2/ch13_implizit_jacobi_linear.tex:156--167 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L156-L167); [argesim_benchmarks/solvers/embedded23.py:37--69 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/embedded23.py#L37-L69); [argesim_benchmarks/solvers/embedded23.py:37--69 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/embedded23.py#L37-L69).

Der als unmittelbar implementierbar angekuendigte Band-LU-Algorithmus dividiert durch $M_{kk}$, ohne Pivotwahl oder Nullpivotpruefung. Die invertierbare Bandmatrix $M=\begin{pmatrix}0&1\\1&1\end{pmatrix}$ mit Determinante $-1$ scheitert sofort. Sie ist auch als $M=I-h\gamma J$ eines gueltigen linearen ODE-Problems darstellbar. Invertierbarkeit allein reicht also nicht.

**Korrektur:** Eine passende Bandpivotisierung einschliesslich zusaetzlichem Fill-in und Permutation spezifizieren. Alternativ ausdruecklich auf eine Matrixklasse beschraenken, fuer die die verwendete pivotfreie Faktorisierung gerechtfertigt ist, und trotzdem unzulaessige Pivots diagnostizieren. Die echte dichte `_StageMatrix` pivotisiert bereits; dieser Befund betrifft den Bandalgorithmus im Text.

**Nachweis:** counterchecks: band_lu_zero_pivot.

### B2-06 * P2 * GMRES gibt trotz nicht erreichter Ausgangsgenauigkeit eine Korrektur zurueck

**Fundstellen:** [book/canonical/band2/ch13_implizit_jacobi_linear.tex:167--183 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L167-L183); [book/canonical/band2/ch13_implizit_jacobi_linear.tex:169--185 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L169-L185).

Der Ausgabe-Vertrag fordert $\|M\Delta Y-r_0\|_2\leq\eta\|r_0\|_2$. Nach maximal $m$ Arnoldi-Schritten wird jedoch in jedem Fall zurueckgegeben. Ein Neustart oder ein Nichtkonvergenzstatus fehlt. Gegenbeispiel: $M=\operatorname{diag}(1,2)$, $P=I$, $r_0=(1,1)^T$, $m=1$, $\eta=0.1$. Die bestmoegliche Korrektur im eindimensionalen Krylovraum ist $(0.6,0.6)^T$; das relative Residuum betraegt $1/\sqrt{10}\approx0.3162>0.1$.

Zusaetzlich muessen $\beta=0$ vor der Normierung sowie Arnoldi-Abbruchfaelle behandelt werden. Bei FD-Produkten verdient die Kontrolle des tatsaechlichen linearen Residuums besondere Aufmerksamkeit.

**Korrektur:** Rueckgabe `(delta, converged, residual, iterations)` oder definierte Ausnahme, tatsaechliches Residuum gegen den Ausgangsvertrag pruefen, Neustart und Gesamtbudget ergaenzen. Ein nicht erreichter Newton-Forcing-Term darf nicht stillschweigend als erfuellt gelten.

**Nachweis:** counterchecks: gmres_m_limit_not_converged.

### B2-07 * P2 * Beschriebene Newton-Daempfung stimmt nicht mit esdirk32 ueberein

**Fundstellen:** [book/canonical/band2/ch13_implizit_jacobi_linear.tex:209--211 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L209-L211); [book/canonical/band2/ch13_implizit_jacobi_linear.tex:211--213 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L211-L213); [argesim_benchmarks/solvers/embedded23.py:73--112 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/solvers/embedded23.py#L73-L112); [argesim_benchmarks/solvers/embedded23.py:73--112 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/solvers/embedded23.py#L73-L112).

Der C21-Absatz schreibt `esdirk32` ein gedaempftes Newton-Verfahren mit Neujacobi-Ausloesung zu und behauptet eine sicher eingehaltene Konvergenzrate $\theta_k<1$. Im Code wird dagegen pro Schrittversuch eine Jacobi-Matrix berechnet, fuer die impliziten Stufen gemeinsam faktorisiert und in jeder Iteration die volle Korrektur addiert. Es gibt keine Newton-Line-Search und keine Pruefung der behaupteten Rate. Scheitert der Versuch, kann die aeussere Integrationsschleife die Zeitschrittweite verkleinern.

**Korrektur:** "Vereinfachtes Newton mit gemeinsamem eingefrorenem Jacobian pro Schrittversuch; bei Nichtkonvergenz Ablehnung und kleinerer Zeitschritt." Eine bedingungslose Konvergenzgarantie entfernen. Daempfung der Newton-Korrektur und Reduktion der zeitlichen Schrittweite sind verschiedene Mechanismen. Die SUNDIALS-Dokumentation unterscheidet ebenfalls erfolgreiche Initialisierung, Line-Search-Versagen und Newton-Nichtkonvergenz.

**Nachweis:** Quelltextpruefung embedded23.py; SUNDIALS IDACalcIC-Rueckgabevertraege.

### B2-08 * P2 * C19R-Besetzungsmuster besitzt sechs statt fuenf Banddiagonalen

**Fundstellen:** [book/canonical/band2/ch13_implizit_jacobi_linear.tex:151--151 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L151-L151); [book/canonical/band2/ch13_implizit_jacobi_linear.tex:153--153 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L153-L153); [book/canonical/band2/ch13_implizit_jacobi_linear.tex:192--194 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L192-L194); [book/canonical/band2/ch13_implizit_jacobi_linear.tex:194--196 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L194-L196); [book/canonical/band2/ch13_implizit_jacobi_linear.tex:211--211 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L211-L211); [book/canonical/band2/ch13_implizit_jacobi_linear.tex:213--213 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch13_implizit_jacobi_linear.tex#L213-L213); [argesim_benchmarks/models/c19_groundwater.py:282--315 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/c19_groundwater.py#L282-L315); [argesim_benchmarks/models/c19_groundwater.py:282--315 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/models/c19_groundwater.py#L282-L315).

Die Zahl 176 wird mit dem Zustand und der FD-Schrittweite des Abbildungsgenerators reproduziert. Sie verteilt sich auf die sechs Spalten-Zeilen-Abstaende $-7,-2,-1,0,1,7$ mit Anzahlen $28,25,30,35,30,28$. Die zusaetzliche stromaufwaertige Kopplung entsteht durch die rekonstruierte Flussgroesse. Ein nichtperiodischer Fuenf-Punkte-Stern auf $7\times5$ besitzt dagegen nur $35+60+56=151$ Eintraege.

Die Bildunterschrift bezeichnet die reproduzierte 176er-Struktur ausdruecklich als fuenfdiagonal. Der spaetere Absatz erkennt die zusaetzliche $(i-2)$-Kopplung bereits richtig an; Text und Bildlegende widersprechen sich. Ebenso darf die Fuenffaerbungsregel des vereinfachten Operators nicht unveraendert auf den aktiven TVD-Operator uebertragen werden. Der konkrete Limiter verwendet die monotonisierte zentrale Steigung; die blosse Bezeichnung "Minmod" ist hierfuer ungenau.

**Korrektur:** Abbildung, Legende, Strukturprozente und Faerbungsbeispiel auf dasselbe diskrete Modell beziehen; das vereinfachte Fuenf-Punkte-Modell als eigenes Beispiel kennzeichnen.

**Nachweis:** counterchecks: c19_sparsity; generate_band2_figures.py, fig03.

### B2-09 * P2 * Fehlschlag der konsistenten Initialisierung beweist keine inkonsistente Vorgabe

**Fundstellen:** [book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex:255--270 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex#L255-L270); [book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex:257--272 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex#L257-L272); [book/canonical/appendices/appE_band2_p1_loesungen.tex:273--288 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appE_band2_p1_loesungen.tex#L273-L288); [book/canonical/appendices/appE_band2_p1_loesungen.tex:273--288 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appE_band2_p1_loesungen.tex#L273-L288).

Die Diagnose nach erfolgloser endlicher Line Search lautet "inkonsistente Vorgabe $x_0$". Das ist nicht ableitbar: Fuer $g(z)=z^2-1$, Start $z_0=0.001$ und $L_{\max}=1$ erhoehen sowohl der volle als auch der halbierte Newton-Schritt das Residuum deutlich, obwohl die regulaeren Loesungen $z=\pm1$ existieren. Auch ein singulaerer Jacobian an einem unzulaessigen Startschaetzwert beweist weder eine Faltstelle der Loesungsmenge noch einen hoeheren DAE-Index. Die Musterloesung II.4.2 erklaert diesen Unterschied bei $z_0=0$ sogar zutreffend.

Ausserdem fehlt nach Ausschoepfen von $K_{\max}$ ein expliziter Fehlerpfad. Der Pseudocode laeuft dann zum BDF-Schritt weiter, waehrend der erfolgreiche IC-Fall schon vorher zurueckkehrt; Initialisierung und Zeitintegration sind damit nicht sauber als zwei Routinen formuliert.

**Korrektur:** Numerische Nichtkonvergenz, singulaeren Start-Jacobian und nachgewiesene Modellinkonsistenz getrennt diagnostizieren. Kein Zeitschritt ohne erfolgreich erfuellten Initialvertrag. `IDACalcIC` dokumentiert entsprechende Konvergenz- und Line-Search-Fehler, keine pauschale Unloesbarkeitsbescheinigung.

**Nachweis:** counterchecks: ic_failure_not_inconsistency; SUNDIALS IDA Usage.

### B2-10 * P2 * RATTLE: Symmetrie allein beweist keine Symplektizitaet

**Fundstellen:** [book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex:127--146 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex#L127-L146); [book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex:129--148 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex#L129-L148); [book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex:300--307 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex#L300-L307); [book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex:302--309 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex#L302-L309).

Der allgemeine Abschnitt verwendet eine Kraft $F(q)$ und folgert aus den symmetrischen Halbschritten exakte Symplektizitaet. Dafuer braucht die klassische Aussage die Hamiltonsche Struktur, insbesondere eine Potentialkraft, eine geeignete Massenmatrix und regulaere holonome Bindungen sowie die passend geloesten Zwangsgleichungen. Ein symmetrischer Kick--Drift--Kick-Schritt fuer $F(q_1,q_2)=(-q_2,q_1)$ ist reversibel, aber nicht symplektisch. Im unabhaengigen rationalen Matrixnachweis ist bei $h=0.1$ die maximale Komponente von $M^TJM-J$ gleich 0.2000025. Dasselbe Beispiel kann auf der holonomen Ebene $q_3=0$ betrachtet werden.

Das konkrete ungedaempfte Schwerependel erfuellt die Potentialvoraussetzung. Seine Rueckwaertsprobe und Bindungsresiduen bestehen. Allerdings prueft der als "constraint & energy preservation" kommentierte Listingabschnitt nur das Bindungsresiduum; exakte Energieerhaltung waere fuer RATTLE auch nicht die allgemeine Aussage.

**Korrektur:** Voraussetzungen vor dem Symplektizitaetssatz nennen, reversible und symplektische Eigenschaften getrennt begruenden, Energieabweichung mit einer eigenen Messgroesse pruefen und als beschraenkt/approximativ beschreiben.

**Nachweis:** counterchecks: symmetric_kdk_not_symplectic_for_nonpotential_force; Listing II.4 PASS; McLachlan et al. 2014.

### B2-11 * P2 * C21: Faltstelle des Shockley-Asts wird als regulaere Schaltschwelle dargestellt

**Fundstellen:** [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:144--149 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L144-L149); [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:146--151 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L146-L151); [argesim_benchmarks/models/c21_state_events.py:1285--1342 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/c21_state_events.py#L1285-L1342); [argesim_benchmarks/models/c21_state_events.py:1285--1342 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/models/c21_state_events.py#L1285-L1342); [argesim_benchmarks/models/c21_state_events.py:1444--1505 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/c21_state_events.py#L1444-L1505); [argesim_benchmarks/models/c21_state_events.py:1444--1505 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/models/c21_state_events.py#L1444-L1505).

Der Text verbindet die Werte $z_*\approx0.306158\,\mathrm V$ und $b_{\mathrm{turn}}\approx0.280158\,\mathrm V$ mit dem wiederholt per Brent lokalisierten Umschalten. Die referenzierte Implementierung schaltet jedoch beim Eintritt mit $R_2i+u_C=0$ und beim Austritt mit $u_D=0$. Der Wert $z_*$ beschreibt die Faltstelle der algebraischen Kennliniengleichung, an der der niedrige Stromast endet; er ist kein entsprechender regulaerer Lock/Conduct-Guard. Fuer einen um $10^{-8}\,\mathrm V$ ueber $b_{\mathrm{turn}}$ liegenden Parameter meldet der Code ausdruecklich, dass kein niedriger Stromast existiert.

Die Shockley-Leitfaehigkeit $(I_S/U_T)e^{u_D/U_T}$ selbst ist stetig. Ein Sprung entsteht gegebenenfalls durch die definierte Umschaltmodellierung. Der Ausdruck "Durchbruchsschwelle" erklaert die hier verwendete Vorwaertskennlinie zusaetzlich ungluecklich.

**Korrektur:** Regulaeren Moduswechsel, kontinuierliche starke Leitfaehigkeitsaenderung und Verlust der algebraischen Astregularitaet separat erlaeutern. Den genannten 149 Schaltvorgaengen die tatsaechlich verwendeten Guards und Modellvariante zuordnen.

**Nachweis:** counterchecks: c21_fold_is_not_switch_guard; actual StateEvent definitions.

### B2-12 * P2 * EventBracket-Garantie endet vor der hybriden Ereignisaufzeichnung

**Fundstellen:** [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:73--81 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L73-L81); [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:75--83 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L75-L83); [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:269--276 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L269-L276); [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:271--278 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L271-L278); [argesim_benchmarks/hybrid.py:228--232 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/hybrid.py#L228-L232); [argesim_benchmarks/hybrid.py:228--232 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/hybrid.py#L228-L232); [argesim_benchmarks/hybrid.py:416--428 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/hybrid.py#L416-L428); [argesim_benchmarks/hybrid.py:416--428 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/hybrid.py#L416-L428).

Die eigenstaendige `brent_bracketed`-Funktion behandelt den ULP-Grenzfall korrekt. Die hybride Laufzeit ruft dagegen `brentq` ohne `return_bracket=True` auf der normierten Schrittkoordinate auf und legt anschliessend nur einen gerundeten skalaren Ereigniszeitpunkt ab. Eine Aufloesungsdiagnose oder eine Zeitklammer kommt im `HybridEventRecord` nicht an.

Der oeffentliche Gegenversuch startet bei $10^8$ Sekunden und setzt die Nullstelle genau zwischen zwei benachbarte Maschinenzeiten. Bei angefordertem `event_tolerance=1e-12` betraegt der unvermeidliche Zeitfehler mindestens $7.45058\cdot10^{-9}$ Sekunden; die Laufzeit fuehrt den Reset aus und liefert kein Feld fuer die Aufloesungsverletzung. Das ist mit der isoliert richtigen Brent-Demonstration nicht abgedeckt. Derselbe Toleranzparameter wird ausserdem als Guardwert-Schwelle und als dimensionslose Toleranz in $\theta$ verwendet; eine physikalische Sekunden-Garantie folgt daraus nicht ohne Umrechnung mit der Schrittlaenge und Guard-Skalierung.

**Korrektur:** Zeit- und Guardtoleranzen trennen, die Zeitklammer bis zum Hybridresultat erhalten oder eine explizite Aufloesungsdiagnose liefern. Die Einleitung soll den tatsaechlich zugesagten Vertrag beschreiben.

**Nachweis:** counterchecks: hybrid_does_not_propagate_event_bracket; standalone ULP tests PASS.

### B2-13 * P2 * Hybrid-Runtime: Streifkontakt und gleichzeitige Treffer benoetigen einen engeren Vertrag

**Fundstellen:** [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:9--10 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L9-L10); [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:11--12 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L11-L12); [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:89--100 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L89-L100); [book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex:91--102 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex#L91-L102); [argesim_benchmarks/hybrid.py:197--234 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/hybrid.py#L197-L234); [argesim_benchmarks/hybrid.py:197--234 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/hybrid.py#L197-L234); [argesim_benchmarks/hybrid.py:237--264 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/hybrid.py#L237-L264); [argesim_benchmarks/hybrid.py:237--264 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/argesim_benchmarks/hybrid.py#L237-L264).

Die Extrema-Teilung verbessert die Suche nach mehreren gerichteten Durchgaengen eines Koordinatenguards. Sie macht den Solver jedoch nicht zu einem allgemeinen Kontaktisolierer. Extrema mit Guardbetrag innerhalb der Toleranz werden aus der Teilpunktliste entfernt. Beim exakt darstellbaren Test $q(t)=(t-0.5)^2$ erkennt `StateThreshold(0)` folglich kein Ereignis. Das passt zur API-Beschreibung "directed zero crossing", muss aber mit der Leitfrage "ohne Streifkontakte ... zu uebersehen" in Einklang gebracht werden.

Bei gleichen Trefferzeiten waehlt `min` den ersten Kandidaten. Zwei aktive gleichgerichtete Schwellen am selben Zustandswert mit protokollierenden Identitaetsresets liefern im Nachweis nur das erste Ereignis; am Neustart ist die zweite Schwelle durch die halboffene Konvention nicht mehr scharf. Das ist keine implementierte konfluent-semantische Behandlung eines Ereignis-Bags. Ob Prioritaet, Konfliktdiagnose oder kombinierter Reset richtig ist, haengt vom Modell ab.

**Korrektur:** Kontaktbegriff und Kreuzungsbegriff trennen, Grenzen allgemeiner Callbacks nennen und eine explizite Politik fuer simultane Guards festlegen. Superdichte Zeitstempel allein loesen den Konflikt nicht.

**Nachweis:** counterchecks: tangency_not_detected; simultaneous_hybrid_events_need_conflict_policy.

### B2-14 * P2 * Sequential Scheduler, Parallel-DEVS-Koordinator und Beweisversuch sind vermischt

**Fundstellen:** [book/canonical/band2/00_frontmatter.tex:13--17 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/00_frontmatter.tex#L13-L17); [book/canonical/band2/00_frontmatter.tex:13--17 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/00_frontmatter.tex#L13-L17); [book/canonical/band2/ch16_des_devs_kopplung.tex:195--217 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch16_des_devs_kopplung.tex#L195-L217); [book/canonical/band2/ch16_des_devs_kopplung.tex:197--219 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch16_des_devs_kopplung.tex#L197-L219); [book/canonical/band2/ch16_des_devs_kopplung.tex:243--264 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch16_des_devs_kopplung.tex#L243-L264); [book/canonical/band2/ch16_des_devs_kopplung.tex:245--266 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/band2/ch16_des_devs_kopplung.tex#L245-L266); [nsa_devs/scheduler.py:141--182 (main)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/nsa_devs/scheduler.py#L141-L182); [nsa_devs/scheduler.py:141--182 (v12)](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/nsa_devs/scheduler.py#L141-L182).

Der Algorithmus entnimmt zunaechst ein Ereignis und fuehrt dessen Handler aus. Danach beginnt ein als weiterer Schleifenschritt notierter Parallel-DEVS-Collect/Transition-Block mit `H[0]`. Als woertlich ausfuehrbare Schleife kann dies bereits mutierten Zustand verwenden, den ersten Sender aus der Collect-Menge verlieren oder nach dem letzten Pop auf einen leeren Heap zugreifen. Collect-before-transition muss eine alternative, vollstaendige Koordinatorschleife sein.

`DesScheduler` ist tatsaechlich eine deterministische sequentielle Callback-Queue. Das Zwei-Geber-Listing besteht auch ohne Bags: Der zweite `flush` am gleichen Zeitstempel hat $\Delta t=0$ und integriert den voruebergehenden Differenzwert nicht. Damit beweist das Listing die dortige Integrationsinvariante, aber keine allgemeine Parallel-DEVS-Konfluenz. Ein gleichzeitig aufgerufener Beobachter sieht in der Gegenprobe bei vertauschter Einfuegefolge `[1,0]` beziehungsweise `[-1,0]`.

**Korrektur:** Den formal plausiblen Closure-under-Coupling-Beweis beibehalten, generische Queue und atomaren/gekoppelten Simulator ausdruecklich unterscheiden und Collect/Transition als eigenen ausfuehrbaren Algorithmus darstellen. In der Einfuehrung den Fehler durch kuenstlichen positiven Zeitvorschub beschreiben; sequentielle Verarbeitung allein zerstoert weder reelle Zeit noch Kausalitaet.

**Nachweis:** counterchecks: des_queue_not_pdevs_coordinator; Listing II.6 and scheduler tests PASS.

### Zusaetzliche redaktionelle Praezisierungen

| Stelle | Korrektur |
|---|---|
| II.1 / C++-Dateikopf | rhs_vertrag.cpp bezeichnet das Residuum als index-2; die Positionsbindung des kartesischen Pendels ist in dieser Form index-3. Kommentar an die bereits korrekte Kapitelklassifikation anpassen. |
| II.2 / DP-Matrix | Beim ausgeschlossenen k2-Beitrag ist eine Zeile der Stufen-zu-Polynom-Matrix gemeint; "Spalte" ist in der erlaeuterten Orientierung ungenau. |
| II.3 / Radau | I(x)I-hA(x)J als Matrix des vereinfachten Newton-Verfahrens mit gemeinsam eingefrorenem J kennzeichnen. Exaktes Newton besitzt im Allgemeinen unterschiedliche Stufen-Jacobians. Das ist eine Wiederholung des Band-I-Befunds. |
| II.3 / BDF | L-Stabilitaetsaussagen nicht pauschal auf BDF beliebiger Ordnung ausdehnen; die spaeter im Kapitel korrekt genannten A(alpha)-Sektoren schon in den einleitenden Kurzsaetzen beruecksichtigen. |
| II.5 / Brent-Handspur | Fuenf Funktionsauswertungen bis zu einem Fehler von 3.49e-5 werden mit rund 40 Bisektionsschritten verglichen; 40 passt zu etwa 1e-12, nicht zum gleichen Fehlerziel. Gleiche Genauigkeit und Zaehlkonvention vergleichen. |
| II.5 / ULP-Bildsprache | 10^8 liegt innerhalb einer Binade; dort sind die unmittelbaren Abstaende nach links und rechts gleich. Asymmetrisches ULP-Spacing tritt z. B. bei 2^k auf. Die Abbildungstexte muessen diese zwei Beispiele auseinanderhalten. |
| II.6 / Zeitbegriffe | Mathematische reelle Zeit, binary64-Darstellung, rationale Makrozeit und lexikografische Mikroordnung konsequent unterscheiden. "Halbringartig" sollte ohne definierte Addition/Multiplikation entfallen. |
| Vorwort / Abhaengigkeiten | Die pauschale Aussage, alle gezeigten Python-Verfahren seien im Standardbibliothek-Kern ausfuehrbar, ist fuer solve_dae mit CasADi/NumPy unzutreffend. Die sechs unmittelbar abgedruckten ersten Listings laufen dagegen ohne diese Backend-Nutzung. |

### Alle 24 Aufgaben II.1--II.6 und zugehoerigen Loesungen

Jede Aufgabe und ihre Loesung wurde gelesen und mathematisch bzw. anhand des Schnittstellenvertrags geprueft. Die nachfolgenden Zahlen wurden unabhaengig gegengerechnet; die vollstaendigen Rechengroessen stehen in `counterchecks_main.json` und `counterchecks_v12.json`. Entwurfsfragen werden als Vertragspruefung ausgewiesen, nicht als numerischer Beweis.

| Aufgabe | Gepruefter Kern und Ergebnis | Urteil |
|---|---|---|
| II.1.1 | Ausnahmen bei NaN, Zeitintervall und RHS-Dimension; RK4-Budget 4.266702*10^(-8). | Richtig; Reinheit ist keine Konstruktorpruefung. |
| II.1.2 | Vier BS32-Stufen, Zustand (0.87708333, -0.46281250), Zaehler 4 vor Wiederholung. | Rechnung und Erklaerung richtig. |
| II.1.3 | lambda=9.288 s^(-2); a=(-5.5728, -2.3796); lambda_dot=-21.1896 s^(-3). | Richtig; Grenzen von span/AllocGuard gut benannt. |
| II.1.4 | AcceptedStepRecord/Observer, FSAL- und Fehlerschaetzerdaten, Trennung akzeptierter und verworfener Versuche. | Schluessiger Entwurf; numerische Reinheit praezisieren, siehe B2-01. |
| II.2.1 | DP54-FSAL: 289 statt 336 Aufrufe; BS32 liefert bei h=1 zwei gleiche Schaetzer 1/3 trotz wahrem Fehler 0.034546. | Richtig. |
| II.2.2 | h_neu=0.142640 s; PI-Faktor 1.033829; naechster Schritt 0.147466 s. | Richtig; Fehlerspeicher bei Ablehnung bleibt unveraendert. |
| II.2.3 | Hermite-Maximum 368/243 bei 4/9; Intervalle [-11/64,13/64] und [-9/64,7/64]; eindeutige Wurzel 1/4. | Richtig. |
| II.2.4 | Mittelpunktfehler ca. 3.773*10^(-6) <= 4.167*10^(-6); Groenwall-Huelle ueber Defekt. | Rechnung richtig; exakte Enddaten sind Voraussetzung. |
| II.3.1 | Volles Newton: 13/21, Residuum 1/441; eingefroren: 17/27, Residuum 19/729. | Richtig; der Band-I-Zahlenfehler ist hier nicht vorhanden. |
| II.3.2 | Variable BDF2-Gewichte (5/3,-3,4/3), exakte Ableitung 3; Sprungfehler 7/6; Neustart 1.0095 m/s. | Richtig. |
| II.3.3 | Fuenffaerbung des nichtperiodischen Fuenf-Punkte-Sterns; asymptotischer Quotient 4225. | Richtig unter dem ausdruecklich vereinfachten Stencil. |
| II.3.4 | Radau-Innenfehler h^(4)/320, exakter Endpunkt; Maximum der nichtnormalen Verstaerkung sqrt65/2 bei n=1. | Richtig. |
| II.4.1 | RC-Startstrom 0.002 A, Ableitung 2 V/s; Jacobi-Determinante -2; impliziter Schritt. | Richtig. |
| II.4.2 | Newton ab 0.25: volle Korrektur 2.125 verworfen, halbierte 1.1875 akzeptiert. | Richtig; widerspricht der zu pauschalen Algorithmusdiagnose B2-09. |
| II.4.3 | Jordan-System: RK4-Matrix und Fehlerverlauf; Euler am Stabilitaetsrand waechst polynomial. | Richtig; Skalierung und nichtnormale Wirkung nachvollziehbar. |
| II.4.4 | Sensorhuelle epsilon/(1-epsilon); zulaessiger RATTLE-Schritt h<sqrt(2ell/g). | Richtig; obere Schranke ist bei strenger Ungleichung ein Supremum. |
| II.5.1 | Ball: Scheitel (0.5 s,0.25 m), q(1.25)=-0.3125 m; erlaubter Guardfehler 4 microm. | Richtig. |
| II.5.2 | ulp(2^(30))=2^(-22) s; EventBracket zwischen direkten Nachbarn. | Direkter Solver reproduziert die Loesung. |
| II.5.3 | Sekante 4/3; IQI 149/105; Stoss t=1 s, Impuls 1, Energie 0.34 J, Oeffnungsrate +0.6. | Richtig. |
| II.5.4 | Geschwindigkeitsschwellen 0.004429 und 0.00073575 m/s; Resetbudget 2.0444*10^(-14) m/s. | Richtig; starres 0.01-m/s-Limit verletzt beide Budgets. |
| II.6.1 | Drei binary64-Zeitpunkte kollabieren; rationale Makrozeiten und zwei Mikroschritte bleiben streng geordnet. | Richtig. |
| II.6.2 | Meldungen bei k/4; kuenstliches Deltatau=0.05 erzeugt +/-0.0125 Zustandsfehler. | Richtig; positiver kuenstlicher Zeitvorschub ist entscheidend. |
| II.6.3 | Drei Relais: Ausgabemikroschritte 2,4,6; Endpayload 8; Pruefsumme 566319429. | Direkt reproduziert. |
| II.6.4 | Mikro-Zeno-Folge; Budgetabbruch; positive untere Verzoegerung auf jedem Kopplungszyklus. | Hinreichende Bedingung samt Grenzen richtig erklaert. |

### Positive Ausfuehrungsnachweise fuer II.1--II.6

Alle sechs Original-Pythonbloecke laufen unveraendert auf `main` und v12. Die Ausgaben reproduzieren unter anderem RK23 31/2 akzeptierte/verworfene Schritte und 100 RHS-Aufrufe, RK45 5/1 und 37; im steifen Vergleich 311/43/43 akzeptierte Schritte sowie 1909/524/420 RHS-Aufrufe. RATTLE liefert ein maximales Bindungsresiduum von 4.44*10^(-16) und einen Rueckkehrfehler von 1.22*10^(-15). Das Balllisting meldet 56 Kontakte und den Ruhewechsel bei 7.874510841 s. Die Relaiskette liefert die Buchpruefsumme 1485741501.

Die drei zusaetzlich ausgefuehrten Lehrlabore `rk_adaptiv.py`, `folgeregler.py` und `saltation.py` bestehen. Der Folgeregler reproduziert bei h=1 ms den Radau-Knotenfehler 4.508713*10^(-5) gegenueber dem Messgitterfehler 5.791231*10^(-4); bei h=0.1 ms sinkt der Messgitterfehler auf 9.889026*10^(-8). Diese Gegenueberstellung ist fachlich hilfreich und korrekt.

50 bestehende, gezielt ausgewaehlte Unittests bestehen: Wurzelsuche (4), Hybridruntime (9), HyperTime (3), Scheduler (13), Relais (7), embedded23 (10) und DAE (4). Das belegt die getesteten Pfade; insbesondere deckt ein bestandener Zeno-Balltest weder allgemeine Streifkontakte noch simultane Reset-Konflikte oder die Weitergabe einer EventBracket-Diagnose ab.

# Tiefenreview Band II.7--II.12

Stand: 7. Dezember 2026. Teilbericht fuer die Zusammenfuehrung mit II.1--II.6.

## 1. Ergebnis und Pruefgrenze

Die sechs Kapitel enthalten viele sorgfaeltige Herleitungen und sinnvolle Gegenbeispiele. Besonders gut sind die Einschraenkungen der hoeherordentlichen LIQSS-Praediktoren, die Behandlung nichtnormaler linearer Systeme, die Unterscheidung konsistenter skalarer Taylor-Neustarts von den allgemeinen QSS-Implementierungen und die Unterscheidung notwendiger von hinreichenden LBM-Stabilitaetsbedingungen. Die neuen v12-Einstiege machen den Zugang verstaendlicher. In diesem Kapitelbereich gibt es keine Darstellung neuronaler Operatoren; eine Aussage zur NO-Einfuehrung ist daher nicht Gegenstand dieses Teilberichts.

Es bleiben jedoch konkrete Fehler in Pseudocode, Musterloesungen, Benchmarkparametern und Implementierungsvertraegen. Der schwerste neue didaktische Befund ist die verlorene lokale Zeitbasis im sparsamen QSS-Pseudocode. Die wichtigsten neuen Implementierungsbefunde betreffen CMB mit ausschliesslich mikroskopischem Lookahead sowie die Konvergenzkontrolle und Arbeitszaehlung von LIQSS-BDF. Fuer diese Faelle liegen kleine reproduzierbare Gegenproben auf beiden Quellstaenden vor. Erfolgreich ausgefuehrte Standardbeispiele widerlegen diese Gegenbeispiele nicht.

**Revisionen:**

- main: `8957cd9029ee66ba9d1eb9c313633b455290eff0`.
- v12: `626456e6f2127167b7db0e244ca22726bf40cd48`.

**Tatsaechlich geprueft:**

- Alle sechs kanonischen Haupttexte II.7--II.12 vollstaendig, einschliesslich Formeln, Algorithmen, Handbeispielen, Aufgaben, Bildunterschriften und sprachlicher Einordnung.
- Alle 24 zugehoerigen Aufgaben und Musterloesungen vollstaendig. Jede Aufgabe hat einen eigenen Status mit einer konkreten Kontrolle in `exercise_review.json` und `exercise_review.csv`.
- Alle sieben Pythonbloecke auf main und sechs auf v12 unveraendert aus dem Haupttext extrahiert und separat ausgefuehrt. Ergebnis: main sechs erfolgreiche Programme und ein nicht eigenstaendig ausfuehrbarer API-Auszug; v12 sechs erfolgreiche Programme.
- Vollstaendige Quelllektuere der QSS-Implementierungen `qss.py`, `advanced_qss.py`, `mixed_qss.py`, `backward_qss.py`, `_polynomial.py`, von `nsa_devs/{pdes,calendars,hypertime}.py`, `parallel.py`, der beiden C++-Dateien `cavity_d2q9.cpp` und `calendar_bench.cpp` sowie der sieben ausgewaehlten kleinen Labore.
- Im umfangreicheren CP2-Modul gezielt die D2Q9-Referenz und parallele Kollisions-/Streamingstruktur, Zeilen 1--380; im umfangreicheren M3-Treiber gezielt `run_qss_vs_classical_scaling`, insbesondere Zeilen 493--530. Keine vollstaendige Pruefung der uebrigen Modelle und Experimente dieser Dateien.
- Die sieben kleinen Labore ME07--ME12 und `beispiele/qss_devs.py` unveraendert ausgefuehrt, jeweils Exitcode 0. Die Laborprogramme enthalten selbst kleine fest begrenzte Versuchsreihen; keine zusaetzlichen Groessenstudien wurden gestartet.
- 14 gezielte Nachweisgruppen in `targeted_checks.py`, jeweils auf main und v12. Mehrere Gruppen enthalten eine Gegenprobe und eine positive Kontrolle. Das sind keine 14 vollstaendigen Solververifikationen.

**Nicht durchgefuehrt:** C++-Builds und native Ausfuehrungen in diesem Teilreview, grosse CFD-Laeufe, M3-Neumessungen, vollstaendige Benchmarks, PDF-Builds, vollstaendige visuelle Figurenabnahme oder Vollpruefung saemtlicher Repositorytests. In den C++-Dateien erfolgte Quellreview. Die umfangreichen Laufzeittabellen wurden nicht neu vermessen. Die visuelle Figurenabnahme gehoert zum spaeteren Gesamtauftrag.

### Fundstellenkonvention

Alle Dateipfade sind relativ zur jeweiligen Repositorywurzel. Die Kapitelabkuerzungen stehen fuer:

| Kuerzel | Pfad |
|---|---|
| K17 | `book/canonical/band2/ch17_qss_hoeherer_ordnung.tex` |
| K18 | `book/canonical/band2/ch18_liqss_stiff_qss.tex` |
| K19 | `book/canonical/band2/ch19_ereigniskalender_scheduler.tex` |
| K20 | `book/canonical/band2/ch20_pdes_synchronisation.tex` |
| K21 | `book/canonical/band2/ch21_pde_lbm_solver.tex` |
| K22 | `book/canonical/band2/ch22_speicher_parallel_performance.tex` |
| L | `book/canonical/appendices/appE_band2_loesungen.tex` |

Fuer K17--K21 sind saemtliche nachfolgend genannten v12-Fundstellen genau zwei Zeilen hoeher als auf main; die einzigen Aenderungen sind jeweils die zwei Zeilen des neuen Einstiegs. Bei K22 gilt bis zur Ersetzung des ersten Listings ebenfalls +2, danach -8. Die Ersetzung selbst ist in `chapter_line_map.json` dokumentiert. Die Loesungen und alle hier manifestierten Implementierungs- und Laborquellen sind zwischen den beiden Heads byteidentisch. `source_manifest.json` enthaelt SHA256 und Zeilenzahlen fuer 28 Quellen; die sechs Kapitel sind die einzigen nicht byteidentischen Dateien dieser Auswahl.

Prioritaeten: **P1** bedeutet vor Verwendung als verbindlicher Algorithmus korrigieren; **P2** bedeutet fachlich oder funktional relevante Korrektur; **P3** bezeichnet Praezisierung, Terminologie oder einen extremen Randfall. Prioritaeten beziehen sich auf den jeweiligen Befund, nicht pauschal auf den gesamten Band.

## 2. Zwei bereits bekannte Befunde erneut bestaetigt

### B01 * P1 * QSS1-DEVS vergisst die eigene neue Steigung

**Fundstellen:** K17 main 72--78, insbesondere 76; v12 74--80, insbesondere 78. Bereits F02 im Vorreview.

Nach dem internen Uebergang wird `q` geaendert, aber `v=f(q)` vor der naechsten Terminplanung nicht erneut berechnet. Fuer `x'=-q`, `x=q=1`, `DeltaQ=0.1` liegt das erste Ereignis bei 0.1; danach ist `q=0.9`. Der naechste Termin ist deshalb `0.1+0.1/0.9=0.211111...`, nicht 0.2. Das ist bei Selbstabhaengigkeit eine notwendige Rueckwirkung.

**Korrektur:** Neue Steigung nach der neuen Meldung auswerten. Falls ein separater DEVS-RHS-Baustein die Rueckmeldung uebernehmen soll, muss diese Kopplung samt gleichzeitiger Uebergangssemantik ausdruecklich im Algorithmus stehen. Die allgemeine Pythonreferenz in `argesim_benchmarks/solvers/qss.py` 229--292 aktualisiert die RHS im Ereigniszyklus; das Handbeispiel K17 366--385 verwendet ebenfalls die neue Steigung korrekt. Der Befund betrifft damit die dargestellte Uebergangsregel, nicht einen nachgewiesenen Fehler dieser Pythonreferenz.

### B02 * P2 * Beschraenkter Segmentdefekt genuegt nicht fuer globale Ordnung O(DeltaQ)

**Fundstellen:** K17 main 199--208, besonders 208; v12 201--210. Bereits F13 im Vorreview.

Fuer `x'=f(q)+r`, exakte Loesung `y'=f(y)` und Lipschitzkonstante L ergibt Gronwall

\[
\|x(t)-y(t)\|\le e^{Lt}\|x(0)-y(0)\|+
\int_0^t e^{L(t-s)}\{L\|q(s)-x(s)\|+\|r(s)\|\}\,ds.
\]

Ein unabhaengig von DeltaQ lediglich beschraenkter Defekt kann einen von DeltaQ unabhaengigen Fehler hinterlassen. Schon `f=0`, `r=1`, gleicher Anfangswert ergibt `x-y=t`, auch wenn `q=x` gilt.

**Korrektur:** Anfangsfehler und gewichtetes Defektintegral muessen ebenfalls O(DeltaQ) sein; eine passende uniforme O(DeltaQ)-Schranke fuer r ist hinreichend. Die Formulierung fuer das exakte lineare Modell `x'=Aq+u` und die dortige nichtnormale Abschaetzung sind dagegen korrekt. ME08 erklaert ausdruecklich seinen eingeschraenkten konsistenten Skalar-Neustart; dieser bereits bereinigte Punkt ist kein neuer Fehler.

## 3. Neue Befunde zu Algorithmen und Implementierungen

### N01 * P1 * Sparsamer QSS-Pseudocode verliert die Zeitbasis unbeeinflusster Komponenten

**Fundstellen:** K17 main 411--413; v12 413--415. Positive Implementierungskontrollen: `qss.py` 259--261 und `advanced_qss.py` 314--315.

Der Algorithmus verschiebt nur Polynome der Menge J um `t_*-t`, setzt anschliessend aber die einzige gespeicherte Zeit t auf `t_*`. Die uebrigen Polynome behalten ihren alten Ursprung. Spaetere Auswertungen und Verschiebungen benutzen dadurch einen falschen Zeitabstand.

**Gegenbeispiel:** Zwei entkoppelte Komponenten `x_(1)'=1`, `x_(2)'=2`, Anfangswerte 0, Quantum 1, Ordnung 1, Endzeit 0.75. Zuerst meldet x_(2) bei 0.5. J enthaelt nur diese Komponente; x_(1) bleibt am Ursprung 0. Die Terminalregel wertet anschliessend alle Polynome bei `0.75-0.5=0.25` aus. Sie liefert fuer x_(1) den Wert 0.25 statt 0.75. Der Originalsolver liefert im gezielten Test `(0.75,1.5)` und ist hier korrekt.

**Korrektur:** Entweder alle Polynome an jedem globalen Zeitpunkt verschieben oder einen Ursprung `t_j` pro Komponente speichern. Jede Verschiebung und jede Terminalauswertung muss dann `t_*-t_j` beziehungsweise `T-t_j` verwenden. Die zweite Variante erhaelt den behaupteten sparsamen Aufwand.

**Nachweis:** `targeted_{main,v12}.json`, Gruppe `qss_local_origins`. Der fehlerhafte Pseudocodeweg ist eine direkte Handrechnung; ausgefuehrt wurde die positive Originalimplementierung.

### N02 * P2 * Letzte Newton-Korrektur in LIQSS-BDF wird nicht mehr auf Konvergenz geprueft

**Fundstelle auf beiden Heads:** `argesim_benchmarks/solvers/mixed_qss.py` 231--297, besonders 288--297; oeffentliche Option 766, Validierung 811--813.

Der Newtonloop prueft den Residualwert am Anfang jeder Iteration. Er berechnet und akzeptiert danach eine Korrektur. Nach der letzten erlaubten Korrektur folgt jedoch unbedingt `_StepFailure`, selbst wenn deren bereits berechneter Residualwert die Toleranz erfuellt.

**Gegenbeispiel:** Backward Euler fuer `x'=-x`, `x_n=1`, `h=0.5`, Anfangsschaetzung 0.5. Die Gleichung `1.5x-1=0` wird durch eine Newton-Korrektur exakt bis auf Rundung zu `x=2/3` geloest. Mit Budget 1 meldet die Originalfunktion dennoch "BDF Newton iteration did not converge"; mit Budget 2 liefert sie `0.6666666666666666`. Budget 1 ist laut oeffentlicher Validierung zulaessig.

**Korrektur:** Den bereits vorliegenden `trial_norm` direkt nach Annahme der Korrektur auf Konvergenz pruefen oder nach dem Loop noch eine finale Residualpruefung durchfuehren. Die Budgetsemantik sollte die Anzahl von Korrekturen bezeichnen. Der Befund beweist kein Scheitern jedes Standardlaufs mit dem Defaultbudget 12.

**Nachweis:** `newton_last_correction` in beiden gezielten Protokollen; gleicher lineare Problemfall, identischer Jacobi-Vertrag, nur Budget 1 versus 2.

### N03 * P2 * Fehlgeschlagene LIQSS-BDF-Versuche verschwinden aus dem RHS-Zaehler

**Fundstelle auf beiden Heads:** `mixed_qss.py` 231--297, 892--959. Die lokale Aufrufzahl wird nur bei normaler Rueckgabe addiert; `_StepFailure` transportiert sie nicht zum aeusseren Zaehler.

**Gegenprobe:** Fuer `x'=-x^(2)`, `x(0)=1`, `T=0.01`, Anfangsschritt 0.01, analytischen Jacobi `-2x`, Newtonbudget 2 und `rtol=atol=10^(-3)` erfolgen drei akzeptierte und ein verworfener Schritt. Ein unabhaengiger Zaehler direkt um die RHS registriert **17** Aufrufe; `stats.rhs_evaluations` meldet **14**. Eventuelle Konstruktoraufrufe werden vor dem Test ausdruecklich ausgeschlossen. Der Endwert `0.9901104925354031` liegt nahe `1/1.01`, der Befund betrifft die Telemetrie.

**Korrektur:** Aufrufe an einer gemeinsamen Auswertungsstelle zaehlen oder die bereits geleistete Arbeit auch im Ausnahmeweg uebergeben. Vergleichstabellen, die den Arbeitsaufwand von Solvern ueber RHS-Aufrufe bewerten, benoetigen diese Vollstaendigkeit.

**Nachweis:** `rejected_rhs_accounting` in beiden gezielten Protokollen. Der Fall ist eine kleine einzelne Integration, keine Groessenstudie.

### N04 * P2 * Positive Mikro-Lookaheads garantieren keinen endlichen Makrofortschritt

**Fundstellen:** K20 main 55, 199--201; v12 57, 201--203. `nsa_devs/pdes.py` auf beiden Heads 46--55, 226--281, 451--455 und 604--649.

`_is_positive_lookahead` akzeptiert `(macro=0,micro=1)` als positiv. Daher erkennt `find_zero_lookahead_cycle()` einen gerichteten Zyklus aus solchen Kanten nicht als problematisch. Das widerlegt die Verknuepfung des allgemeinen Satzes ueber endlichen Fortschritt mit dieser konkreten Vorabpruefung fuer superdichte Zeit.

**Gegenbeispiel:** Zwei LPs in einem Ring, je Lookahead `(0,1)`, ein einziges Anfangsereignis bei `(1,0)`, Handler ohne weitere Emissionen. Die sequentielle Referenz verarbeitet genau ein Ereignis. CMB akzeptiert das Modell, findet keinen Nullzyklus und ueberschreitet bei begrenztem Test sein Budget von zehn Nullnachrichten. Alle propagierten Garantien bleiben bei Makrozeit 0: Fuer jedes endliche k gilt `(0,k)<(1,0)`.

**Korrektur:** Fuer den hier versprochenen Fortschritt muss jeder relevante Zyklus einen strikt positiven Makroanteil enthalten, oder ein zusaetzlicher Mechanismus muss mikroskopische Zyklen beziehungsweise globale Ruhe erkennen. Reiner lexikographischer Fortschritt reicht nicht. Statisch positive reelle Lookaheads im ueblichen endlichen Graphen bleiben von diesem Gegenbeispiel unberuehrt.

**Nachweis:** `micro_only_lookahead` auf beiden Heads. Budgetierter Lauf, keine haengende Simulation.

### N05 * P2 * Pruefsummengleichheit ist kein Korrektheitszertifikat fuer PDES

**Fundstellen:** K20 main 212, 244--246 und 305; v12 214, 246--248 und 307. `nsa_devs/pdes.py` 119--128; positive Kontrolle `check_pdes_parity` 1089--1125.

Die Einleitung verspricht den Vergleich von Trace-Pruefsummen und Ereigniszahlen. Das Listing assertiert ausschliesslich die Pruefsummen und druckt nur die Ereigniszahl der sequentiellen Referenz. Die Pruefsumme laesst `sender_lp`, `causal_id` und saemtliche Endzustaende aus. Daher koennen unterschiedliche Ergebnisse **ohne irgendeine zufaellige Hashkollision** dieselbe Pruefsumme besitzen. Die gezielte Probe veraendert Sender, Kausal-ID und Endzustand, erhaelt aber unveraendert dieselbe Pruefsumme.

Zusaetzlich verwendet der Code `hash(... repr(payload) ...)`; Python salzt Stringhashes standardmaessig pro Prozess. Eine solche Zahl ist ohne zusaetzliche Festlegung kein ueber Prozessstarts reproduzierbarer Fingerprint. Das ist in der offiziellen Python-Dokumentation beschrieben: <https://docs.python.org/3/reference/datamodel.html#object.__hash__>.

**Korrektur:** Vollstaendigen Trace, Endzustaende und relevante Zaehler vergleichen; dafuer existiert bereits `check_pdes_parity`. Pruefsummen nur als Diagnose kennzeichnen und fuer gespeicherte Fingerprints eine kanonische Serialisierung mit stabilem Digest verwenden. Der Begriff "Korrektheitszertifikat" sollte durch "Regressionstest fuer die geprueften Modelle" ersetzt werden.

**Ausfuehrungsgrenze:** Das Originalbeispiel laeuft auf beiden Heads mit 28 Ereignissen, 31 CMB-Nullnachrichten, aber **0 Rollbacks und 0 Lazy-Hits**. Es testet damit die beworbenen Rueckrollpfade nicht. ME10 erzeugt solche Faelle in seiner didaktischen Modellimplementierung; das ist eine positive Kontrolle, aber kein Ersatz fuer denselben Test in der Produktionsengine.

### N06 * P2 * Ladder-Pseudocode erzeugt bei Gleichzeitigkeit eine Nullbreite

**Fundstellen:** K19 main 199--202; v12 201--204. Positive Kontrolle `nsa_devs/calendars.py` 892--902, 940--944 und 961--965.

Bei mehr als `threshold` Ereignissen mit gleichem Makrozeitpunkt ist `hi-lo=0`. Die dargestellte Sprossenbildung setzt trotzdem `width=(hi-lo)/(B-1)=0` und verlangt anschliessend die Bucketverteilung. Der dazu benoetigte Quotient ist undefiniert. Gerade grosse gleichzeitige Ereignisbeutel sind im Kapitel ein ausdruecklich relevantes Szenario.

**Korrektur:** Vor jeder Sprossenbildung Spannweite und Breite auf positive endliche Werte pruefen; andernfalls direkt nach Bottom uebernehmen und `heapify` verwenden. Der Originalcode besitzt diesen Schutz. Die gezielte positive Kontrolle mit 40 gleichen Zeitstempeln und Schwelle 2 liefert alle Ereignisse korrekt in Sequenzreihenfolge.

### N07 * P3 * Overflow-Fallback verletzt den Vertrag exakter HyperTime-Zeitstempel

**Fundstellen auf beiden Heads:** `nsa_devs/calendars.py` 20--28; `nsa_devs/hypertime.py` 37--49. Das Kalender-Modul verspricht in seiner Einleitung exakte deterministische Ordnung aller Varianten.

`HyperTime.at(10**400)` ist ein zulaessiger endlicher, nichtnegativer exakter Zeitstempel. Vier Kalender scheitern beim Einfuegen: CalendarQueue, LadderQueue, BucketCalendar und HierarchicalCalendar. Der erste `float(Fraction)` wirft `OverflowError`; im Fallback wird zur Vorzeichenbestimmung nochmals `float(macro.numerator)` verwendet, was erneut ueberlaeuft. Die drei reinen Heapvarianten funktionieren.

**Korrektur:** Das Vorzeichen direkt am Integer/Fraction bestimmen, ohne Floatkonversion; anschliessend weiterhin den exakten Zeitstempel fuer Vergleiche verwenden. Alternativ einen gemeinsamen und ausdruecklich begrenzten Zeitbereich vertraglich festlegen und vor Zustandsmutation validieren. Dieser Befund betrifft einen extremen, aber vertraglich erlaubten Randfall; normale Groessen werden hierdurch nicht als fehlerhaft bezeichnet.

## 4. Neue Befunde in Mathematik, Uebungen und Erklaerung

### N08 * P2 * Perioden, Meldungen und Symmetrieannahme werden vermischt

**Fundstellen:** K17 main 573 und 625--626; v12 575 und 627--628. K18 main 15 / v12 17. Positive Loesung L 111--113 und korrekter eingeschraenkter Satz K17 88--128.

Bei der symmetrischen Zweipunktoszillation sind `4/a` eine volle Periode mit zwei Meldungen. Fuer `a=10^(4) s^(-1)` sind das 2500 **Zyklen** und 5000 **Meldungen** pro Sekunde, nicht 2500 Meldungen. Ausserhalb der symmetrischen Lage gilt fuer den relativen Gleichgewichtsversatz r zwischen benachbarten Quantisierungswerten `T=1/[a r(1-r)]`; `4/a` ist der Spezialfall `r=1/2`. Bei exakt getroffenem Gleichgewicht kann die Oszillation vollstaendig entfallen.

**Korrektur:** Die Begriffe getrennt fuehren und die symmetrische Lage in II.7.4(a) sowie der pauschalen Wiederaufnahme in II.8 ausdruecklich voraussetzen. Die Musterloesung nennt unter dieser Voraussetzung korrekt 125 Hz und 250 Meldungen/s fuer `a=500`.

### N09 * P2 * Vorzeichen der Stoerung in Aufgabe II.7.4(b) falsch

**Fundstellen:** K17 main 627 / v12 629; korrekte Musterloesung L 114--118.

Fuer `p(s)=1000(s-0.2)^(2)(s-0.7)` ist s=0.2 ein lokales Maximum mit Wert 0. Eine positive konstante Stoerung `+10^(-14)` hebt das Maximum an und erzeugt zwei nahe einfache reelle Nullstellen. Eine negative konstante Stoerung entfernt die doppelte fruehe Nullstelle. Die Aufgabe behauptet den Effekt fuer die positive Stoerung, die Loesung erklaert richtigerweise beide Vorzeichen.

**Exakte Kontrolle:** Mit rationaler Arithmetik ist `p(0.2)+10^(-14)>0`, waehrend die Werte bei `0.2+/-10^(-8)` negativ sind; es liegen also beiderseits Nullstellen. Fuer die negative Stoerung ist der Ausdruck im ganzen Bereich `s<0.7` strikt negativ. Damit haengt der Befund nicht von der Aufloesbarkeit dieser kleinen Stoerung in binary64 ab.

**Korrektur:** In der Aufgabenstellung `-10^(-14)` verwenden oder ausdruecklich nach dem unterschiedlichen Verhalten beider Vorzeichen fragen. Nachweisgruppe `double_root_perturbation`.

### N10 * P2 * Waermeleitungs-Benchmarktabelle nennt den falschen Diffusionskoeffizienten

**Fundstellen:** K17 main 475--489 / v12 477--491. Treiber `argesim_benchmarks/experiments/perf_scaling.py` 493--510; Daten `docs/quality/grand_revision/traceability/data/m3_perf_scaling_study.json`.

Im Text steht `alpha=1`. Der Treiber setzt fest `alpha=0.05`. Die gespeicherten Daten stimmen in Ereigniszahlen, RHS-Zahlen und Fehlern exakt mit der abgedruckten Tabelle ueberein: RK45 3/19, QSS1 1536/769, QSS2 78/237, QSS3 0/20. Die Interpretation des schwach gedaempften Gitters und des ereignisfreien kubischen Segments gehoert daher zu `alpha=0.05`.

**Korrektur:** Den angegebenen Parameter auf 0.05 aendern und nach Moeglichkeit zusaetzlich die Quanten `10^(-3)` sowie RK45-Toleranzen nennen. Wenn tatsaechlich `alpha=1` gezeigt werden soll, muessen Ergebnisse dafuer neu erzeugt werden. Dieser Review hat die Parametrierung und gespeicherten Daten abgeglichen, den M3-Benchmark jedoch nicht erneut ausgefuehrt. Eine Kopie des verwendeten Datenartefakts liegt als `m3_perf_scaling_study.json` beim Bericht; SHA256 `f53817b0c26bc8f79bd0efd66988f57c4f2afe124767fceba7a6c41785819f26`.

### N11 * P2 * Erklaerung der LIQSS-Bandausnutzung widerspricht eigener Auswahlregel

**Fundstellen:** K18 main 124, 328 / v12 126, 330; Auswahlregel main 63--74 / v12 65--76; korrekte differenzierte Loesung L 188--204; `advanced_qss.py` 574--605.

Die Erklaerung sagt, gewoehnliches LIQSS starte bei `x-q=0`, waehrend verallgemeinerte Varianten das gesamte Band `[-DeltaQ,+DeltaQ]` ausschoepften. Die eigene gewoehnliche LIQSS-Regel waehlt jedoch ausserhalb der Gleichgewichtsbehandlung den Randwert `q=x+/-DeltaQ`. Zudem bleibt `sigmaDeltaQ(2s-1)^(2)` fuer eLIQSS2 auf einer Seite des Bandes; seine Spannweite betraegt DeltaQ. Erst das angegebene Chebyshev-Polynom zweiter Ordnung erreicht beide Bandraender mit Spannweite 2DeltaQ.

**Korrektur:** Ausgangsregel, Vorzeichen und Ordnung getrennt erklaeren. Die bessere Horizontausnutzung aus der jeweils konkreten Polynomform ableiten, nicht pauschal aus einem angeblichen Nullstart von LIQSS. Die Musterloesung II.8.4 ist hierfuer bereits ein gutes Vorbild.

### N12 * P2 * Kompaktifizierungsaufgabe II.9.1 laesst entscheidende Operationen offen

**Fundstellen:** K19 main 342--345 / v12 344--347; L 215--216; `calendars.py` 191--217, 239--241.

Die Aufgabe laesst 1200-mal das gerade frueheste aktive Ereignis umplanen. Die Loesung nimmt unabhaengig davon an, dass die physische Heapgroesse bei jedem Aufruf um eins waechst, und nennt die erste Kompaktifizierung nach 1033 Reschedules. Um das frueheste aktive Ereignis zu ermitteln, ist aber ein `peek()` naheliegend; dieser entfernt veraltete Koepfe. Auch die neuen Termine sind nicht spezifiziert.

**Ausgefuehrte zulaessige Folge:** Anfangstermine 0,...,999; jeweils `peek()` und diesen Termin um 1001 nach hinten verschieben. Nach 1200 Reschedules gibt es maximal 1001 Slots, 1199 Stale-Skips und **keine** Kompaktifizierung. Die positive Gegenkontrolle mit einem gehaltenen Handle und ohne `peek/pop` liefert dagegen genau den von der Loesung angegebenen Ausloeser 1033.

**Korrektur:** Zusaetzliche Annahme "bekanntes aktives Handle, keine Zwischenoperation mit Stale-Bereinigung" in die Aufgabe aufnehmen oder beide Operationsfolgen vergleichen. Die Schwellenrechnung selbst ist unter dieser zusaetzlichen Annahme korrekt.

### N13 * P2 * Kostenloesung II.9.4 unterschlaegt Operationen und behauptet unbelegte Lokalitaet

**Fundstellen:** K19 main 374--377 / v12 376--379; L 249--253. Die Kapitelgleichung main 36 zaehlt die Kalenderoperationen umfassender.

Die Aufgabe gibt `b=1`, `u=6`, `a=5` vor. Die Loesung rechnet im globalen Heap nur `1 pop + 5 reschedule`, obwohl die sechs Neuplanungen einschliesslich der wieder einzufuegenden ausgeloesten Komponente zu beruecksichtigen sind. Unter demselben vereinfachten Logarithmenmodell sind es sieben statt sechs Heapoperationen, also etwa 93 statt 80 logarithmische Einheiten.

Die hierarchische Abschaetzung beruecksichtigt dann nur etwa 4.17 lokale Nachbarupdates und 0.83 Verzeichnisupdates; sie laesst die uebrigen Operationen und entfernten Nachbarn aus. Weder "40 %" Einsparung noch "99 % im L1-Cache" folgen daraus. Aus einer logischen Nachbarschaftsquote laesst sich ohne Speicherlayout, Arbeitsmenge und Messung keine Hardwarecachequote ableiten.

**Korrektur:** Zunaechst dieselbe vollstaendige Menge aus Entnahme, Wiederplanung, lokalen und entfernten Updates fuer beide Architekturen auflisten. Dann die Zahl der noetigen Verzeichnisaenderungen begruenden. Kosten nur unter expliziten Annahmen abschaetzen; L1-Aussagen als zu messende Hypothese formulieren. Es wird hier kein bestimmter tatsaechlicher Speedup der Hierarchie behauptet.

### N14 * P2 * Falscher Mechanismus fuer den LBM-Massenverlust erklaert

**Fundstellen:** K21 main 303--304 / v12 305--306; `cp2_parallel_and_distributed.py` 257--258 und 274--290.

Ein vollstaendiges Ersetzen aller neun Populationen durch `f_eq(rho_local,U,0)` erhaelt deren lokale Summe und hat exakt den y-Impuls 0. Deshalb ist die Behauptung, gerade dieses vollstaendige Ersetzen erzeuge unmittelbar einen nichtverschwindenden vertikalen Fluss `f_(2)+f_(5)+f_(6)-f_(4)-f_(7)-f_(8)`, algebraisch falsch. Das folgt bereits aus den im Kapitel korrekt hergeleiteten Gleichgewichtsmomenten.

Die historische Implementierung kann dennoch Masse verlieren: Beim anschliessenden Streaming werden nur vorhandene Nachbarquellen uebernommen, fehlende Quellen behalten lokale Werte. Diese Operation ist keine geschlossene massenerhaltende Bounce-back-Permutation. Eben diese Randkopplung muss erklaert werden. Die Variante mit fest vorgegebener Referenzdichte ist zusaetzlich von der Variante mit lokaler Dichte zu unterscheiden.

**Gezielte Phasenprobe auf 5*5:** Vor Kollisionsphase Masse `25.00465509259259`, danach `25.004655092592586` (Rundung), erst nach Streaming `25.00758101172228`. Das Vorzeichen der Drift kann im kurzen Beispiel positiv sein; der Nachweis betrifft die Phase des Bilanzfehlers. Das urspruengliche 9*9-Listing bestaetigt nach 100 Schritten den abgedruckten Verlust `-0.041997`, waehrend konservatives Bounce-back nur etwa `-6.82*10^(-13)` abweicht.

**Korrektur:** Bilanz jeder Phase explizit aufschreiben und erklaeren, welche fehlenden Randlinks tatsaechlich zu- oder abfliessen. Das historische Vergleichsmodell darf als dokumentiertes Negativbeispiel bestehen bleiben; es wird hier nicht als versehentlich falsch gewaehlter Default des Vergleichsexperiments beanstandet.

### N15 * P2 * Halo-Musterloesung verwendet andere Randbedingungen und zaehlt Rangpaare doppelt

**Fundstellen:** K22 main 508--511 / v12 500--503; L 466--472. Tabellen-/Prosaangaben K22 main 390--391, 401 / v12 382--383, 393.

Die Aufgabe verlangt explizit nichtperiodische Aussenraender und direkte Zustellung jeder D2Q9-Population an ihren Zielrang. Die Loesung setzt stattdessen asymptotische/periodische Groessen `6pN` und `12sqrtpN` ein und schliesst auf einen Vorteil erst fuer `p>4`.

Mit `p=m^(2)` gilt exakt fuer die Gesamtzahl gerichteter gesendeter Populationen:

\[
S=2(p-1)(3N-2),\qquad
T_{\rm face}=4(m-1)(3N-2m),\qquad
T_{\rm diagonal}=4(m-1)^2,
\]

\[
T=4(m-1)(3N-m-1),\qquad S-T=6N(m-1)^2>0.
\]

Kacheln uebertragen also bereits bei `p=4` weniger. Die Randkorrektur `-2` an jeder vollen Schnittlinie entsteht aus den zwei an den Aussenraendern fehlenden Diagonalpopulationen; interne Eckkontakte muessen unmittelbar zum diagonalen Zielrang gezaehlt werden.

**Ausgefuehrte unabhaengige Enumeration:** Fuer N=12,p=4 liefern Streifen 204 und Kacheln 132 Populationen; fuer N=36,p=9 sind es 1696 beziehungsweise 832. Die Werte erfuellen die Formeln exakt.

Ungeordnete Rangpaare sind bei Streifen `p-1`; beim m*m-Raster sind es `2m(m-1)+2(m-1)^(2)`. Fuer die Tabellenkonfiguration N=257 mit acht Streifen beziehungsweise einem 2*4-Raster ergeben sich exakt **10766/6140** Populationen, aber **7/16 ungeordnete Rangpaare**. Die gedruckten Zahlen **14/32** zaehlen gerichtete Beziehungen. Entweder die Zahlen halbieren oder die Spalten-/Textbezeichnung aendern.

**Korrektur:** Die exakte nichtperiodische Zaehlung in die Musterloesung uebernehmen; eine asymptotische Naeherung kann anschliessend ausdruecklich folgen. Kommunikationslatenz und Packaufwand bleiben sinnvolle separate Kostenanteile, folgen aber nicht allein aus dem Volumen.

### N16 * P2 * Karp-Flatt-Kennzahl identifiziert weder echten seriellen Code noch konkrete SMT-Ursachen

**Fundstellen:** K22 main 140--142, 278 und 464 / v12 142--144, 270 und 456; L 439. Die numerischen Werte in L 432--437 sind korrekt.

Ein konstanter effektiver Anteil ist mit einem konstanten Amdahl-Anteil vereinbar, beweist ihn aber nicht. Ein vollstaendig parallelisierbares Programm mit Zusatzaufwand `T_ovh(p)=c T_(1)(1-1/p)` hat dieselbe Karp-Flatt-Kurve wie ein Modell mit echtem seriellen Anteil c. Ebenso beweist ein steigender Anteil weder Locks noch IPC, Cachekonkurrenz oder SMT als konkrete Ursache.

Fuer die Aufgabe mit `T_(1)=1.2`, `T_(2)=.66`, `T_(4)=.55`, `T_(8)=1.32` passt auch das Modell "ideal parallele Rechenzeit plus Zusatzkosten" mit Zusatzkosten `.06,.25,1.17` Sekunden exakt. Die gemessenen Kennzahlen unterscheiden diese Modelle nicht. Die Loesung behauptet jedoch bestimmte Synchronisations- und SMT-Ursachen.

**Korrektur:** "vereinbar mit" und "Hinweis auf zusaetzlichen Aufwand oder geaenderte effektive Rechenleistung" verwenden. Fuer die konkrete Zuordnung Messungen und kontrollierte Eingriffe nennen. Das Originalpapier von Karp und Flatt erklaert ausdruecklich die fehlende Identifikation der konkreten Overheadursache: *Measuring Parallel Processor Performance*, CACM 33(5), 539--543, 1990, DOI <https://doi.org/10.1145/78607.78614>; eingesehener Volltextausschnitt unter <https://www.cse.iitd.ac.in/~rijurekha/col380_2024/class3_0_karp_flatt_orig.pdf>.

Die vorsichtigere Formulierung "vereinbar" im spaeteren Packaufwandsvergleich sowie die dort beschriebene kontrollierte Fremdlastprobe sind positive Vorbilder. Ein auf EPYC gezeigter Mechanismus beweist allerdings nicht automatisch dieselbe Ursache einer anderen Xeon-Messung.

### N17 * P2 * Beschriebene Erkennung der SMT-Ueberbelegung existiert nicht

**Fundstellen:** K22 main 230 / v12 222; `argesim_benchmarks/parallel.py` 90--101 auf beiden Heads.

Der Text behauptet die Unterscheidung zwischen physischen Kernen, SMT-Auslastung und SMT-Ueberbelegung anhand beider Kerngrenzen. Der Code liefert nur `serial`, `physical_cores` oder `smt` und liest `logical_cpus` dabei ueberhaupt nicht.

**Gegenprobe:** Fuer `HostTopology(physical_cores=2,logical_cpus=4,smt_threads=2,...)` werden sowohl vier als auch acht Worker als `smt` klassifiziert. Die acht Worker sind somit nicht gesondert erkannt.

**Korrektur:** Entweder eine Klasse `oversubscribed` mit Vergleich zu `logical_cpus` implementieren und dokumentieren oder den Text auf die tatsaechlichen drei Ausgaben beschraenken. Die aus `os.cpu_count()` und `/proc/cpuinfo` ermittelte Topologie sollte ausserdem nicht ungeprueft mit der einem Prozess tatsaechlich zugewiesenen CPU-Menge gleichgesetzt werden; dieser zweite Punkt wurde hier nicht gesondert experimentell untersucht.

## 5. Weitere Praezisierungen und sprachliche Hinweise

Diese Punkte sind getrennt von den vorherigen neuen P1/P2-Befunden zu behandeln.

1. **P3, Epoche versus Umlauf:** K19 main 87, 353 / v12 89, 355 definiert die Epoche als `floor(t/w)`; L 222--228 nennt stattdessen den ganzen Umlauf `floor(floor(t/w)/B)` "Epoche". Fuer t=.6,1.85,2.6 sind die Kapitel-Epochen 2,7,10 und die Umlaufnummern 0,0,1. Die Bucketindizes 2,7,2 sowie die kausale Fensterpruefung sind richtig. Die beiden Begriffe konsequent trennen.

2. **P3, MLUPS-Einheiten:** K22 main 78 und 464 / v12 80 und 456 laesst bei der MLUPS-Obergrenze den Millionenfaktor aus. Mit B in Byte/s gilt `MLUPS_max=B/(b*10^(6))`, mit B in GB/s gilt `1000B/b`, b in Byte/Update. Das Zahlenbeispiel main 81 setzt die Faktoren korrekt ein; die isolierte Formel sollte ebenso korrekt sein.

3. **P2 auf main, in v12 bereits behoben: API-Auszug ist kein eigenstaendiges Pythonprogramm.** K22 main 187--225 verwendet undefinierte Typen und Helfer, unter anderem `HostTopology`, `ScalingMetrics`, `math` und `_positive_integer`. Unveraenderte separate Ausfuehrung scheitert bereits beim Typnamen `HostTopology`. Als ausdruecklich markierter Codeauszug ist das verstaendlich, mit einer pauschalen Zusicherung sofort ausfuehrbarer Listings aber unvereinbar. v12 ersetzt ihn durch nachvollziehbaren mathematischen Pseudocode (K22 188--218); das ist eine sachgerechte Verbesserung. Der zweite, vollstaendige Skalierungsaufruf laeuft auf beiden Heads.

4. **P3, Ausfuehrungsumgebung im GIL-Abschnitt:** K22 main 146 / v12 148 sollte "CPython mit aktiviertem GIL" sagen. Optionales Free-Threading existiert seit Python 3.13; die offizielle Dokumentation grenzt das gegenueber dem Standardbuild ab: <https://docs.python.org/3.13/howto/free-threading-python.html>. Die gemessenen historischen GIL-Laeufe werden dadurch nicht ungueltig. Auch der Satz, SMT fuehre bei Numerik "meist" zu deutlichem Einbruch, sollte auf die gezeigten Messungen und deren Auslastung bezogen werden.

5. **P3, Einfuehrung zur Druck-Poisson-Gleichung:** K21 main 13 / v12 15 sagt pauschal, FDM/FVM/FEM muessten bei inkompressiblen Fluiden in jedem Schritt eine globale Druck-Poisson-Gleichung loesen. Das trifft insbesondere Druckprojektionsverfahren, nicht jede Diskretisierung. Gemischte Geschwindigkeits-Druck-Formulierungen loesen beispielsweise ein gekoppeltes Sattelpunktproblem. Ein primaeres Implementierungsbeispiel liefert die offizielle DOLFINx-Stokes-Demo: <https://docs.fenicsproject.org/dolfinx/main/python/demos/demo_stokes.html>. Vorschlag: "Viele Projektionsverfahren benoetigen ...; LBM verwendet stattdessen ...".

6. **P3, Stabilitaetsgewissheit:** L 365 nennt `tau=.5012` "akute BGK-Instabilitaet". Die Lage nahe 0.5 erhoeht die Anforderungen und kann problematisch sein, beweist allein aber keine Instabilitaet. Das Kapitel selbst grenzt dies main K21 244 und 555 korrekt ein. Die Musterloesung sollte diese vorsichtige Aussage uebernehmen.

7. **P3, Begriff "negativer Speedup":** Die angegebenen Quotienten S bleiben positiv; gemeint ist S<1 beziehungsweise Verlangsamung. Einmal ausdruecklich definieren und anschliessend "Verlangsamung" verwenden. Formulierungen wie "jeder Worker richtet Schaden an" oder "perfekt" in rechnerischen Zwischenresultaten tragen wenig zur Erklaerung bei. Sachlicher sind konkrete Kosten, Annahmen und Residuen.

8. **Pruefumfang von Laboren klar benennen:** ME09 vergleicht als `trace_mismatch` nur die Summen ausgegebener Zeiten (`run.py` 166--186), nicht den ganzen Trace; der Checkname `all_queues_identical_timestamps` 224 ist staerker als seine Assertion. ME11 enthaelt eine laufzeitabhaengige Assertion `measured_speedup<0.8`; ihr heutiges PASS ist kein portabler Korrektheitssatz. Das Produktionslisting der Kalender vergleicht dagegen vollstaendige Traces und ist hier ueberzeugender. ME07s didaktische LIQSS1-Schleife plant nach einer Zustandsaenderung DeltaQ neu (`run.py` 129--140), waehrend die gewoehnliche Randstartregel bis zum gegenueberliegenden Bandrand 2DeltaQ zulassen kann; daher nicht stillschweigend mit denselben Ereigniszahlen der allgemeinen Implementierung gleichsetzen.

### Lesbarkeit und Einstiege

Die v12-Einstiege verwenden konkrete Situationen und fuehren die jeweilige Kernfrage nachvollziehbar ein: lokale Rueckkopplung, Terminordnung, sichere Nachrichtenzeiten, gerichtete Verteilungen und gemeinsame Ressourcen. Die anschliessenden Haupttexte wechseln allerdings haeufig sofort zu vielen Implementierungsnamen, historischen Laufzeiten und Abkuerzungen. Besonders II.8 profitiert von einer kleinen Uebersicht "Quantisierer / lokale Annahme / Bandform / implizite Kopplung", bevor BQSS, CQSS, LIQSS, eLIQSS, CheQSS und mLIQSS nebeneinander auftreten. Dies ist eine didaktische Empfehlung, kein Nachweis mathematischer Falschheit.

Fuer II.7 sollten lokale Polynomzeit s, globaler Zeitpunkt t und Ursprung t_(i) durchgehend sichtbar bleiben; hier unterstuetzt klare Notation unmittelbar die Korrektheit. Fuer II.9 sind "Epoche", "Umlauf" und "physischer Bucket" zu trennen. Fuer II.10 sollten Versuchsparitaet, Beweis unter Modellannahmen und vollstaendige Korrektheit nicht mit demselben Wort "Zertifikat" belegt werden. Fuer II.11 muessen lokal erfuellte Momente und die globale Bilanz des Randstreamings getrennt erklaert werden. Fuer II.12 sind gemessene Zeiten, daraus berechnete Kennzahlen und vermutete Ursachen deutlich auseinanderzuhalten.

## 6. Aufgabenmatrix: 24 vollstaendige Pruefungen

Die maschinenlesbare Matrix enthaelt zusaetzlich alle exakten main/v12-Pfade und Startzeilen. "PASS" bedeutet, dass die konkrete gestellte Aufgabe mit den angegebenen Annahmen rechnerisch und erklaerend geprueft wurde; es ist keine pauschale Freigabe saemtlicher benachbarter Kapitelbehauptungen.

| Aufgabe | Ergebnis | Unabhaengige Kontrolle / notwendige Korrektur |
|---|---|---|
| II.7.1 | PASS | Ereignisse 1/8, 7/24, 13/24; x(1/2)=7/12; Fehler gegenueber 2/e etwa .152425, innerhalb DeltaQ=.5. |
| II.7.2 | PASS | Nach Ableitungswechsel bei 1/8 folgt ein Nulldurchgang bei 1/4 ohne Bandereignis; Meldungen bei 1/2 und 3/4. QSS2: s=.2, x=.82. |
| II.7.3 | PASS | Matrixexponentialfunktion und Norm direkt hergeleitet; M=2, gamma=2, Grenzwerte .12/.16; stabile kleine quadratische Wurzel etwa 2*10^(-10). |
| II.7.4 | Korrektur | Symmetrische Lage explizit voraussetzen; positive/negative Polynomstoerung richtig unterscheiden. Die Musterloesung ist darin praeziser als die Aufgabe. |
| II.8.1 | PASS | Steigungen 10 und -15, Teilzeiten .005 und 1/300, 120 Zyklen/s, 240 Meldungen/s; LIQSS-Gleichgewicht q=.02. |
| II.8.2 | PASS mit Praezisierung | Relatives QSS: t=.05; CQSS: Randwechsel bei 0 und erster positiver Termin 1/19; BQSS: 1/18. "Erstes Ereignis" von "erstem positiven Termin" trennen. |
| II.8.3 | PASS | Eigenwerte -1,-100; q=(51.5,49.5)/202 bei H=1. Dieser Probe-Horizont verletzt das Band, wie die Loesung erlaeutert. |
| II.8.4 | PASS | Fehler-ODE abgeleitet; Horizontquadratik und Existenzbedingung geprueft; halbes/volles Band sowie sqrt2-Faktor unter lokal quadratischer Annahme korrekt. |
| II.9.1 | Korrektur | Gegenprobe mit fruehestem Ereignis und Zwischen-peek fuehrt zu keiner Kompaktifizierung; angenommene Handlefolge erzeugt 1033. |
| II.9.2 | Praezisierung | Bucketindizes korrekt; Epochen 2,7,10 mit Umlaeufen 0,0,1 verwechselt. |
| II.9.3 | PASS | Hoehen 16,8,6; obere Vergleichszahlen; Amdahl-Grenze 1/.92=1.0869565. Daraus allein folgt keine allgemeine Optimalitaet von d=4. |
| II.9.4 | Korrektur | Operationszaehlung und Hierarchiekosten unvollstaendig; 99-%-Cacheaussage unbelegt. |
| II.10.1 | PASS | Nullnachrichtenfolge C01:2->6->12 und C10:4->10 von Hand; sicheres Freigeben der gegebenen Ereignisse. |
| II.10.2 | PASS | Ruecknahme der Ereignisse 65/85, Anti-Faelle 80/95, Endzustand der lokalen Zeiten und GVT=50 korrekt. |
| II.10.3 | PASS | Lookaheads .2 und .1 aus den angegebenen Ableitungsgrenzen; Voraussetzungen ueber das ganze Intervall beruecksichtigt. |
| II.10.4 | PASS | T_(4)=.05+.30/k; fuer ganzzahliges k beginnt Verbesserung bei k=3; k=1 ergibt S~=.5714. |
| II.11.1 | PASS | D2Q9-Gewichtssummen: zweites Moment 1/3, gemischtes viertes Moment 1/9, ungerade Momente 0. |
| II.11.2 | PASS mit Praezisierung | nu=.004, tau=.512, 204800 Schritte; bei U=.005: tau=.5012 und 2048000 Schritte. Instabilitaet nicht allein aus tau ableiten. |
| II.11.3 | PASS | Westwandformeln in Massen- und beide Impulsmomente eingesetzt. |
| II.11.4 | PASS | Massensumme von Kollision und Bounce-back; Deckelkorrekturen +/-rhoU/6 heben sich auf; Eckkonventionen muessen konsistent sein. |
| II.12.1 | PASS | AoS-Indizes 3551/3560, SoA 41354/41355; Bytes und 16/128 Cachelines unter angegebener Ausrichtung korrekt. |
| II.12.2 | Zahlen PASS, Deutung korrigieren | S~=1.818/2.182/.909, f~=.1/.27778/1.11429; konkrete Ursache nicht aus diesen Zahlen identifiziert. |
| II.12.3 | PASS | MMS-Quelle `(alphapi^(2)-1)e^(-t) sinpix`; Fehlerquotienten 3.98671/3.99734, Ordnungen 1.9952/1.99904. |
| II.12.4 | Korrektur | Exakte nichtperiodische Halozaehlung: Kacheln bereits ab p=4 guenstiger; gerichtete Beziehungen von ungeordneten Paaren unterscheiden. |

## 7. Ausfuehrungsprotokoll und positive Kontrollen

### Originale Python-Listings

| Kapitel / Block | main | v12 | Beobachtetes Ergebnis |
|---|---|---|---|
| II.7 | Exit 0 | Exit 0 | QSS1--4 skalar 316/12/3/2 Ereignisse; Fehler 6.312*10^(-4) / 4.060*10^(-4) / 1.472*10^(-4) / 3.201*10^(-5). Gekoppelte und relative Beispiele laufen ebenfalls. |
| II.8 | Exit 0 | Exit 0 | mLIQSS2 242, CheQSS2 8, LIQSS-BDF 1748 Schritte; maximale Endfehler .005460/.01477/.005460. |
| II.9 | Exit 0 | Exit 0 | Sieben Kalender liefern denselben vollstaendigen Trace mit 400 Entnahmen. |
| II.10 | Exit 0 | Exit 0 | 28 Ereignisse, 31 Nullnachrichten, 0 Rollbacks, 0 Lazy-Hits; Pruefsumme mit gesetztem PYTHONHASHSEED=0 reproduzierbar. |
| II.11 | Exit 0 | Exit 0 | Gedruckte Bilanzwerte des 9*9-Beispiels reproduziert. |
| II.12 API-Auszug | Exit 1 | ersetzt | `NameError: HostTopology`; v12 enthaelt an dieser Stelle Pseudocode. |
| II.12 vollstaendiges Beispiel | Exit 0 | Exit 0 | Speedup 1.2465, Weak-Flag False, geordnete Quadrate `(9,1,16,4)`. Topologieausgabe abhaengig vom Host, nicht pauschal die im Buch genannte i5-Konfiguration. |

Die sechs auf beiden Heads vorhandenen Listings sind inhaltlich identisch und wurden dennoch jeweils ausgefuehrt. Fuer die Rueckschluesse zu Verfahren wurden Zahlen und Gleichungen geprueft; blosser Exitcode 0 ist nicht als Genauigkeitsbeweis gewertet.

### Weitere positive Kontrollen

- Die lineare globale QSS-Fehlerabschaetzung nennt die nichtnormale Konstante M ausdruecklich; die Aufgabe II.7.3 vermeidet gerade die unzulaessige Annahme M=1.
- Die hoeheren RHS-Differenzenstencils wurden durch Koeffizientenvergleich gegen Monome ueberprueft; die angegebenen Nenner und Faktoren der QSS3-/QSS4-Schaetzungen stimmen.
- LIQSS hoeherer Ordnung wird im Haupttext nicht unzulaessig mit einer physikalischen Ruhelage gleichgesetzt. Das konkrete Gegenbeispiel zum Vorzeichenpraediktor ist gut gewaehlt.
- Die mLIQSS-Horizontsuche benennt die fehlende allgemeine Monotonie; ein global maximaler zulaessiger Horizont wird nicht als automatisch garantiert behandelt.
- Die CheQSS-Schutzgrenze `1.001DeltaQ` wird ausdruecklich in der Fehlerbudgetinterpretation beruecksichtigt.
- Der QSS-Lookahead-Abschnitt in II.10 benennt die Gueltigkeit von Ableitungsgrenzen bei unbekannten Eingaengen und die erforderlichen Voraussetzungen ueber das Intervall. Das ist wesentlich praeziser als die blosse Gleichsetzung mit dem naechsten Eigenereignis.
- Die D2Q9-Momente, die angegebene Viskositaetsrelation und die Zou-He-Momentenschliessungen wurden algebraisch geprueft. Positive Viskositaet wird im Haupttext korrekt nicht als allgemeiner Stabilitaetsbeweis dargestellt.
- Die C++-Kalender-Selbstpruefung vergleicht vollstaendige EventKey-Folgen, statt nur Zeitstempelsummen zu verwenden. Dieser Code wurde gelesen, nicht in diesem Teilreview kompiliert oder ausgefuehrt.

## 8. Reproduktion und Artefakte

`README_agent.md` enthaelt portable Aufrufe. `run_selected.py` extrahiert die Originalbloecke aus dem angegebenen Checkout und fuehrt sie in einem externen Arbeitsordner aus; mit `--labs-only` startet es ausschliesslich die sieben inspizierten kleinen Labore. `targeted_checks.py` erzeugt die begrenzten Gegenproben. Beide verwenden ausschliesslich Standardbibliothek und Repositoryimporte; `PYTHONPATH` beziehungsweise `sys.path` werden explizit aus `--repo` gebildet. Bytecodeausgabe in das Repository wird unterbunden.

Die wichtigsten Dateien sind:

- `agent_report.md`: dieser vollstaendige Teilbericht.
- `exercise_review.json` und `exercise_review.csv`: 24 Aufgaben mit Einzelergebnis, Methode und Fundstellen.
- `runs/main/listing_runs.json`, `runs/v12/listing_runs.json`: vollstaendige stdout/stderr/Exitcodes der 13 finalen Listing-Ausfuehrungen.
- `runs/labs_main/lab_runs.json`: sieben originale Laborlaeufe auf main. Die v12-Laborquellen wurden als byteidentisch bestaetigt; nicht nochmals ausgefuehrt.
- `targeted_main.json`, `targeted_v12.json`: beide Ausfuehrungen der 14 Nachweisgruppen.
- `source_manifest.json`, `chapter_line_map.json`: Revisions- und Quellenidentitaet sowie genaue Kapitelverschiebungen.
- `m3_perf_scaling_study.json`: ueberprueftes vorhandenes Messartefakt, keine neue Messung.

Es wurden keine Repositorydateien oder GitHub-Inhalte geaendert. Die Ergebnisse sind ein nachvollziehbarer Review dieses Quellstands und der ausdruecklich ausgefuehrten Faelle, keine Behauptung vollstaendiger formaler Verifikation saemtlicher Solver oder veroeffentlichter Messreihen.


## Sprache, Erklaerungstiefe und konkrete Ueberarbeitung

Die Kapitelstruktur mit Leitfrage, Herleitung, Handrechnung, Algorithmus, Experiment und Aufgaben ist konsistent. Die wichtigsten Verstaendlichkeitsprobleme entstehen dort, wo die Formulierung den Nachweis ueberholt. Woerter wie "exakt", "garantiert", "sicher", "vollstaendig" oder "beweist" sollten unmittelbar an benannte Voraussetzungen und einen konkreten geprueften Vertrag gebunden werden.

| Bisherige Aussageart | Praezisere Formulierung |
|---|---|
| Heap-Allokation zerstoert die Konvergenzordnung | Modellwirksamer verborgener Zustand kann die Methode veraendern; Allokation beeinflusst zusaetzlich Laufzeit und Echtzeiteignung. |
| Die Python-API erzwingt reine Wertsemantik | Die API prueft Dimensionen, Endlichkeit und Optionen; deterministische RHS-Werte bleiben eine Verpflichtung der Modellimplementierung. |
| Gedaempftes Newton wie in esdirk32 | Vereinfachtes Newton mit voller Korrektur und gemeinsam eingefrorenem Jacobian pro Versuch; bei Scheitern Schrittverkleinerung. |
| Kein Line-Search-Schritt: inkonsistente Vorgabe | Die Initialisierungsiteration ist mit Startwert und Budget nicht konvergiert; die Existenz einer Loesung ist damit nicht widerlegt. |
| Gleichheit einer Pruefsumme bestaetigt saemtliche Kausalitaet | Die Pruefsumme ist eine schnelle Regressionsevidenz; vollstaendige Spuren, Sender, Kausal-IDs und Endzustaende sind gesondert zu vergleichen. |
| Karp--Flatt identifiziert SMT-/Lock-Overhead | Die Kennzahl zeigt veraenderte effektive Serialisierung einschliesslich Overhead. Die Ursache erfordert zusaetzliche Messungen. |

Die Einleitung sollte die Unterscheidung zwischen Lehralgorithmus, vollstaendiger Kernimplementierung, optionalem Backend und historisch archiviertem Experiment frueh erklaeren. Das verhindert, dass Studierende eine knappe Pseudocodebox als vollstaendige Fehlerbehandlung uebernehmen oder eine gemessene Zahl fuer eine allgemeine Leistungszusage halten. Die Musterloesungen sollen exakt die im Aufgabentext festgelegten Randbedingungen verwenden; wo diese fehlen, muessen sie ergaenzt werden.

## Reproduktion und Lieferumfang

Das Nachweispaket enthaelt Originalauszuege der Python-Listings mit SHA-256, die Ausfuehrungsprotokolle beider Staende, Aufgaben- und Kapitelinventare, unabhaengige Rechen-/Gegenproben, die Compilerbefehle und die Assembly des RHS-Benchmarks. Es enthaelt keine vollstaendige Kopie des Repositorys.

Beispielaufrufe nach Anpassung der Checkout- und Ausgabepfade:

```bash
python band2/root_1_6/counterchecks.py --repo /path/to/argesim --output /tmp/band2_root.json
python band2/agent_7_12/targeted_checks.py --repo /path/to/argesim --output /tmp/band2_tail.json
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I /path/to/argesim/argesim_benchmarks/kernels band2/root_1_6/cpp_numerics_probe.cpp -o /tmp/cpp_numerics_probe
/tmp/cpp_numerics_probe
```

Compiler- und Laufzeitmesswerte sind Umgebungsergebnisse dieser Pruefung. Die kleinen C++-Laeufe belegen Kompilierbarkeit, ausgewaehlte Invarianten und die Uebereinstimmung der Layoutvarianten fuer die gewaehlten kleinen Eingaben; sie ersetzen weder eine physikalische Gitterkonvergenzstudie noch einen Skalierungsnachweis auf Zielhardware.

### Herangezogene Primaerquellen

- [Google Benchmark, User Guide: Preventing Optimization](https://google.github.io/benchmark/user_guide.html#preventing-optimization) -- konstante Ausdruecke koennen trotz einer Barriere am Ergebnis vorab berechnet werden.
- [SUNDIALS, IDA Usage: konsistente Anfangswerte und Rueckgabecodes](https://sundials.readthedocs.io/en/latest/ida/Usage/index.html) -- getrennte Diagnosen fuer Line-Search-Versagen und Newton-Nichtkonvergenz.
- [McLachlan, Modin, Verdier, Wilkins: Geometric Generalisations of SHAKE and RATTLE](https://arxiv.org/abs/1207.3367) -- geometrische Voraussetzungen fuer SHAKE/RATTLE auf Hamiltonschen Systemen.
- [Python Language Reference: object.__hash__](https://docs.python.org/3/reference/datamodel.html#object.__hash__) -- prozessuebergreifende Hash-Stabilitaet nicht voraussetzen.
- Weitere kapitelbezogene Primaerquellen und die Grenze der Karp--Flatt-Interpretation sind im Detailteil II.7--II.12 angegeben.

**Bearbeitungsstatus:** Review abgeschlossen fuer Band-II-Haupttext, Implementierungsbezug und alle zugehoerigen Uebungen. Es wurden keine Korrekturen in das GitHub-Repository geschrieben. Die eigenstaendige Pruefung von Band III und anschliessend aller Anhaenge, Literaturangaben, Abbildungen und Bildunterschriften setzt diese Arbeit fort.
