# ARGESIM: Offene Forschungsagenda fuer Modellierung, Simulation und Anwendungen

**Stand: 7. Dezember 2026. Revision 2.** Lesende Bestandsaufnahme des Repositorys `5H3LL3H5/argesim-hyperposition-benchmarks`, Hauptzweig-Commit `8957cd9029ee66ba9d1eb9c313633b455290eff0`, und gezielte Recherche aktueller Primaerliteratur. Gespeicherte Messungen wurden nachgerechnet und eingeordnet, aber nicht neu ausgefuehrt. Die Literaturauswahl ist eine Forschungsorientierung, kein systematischer Review mit Vollstaendigkeitsanspruch. Vorgeschlagene Forschungsluecken bleiben Hypothesen, bis der konkrete Beitrag gegen die engste Vorarbeit abgegrenzt ist.

Diese Fassung ersetzt die fachliche Priorisierung der vorherigen Agenda. Sie setzt keine persoenliche Bevorzugung von Regelung, Echtzeit, bestimmten Plattformen oder lernenden Verfahren voraus. DEVS, NSA-DEVS, kontinuierliche und hybride Numerik, parallele und verteilte Simulation sowie reine Anwendungsforschung werden nach derselben Frage beurteilt: **Welche neue, belastbare Erkenntnis oder bessere Entscheidung kann das Vorhaben liefern?**

## 1. Einschaetzung

Das Repository bietet eine gute Grundlage fuer Forschung, gerade weil mehrere anspruchsvoll klingende Verfahren in vorhandenen Versuchen keinen Vorteil liefern. Der wissenschaftliche Wert entsteht aber erst, wenn aus solchen Beobachtungen eine erklaerende, ueberpruefbare Aussage wird: fuer welche Problemstruktur, Genauigkeit, Ereignissemantik, Hardware und Anzahl von Auswertungen gilt das Ergebnis?

Eine allgemeine Rangfolge wie "QSS vor RK", "PDES vor seriell" oder "Neural Operator vor klassischer Simulation" ist kein sinnvolles Forschungsziel. Ein neues Verfahren kann eine bessere Modellierungsabstraktion anbieten, einen seltenen Fehler sichtbar machen, eine Unsicherheit korrekt quantifizieren oder eine andere Fragestellung erst berechenbar machen. Geschwindigkeit ist eine von mehreren moeglichen Leistungen.

Fuenf eigenstaendige Forschungsrichtungen erscheinen anschlussfaehig:

| Richtung | Konkreter Erkenntnisgewinn | Vorhandener Einstieg | Hauptrisiko |
| --- | --- | --- | --- |
| Ausfuehrung und Parallelitaet | Vorhersagen, wann LP-Zerlegung, Ereignisparallelitaet oder parallele Versuchslaeufe ihren Aufwand rechtfertigen | Archivierte MPI-Studien, Kalender, CP2, C19R, Saite | Nur bekannte Overheads erneut messen |
| DEVS/NSA-DEVS und Semantik | Nachweisen, wann Modelluebersetzung, Kalenderwechsel und Parallelisierung dieselben fachlichen Beobachtungen erhalten | HyperTime, C16, C22, Ereignisketten | Eine neue Engine ohne neue Aussage bauen |
| Inverse und differenzierbare Simulation | Parameter, Modellfehler und Ereigniszeiten gemeinsam identifizieren; Grenzen von Gradienten offenlegen | C07, C09, C13, C17, C19R | Ereignisreihenfolgen und Nichtidentifizierbarkeit uebersehen |
| Anwendungsforschung | Robuste Betriebsentscheidungen bei seltenen Ausfaellen, Modellunsicherheit oder wechselnder Last | C02, C06, C08, C14, C16, C20, C22 | Ein altes Benchmarkmodell als Realitaetsnachweis behandeln |
| Lernende Betriebssystempolitik | Vorhersagekosten gegen messbaren Systemnutzen bei neuen Lasten abwaegen | Neue Linux-Anwendung; DES als kontrollierter Versuchstraeger | Ein grosses Modell ersetzt eine bereits gute billige Heuristik |

Die Reihenfolge der Tabelle ist keine Praeferenzliste. Fuer einen schnellen, belastbaren Einstieg hat die Ausfuehrungsstudie den Vorteil vorhandener Rohdaten. Die engere Methodenidee mit dem klarsten Anschluss an aktuelle Vorarbeit ist die gepruefte Ableitung von Ereignisabhaengigkeiten aus einem begrenzten DEVS-/NSA-DEVS-Modellbereich. Fuer ein fachliches Anwendungsergebnis sind Warteschlangen, Produktion oder Grundwasser ebenso ernsthafte Optionen. Ein Neural Operator fuer Linux ist eine plausible, aber deutlich riskantere neue Forschungsanwendung.

## 2. Die Ebenen sauber trennen

| Ebene | Beispiele | Was eine Verbesserung auf dieser Ebene bedeutet |
| --- | --- | --- |
| Modell und Fragestellung | ODE, DAE, PDE, Warteschlange, Agentenmodell, hybrides System | Relevante Mechanismen und beobachtbare Groessen richtig erfassen |
| Formale Semantik | DEVS, Parallel DEVS, NSA-DEVS, explizite Ereignis- und Konfluenzregeln | Gleiche Bedeutung bei Komposition und Ausfuehrung erhalten |
| Diskretisierung | RK, BDF, QSS, Multirate, FV, LBM | Fehler und Rechenarbeit fuer ein festgelegtes Ziel kontrollieren |
| Ausfuehrung | Ereigniskalender, LPs, konservative/optimistische Synchronisation, GPU, Prozesse | Vorhandene unabhaengige Arbeit effizient ausfuehren |
| Approximation und Lernen | ROM, GP, NN, FNO/PINO, gelernte Residuen | Wiederholte Anfragen oder unvollstaendige Modelle wirtschaftlich behandeln |
| Experiment und Entscheidung | Kalibrierung, Unsicherheitsanalyse, Versuchsplanung, Policy-Auswahl | Eine Aussage mit definiertem Fehler, Risiko oder Konfidenzniveau gewinnen |

Ein DEVS-Modell kann seriell schnell laufen. Ein QSS-Solver kann in einen Ereigniskalender eingebettet sein. Ein Neural Operator kann nur eine Teilaufgabe eines klassischen Solvers uebernehmen. Ein verteilter Versuchsplan kann Tausende unabhaengige serielle Simulationen ausfuehren, ohne eine einzelne Trajektorie auf LPs zu verteilen. Diese Kombinationen sollten das Versuchsdesign bestimmen.

Auch die Fehlerziele unterscheiden sich: Feldfehler, Ereigniszeitfehler, falsche Modusfolge, verzerrte Verteilung, falsche Rangfolge von Betriebsstrategien und unterschaetzte Ausfallwahrscheinlichkeit sind verschiedene Fehler. Eine gute mittlere Trajektorie beantwortet nicht automatisch jede dieser Fragen.

## 3. Was die vorhandene Evidenz tatsaechlich zeigt

Die Projektdokumentation nennt 24 Benchmarkfamilien und 75 registrierte Aufgaben. Die Abdeckung unterscheidet 15 Familien mit eingeschraenktem Status `validated`, acht mit `implemented` und C18 mit `specified`. Fuer C18 fehlen die originalen Trainings- und Validierungsmessungen. Diese Statusangaben sind ein Ausgangspunkt fuer die Auswahl von Experimenten, keine pauschale Validierung aller denkbaren Anwendungen. [R1], [R2]

### Reale MPI-Messungen und Einprozess-Synchronisation unterscheiden

Die archivierte Skalierungsanalyse enthaelt folgende Kernlaufzeiten. Die Zahlen werden hier aus den gespeicherten Tabellen wiedergegeben; die Maschinen wurden fuer diese Agenda nicht erneut vermessen. [R3], [R4], [R5]

| Reihe | Ein Prozess | Acht Prozesse | S8 = T1/T8 | Umfang und Wiederholungen |
| --- | ---: | ---: | ---: | --- |
| C19R, konservativ | 37.605 ms | 383.666 ms | 0.098 | 10 Modelltage, Median aus je 5 Laeufen |
| C19R, optimistisch | 26.226 ms | 501.259 ms | 0.052 | 10 Modelltage, Median aus je 5 Laeufen |
| D2Q9-MPI | 49.389 s | 19.346 s | 2.553 | 350000 Takte, je 1 Lauf |

Die ersten beiden Reihen bestaetigen erhebliche Verlangsamungen fuer diese Konfigurationen. Die dritte zeigt, dass im selben Experimentbestand auch eine raeumliche Zerlegung gewinnt. D2Q9 ist hier ein zeitgetakteter MPI-Gittervergleich und kein Nachweis fuer ereignisorientierte LP-Skalierung. Wegen der Einzelmessung ist sein Faktor zudem kein statistisch abgesichertes allgemeines Leistungsversprechen.

Beim optimistischen C19R-Lauf mit acht Prozessen stehen 65292 bestaetigte Ereignisse 726381 verworfenen Ereignissen gegenueber. Beim Saitenpraefix mit acht Prozessen sind es 4662889 bestaetigte und 28773929 verworfene Ereignisse. Die letztgenannte Zahl gehoert zu acht, nicht zu vier Prozessen. Ereigniszaehler erklaeren zusaetzliche Arbeit, ersetzen aber keine zeitliche Aufschluesselung dieser Arbeit. [R4]

Eine andere Messreihe, der M3-Ringversuch, verwendet dagegen die synchronen Python-Schleifen in `nsa_devs/pdes.py`. Kapitel 20 bezeichnet diesen Rahmen ausdruecklich als Einprozess-Testrahmen. Seine Laufzeiten untersuchen Synchronisations- und Verwaltungsaufwand, nicht den physischen Speedup von acht gleichzeitig arbeitenden Prozessen. Beide Arten von Evidenz sind nuetzlich, muessen aber getrennt bleiben. [R6]

Die Archive dokumentieren verschiedene Quellstaende, Vollversuche und Praefixe. Aus einem schnelleren kurzen Praefix folgt kein schnellerer Gesamtlauf. Aus Uebereinstimmung mit einem seriellen Implementierungspartner folgt auch keine unabhaengige physikalische Validierung. [R5]

### Weitere Grenzen und gute negative Kontrollen

Der portable QSS-Backend berechnet laut Dokumentation nach Ereignissen dichte Ableitungen neu. Die LIQSS-, eLIQSS-, CheQSS- und mLIQSS-Familien konstruieren ohne Jacobi-Callback eine dichte Differenzenmatrix; diese Aussage gilt nicht pauschal fuer jede implizite Variante, insbesondere nicht fuer BQSS1. Der Backend repraesentiert deshalb nicht automatisch die Leistungsfaehigkeit sparsamer, generierter QSS-Implementierungen. [R7]

Der C13-MPC-Mismatchversuch verwendet eine lineare physikalische Rollout-Matrix hinter einer allgemeinen `NeuralOperatorMPC`-Schnittstelle. Er trainiert in diesem Versuch keinen Neural Operator. Die abgesicherte Variante nutzt fuer 217 von 220 Takten den klassischen Fallback. Das belegt einen Nutzen der Rueckfalllogik im untersuchten Fall, aber keinen NO-Beschleunigungsnachweis. [R8]

Im C19R-Entscheidungslabor bestehen gelernter Planer und Intervallregel jeweils 486 Faelle; die mittleren zugewiesenen Aktionskosten sind 17.6646 beziehungsweise 17.3189 zugunsten der Intervallregel. Diese Groessen sind keine Sekunden. Das ist eine wertvolle Baseline fuer einen spaeteren Lernbeitrag. [R9]

## 4. PDES: Warum LP-Zerlegung langsam wird und wo neue Fragen liegen

### Die relevante Groesse ist nutzbare kausale Unabhaengigkeit

Eine rein raeumliche oder komponentenweise Aufteilung liefert noch keine effiziente Parallelitaet. Als Diagnosemodell kann man schreiben:

\[
T_P \approx T_{\mathrm{Nutzarbeit}}/P_{\mathrm{eff}}
 + T_{\mathrm{Kalender}} + T_{\mathrm{Kommunikation}}
 + T_{\mathrm{Synchronisation}} + T_{\mathrm{Zustandssicherung}}
 + T_{\mathrm{Rollback}} + T_{\mathrm{Start}}.
\]

Das ist eine Arbeitszerlegung, keine universelle Laufzeitformel. Einige Anteile ueberlappen; P_eff und die Arbeitsmenge koennen sich durch Caches, Partitionierung und Spekulation aendern. Fuer eine feste Ereignisabhaengigkeitsstruktur begrenzen Gesamtarbeit und kritischer Pfad die nutzbare Parallelitaet bereits vor den Implementierungskosten.

Eine Verlangsamung ist besonders plausibel, wenn Ereignisse billig sind, fast jedes Ereignis eine Partitionsgrenze betrifft, der Lookahead klein ist, aktive Regionen wandern oder wenige LPs den Grossteil der Arbeit tragen. Konservative Verfahren warten oder versenden Verwaltungsnachrichten. Optimistische Verfahren koennen viel Arbeit wiederholen und speichern Zustaende, die spaeter verworfen werden. Mehr LPs koennen dabei sogar mehr Gesamtarbeit erzeugen. Diese Mechanismen lassen sich im vorhandenen Material gezielt unterscheiden.

### Die Literatur geht bereits ueber feste LPs hinaus

**DDA-PDES, WSC 2025**, analysiert Datenabhaengigkeiten auf Ereignisebene und benoetigt keine klassische raeumliche LP-Zerlegung. Die Autoren berichten Vorteile auf bestimmten rechenintensiven Modellen; bei billigen PHOLD-Ereignissen liegen ihre Faktoren dagegen unter eins. Ihr Verfahren setzt unter anderem manuell angegebene Informationen ueber Lese-/Schreibzugriffe und Folgeereignisse voraus; Abhaengigkeitsanalyse und Tabellen kosten selbst Arbeit. Damit ist "Ereignisse statt LPs parallelisieren" bereits Vorarbeit, aber ein konkreter Vergleichspartner fuer die vorhandenen Modelle. [P1]

**AutoThread, IJCAI 2026**, kombiniert einen Physics-Informed Neural Operator, ein Warteschlangenmodell und Online-Anpassung zur Threadwahl in einem Simulationskontext. Die Arbeit zeigt, dass selbst die Idee einer lernenden Auswahl des Parallelisierungsgrades bereits besetzt ist. Ein neuer Beitrag braucht andere abgesicherte Entscheidungen, andere Modellklassen oder eine strengere Kosten- und Transferanalyse. [P2]

AutoThread untersucht die Threadzahl einer zentralisierten Task-Queue. Diese Ressourcenzuteilung weist keine Ereignisunabhaengigkeit nach und ersetzt keinen kausalen Ausfuehrungsnachweis. Aus der dort verwendeten Bezeichnung PINO folgt auch kein Transferbeleg fuer funktionale Linux-Lastmodelle. [P2]

Auch die Verbindung von PDES und ML-Surrogaten besitzt bereits eine eigenstaendige Orchestrierungsliteratur. Einfach einen gelernten Teilprozess an einen Director anzuschliessen ist keine hinreichende Neuheitsbehauptung. [P3]

Weitere Alternativen sind ebenfalls konkret erforscht: *Follow the Leader* wechselt schon 2024 mittels Proben und Prognosen zwischen CPU- und GPU-Ausfuehrung. Andelfinger und Cai vektorisieren 2025 aehnliche, leicht gestoerte Trajektorien zur Gradientenschaetzung auf einem CPU-Kern. Beide sind relevante Gegenbeispiele zur Annahme, Parallelisierung muesse immer entlang der Modellkomponenten erfolgen; beide haben eigene Voraussetzungen und Zusatzkosten. [P22], [P23]

### Forschungsprojekt A: Gepruefte Abhaengigkeitsvertraege fuer Ereignisse

Ein spezifischerer Anschluss an DDA-PDES waere: **Kann ein beschraenkter DEVS-/NSA-DEVS-Modellbereich automatisch sichere Lese-/Schreibmengen, untere Grenzen fuer Folgeereigniszeiten und Regeln fuer Gleichzeitigkeit liefern?** Diese Informationen koennten Ereignisparallelitaet freilegen, wo die feste LP-Grenze stoert.

Der Gegenstand waere eine Modellanalyse oder Uebersetzung mit nachgewiesenen Voraussetzungen. Beliebiger imperativer Code mit Aliasen, dynamischer Speicherstruktur und unbeschraenkten Ereignisketten ist dafuer kein realistischer erster Anspruch. Wo Unabhaengigkeit nicht feststellbar ist, muss der Ausfuehrer die betreffende Reihenfolge bewahren. Deterministische Zufallsstromzuordnung gehoert bei stochastischen Modellen zur Semantik.

Der Vergleich umfasst manuell annotierte DDA-Ausfuehrung, automatisch abgeleitete Angaben, gute serielle Ausfuehrung und LP-Varianten. Neben Korrektheit werden Analysezeit, freigelegte Parallelitaet und gesamte Laufzeit gemessen. Die moegliche Neuheit liegt in der geprueften Ableitung fuer die gewaehlte Modellklasse; dass dieses konkrete Teilproblem bislang ungeloest ist, bedarf einer engeren Literaturpruefung. Der vorhandene DDA-Beitrag benennt automatische Analyse selbst als Weiterarbeit. [P1]

C22 eignet sich dabei besonders zur Semantikpruefung; seine Ereignisse sind nicht allein deshalb gute Beschleunigungskandidaten. Kuenstlich erhoehter Ereignisaufwand kann eine Kostenkurve erklaeren, ersetzt aber keinen Leistungsnachweis an einer Anwendung mit entsprechend aufwendigen realen Ereignissen. Wenn die Analyse unsicher ist, zu wenig Parallelitaet freilegt oder mehr kostet als sie spart, scheitert der Beschleunigungsanspruch. Ein formaler Nachweis oder eine erklaerte Analysegrenze kann trotzdem ein eigenstaendiges Ergebnis sein.

### Begleitstudie: Vorhersagbare Wahl der Parallelisierungsebene

**Hypothese:** Ein kurzer Pilotlauf zusammen mit strukturellen Abhaengigkeitsmerkmalen kann erkennen, welche Ausfuehrungsform fuer ein definiertes Studienziel wirtschaftlich ist, einschliesslich der Entscheidung fuer einen seriellen Lauf.

Zu vergleichen waeren:

1. Ein guter serieller Ausfuehrer mit passenden Kalendern und kompilierten Ereigniskernen.
2. Konservative und optimistische LP-Zerlegung mit mehreren Partitionierungen.
3. Ereignisweise Parallelisierung fuer Faelle, in denen eine korrekte Unabhaengigkeitsanalyse moeglich ist.
4. Unabhaengige Replikationen oder Parameterfaelle auf mehreren Prozessen.
5. Bei passenden Modellen vektorisierte oder GPU-gebuendelte Ensembles; bei geeigneter Zeitstruktur ein gesonderter Parallel-in-Time-Vergleich.

Die Ziele muessen getrennt werden: Zeit fuer eine einzelne Trajektorie, Durchsatz vieler Faelle, Zeit bis zur gleichen Schaetzgenauigkeit bei gleicher vorgegebener statistischer Absicherung und gesamte CPU-/GPU-Arbeit. Ein Ensemble verbessert nicht notwendigerweise die Latenz eines einzelnen Laufs. Parallel-in-Time benoetigt einen geeigneten Grobpropagator und kann an Ereignissen oder Korrekturarbeit scheitern; es ist eine zusaetzliche Versuchshypothese, keine garantierte Ausweichloesung.

Verteilte Simulation kann ausserdem wertvoll sein, weil ein Modell den Speicher eines Rechners uebersteigt oder getrennte Simulatoren gekoppelt werden muessen. Dann sind Kapazitaet und Kopplungsfaehigkeit eigene Ziele. Ein fehlender Speedup widerlegt diesen Nutzen nicht; er muss nur korrekt benannt werden.

Das Auswahlverfahren bekommt nur Informationen aus dem Pilotbudget. Eine vollstaendige spaetere Trajektorie darf nicht unbemerkt als Auswahlmerkmal dienen. Gute Baselines sind eine konstante Strategie, einfache analytische Regeln, eine kleine Entscheidungsregel und bestehende adaptive Verfahren wie AutoThread, soweit deren Voraussetzungen passen. Erst danach ist ein NO-Vergleich sinnvoll.

**Moeglicher neuer Beitrag:** Eine ueber mehrere Modellfamilien und Maschinen gepruefte Auswahlregel mit bezifferten Fehlentscheidungs- und Pilotkosten. Insbesondere sollte sie verlaesslich erkennen, wann eine vorgeschlagene Parallelisierung zu langsam ist. Dazu gehoeren Interaktionen zwischen Ereignisarbeit, Abhaengigkeit, Aktivitaetsverteilung und geforderter Genauigkeit. Ein trainierter Klassifikator ohne diese Analyse waere ein deutlich schwaecherer Beitrag.

**Negativkriterium:** Die adaptive Auswahl muss einschliesslich Pilot, Analyse und Umschaltung gegen die staerkste anwendbare einfache Baseline bestehen: eine gute feste Ausfuehrung, eine vorab festgelegte analytische oder schwellenbasierte Regel und vorhandene adaptive Verfahren. Ein Gewinn nur gegen eine unguenstig gewaehlt feste Threadzahl begruendet den neuen Mechanismus nicht. Ein nachtraegliches Oracle beziffert den verbleibenden Auswahlverlust; seine vollstaendige Ergebniskenntnis darf nicht als kostenlos nutzbare Laufzeitinformation dienen.

## 5. DEVS und NSA-DEVS: Semantik als eigenstaendiger Forschungswert

NSA-DEVS ist kein unbesetztes Thema. Ein konkreter Simulator wurde bereits 2023 beschrieben. Die 2026 veroeffentlichte Monographie von Jammer beschreibt laut Kurzfassung einen vollstaendigen NSA-DEVS-Formalismus, dessen Anwendung auf ein komplexes Produktionsmodell und darauf aufbauende Simulationsstudien auf einem HPC-System. Der hier gepruefte Abstract belegt diese Forschungsrichtung, erlaubt aber keine Aussage ueber konkrete Skalierungsfaktoren oder die verwendete Parallelisierungsstrategie. [P4], [P24]

Das Repository implementiert einen engeren Ausschnitt: `HyperTime` besteht aus rationaler Makrozeit und ganzzahligem Mikroschritt. Die Scheduler-Dokumentation grenzt die Relaiskette von einem allgemeinen gekoppelten NSA-DEVS-Simulator ab; der C22-Adapter ist ein Simulator fuer ein einzelnes atomares Modell. Diese Technik kann nuetzliche superdichte Ordnungen ausdruecken, ist aber keine Implementierung des gesamten hyperreellen Zahlkoerpers und noch kein allgemeiner Kompositionsnachweis. [R10]

Eine beschraenkte Zeitrepraesentation ist fuer sich kein Mangel: Auch die publizierte NSA-DEVS-Implementierung verwendet einen Ausschnitt der Form `a + b*epsilon`. Entscheidend ist, welche Modelloperationen und Ordnungsregeln die konkrete Darstellung korrekt erhaelt. [P24]

Ein konkretes Beispiel liefert C16: Tagesereignisse bei `(7k, 0)` werden vor der Wochenabrechnung bei `(7k, 1)` behandelt. Die fachliche Frage, welche Restaurants die Oeffnungsentscheidung sehen, wird damit explizit. Eine andere Reihenfolge kann eine andere Entwicklung liefern, obwohl alle Ereignisse auf derselben gewoehnlichen Wochenzeit liegen. [R11]

### Forschungsprojekt B: Welche Transformationen erhalten die Beobachtungen?

**Hypothese:** Fuer einen klar abgegrenzten Modellbereich lassen sich pruefbare Bedingungen an Ereignisse, Konfluenz und Beobachtungspunkte formulieren, unter denen Kalenderwechsel, Zusammenfassung von Ereignissen oder Parallelisierung dieselben fachlichen Beobachtungen erzeugen.

Geeignete Ausgangsfaelle sind gleichzeitige Ankunft und Bedienende in C22, Oeffnung und Abrechnung in C16, Ressourcenfreigabe und neuer Auftrag in C02 sowie hybride Ketten mit Reset und anschliessendem Guard. Die Referenz muss festlegen, was ein gleichzeitig eintreffendes Ereignis bedeutet. Eine willkuerliche FIFO-Reihenfolge ist keine Erklaerung dieser Bedeutung.

Fuer stochastische Modelle ist festzulegen, ob pfadweise Aequivalenz unter einer definierten Kopplung der Zufallszahlen oder Gleichheit der Ausgabeverteilungen behauptet wird. Gleiche Seeds allein sichern keine pfadweise Vergleichbarkeit, wenn eine andere Ausfuehrungsreihenfolge Zufallszahlen anderen Ereignissen zuweist. Fuer entsprechende Tracepruefungen muessen Zufallsstroeme stabil an logische Entitaeten beziehungsweise Ereignisidentitaeten gebunden werden.

Untersucht werden sollten drei verschiedene Eigenschaften:

- **Semantische Eindeutigkeit:** Sind konkurrierende Ereignisse kommutativ, oder benoetigt das Modell eine ausdrueckliche Konfluenzregel?
- **Ausfuehrungsinvarianz:** Bleibt die festgelegte Beobachtung bei Kalender, Threadzahl oder Partition gleich? Interne Ausfuehrungsreihenfolgen duerfen abweichen, wenn die definierte Beobachtungsaequivalenz erhalten bleibt.
- **Terminierung:** Sind Mikroereignisketten endlich? Ein wachsender Mikroindex beseitigt keine unendliche Kaskade und beweist keine Freiheit von Zeno-Verhalten.

**Moeglicher neuer Beitrag:** Eine gepruefte Uebersetzung fuer einen praktisch relevanten Teilbereich zwischen expliziten Gleichzeitigkeitregeln und einer effizient ausfuehrbaren Ereignisrepraesentation; dazu ein Konformitaetskorpus mit kleinen Gegenbeispielen und einem Beweis fuer die behaupteten Transformationen. Der Neuheitsanspruch liegt in der konkreten Uebersetzung, ihren Voraussetzungen oder einem neuen Analyseverfahren. Allgemeine Trace-Vergleiche, exakte Zeitstempel und bekannte Kommutativitaetsargumente sind fuer sich allein nicht neu.

Eine gleichwertige Anwendungsvariante untersucht, ob verschiedene fachlich begruendbare Gleichzeitigkeitsregeln die Rangfolge von Queue-Policies, Verluste oder Grenzwertueberschreitungen aendern. Das ist eine Frage nach der Empfindlichkeit einer Entscheidung gegen Modellannahmen. Wenn sich keine bedeutsamen Unterschiede zeigen, ist auch das ein Ergebnis; die Semantik darf nicht kuenstlich veraendert werden, nur um einen Vorteil zu erzeugen. Das aktuelle SNE-Inhaltsverzeichnis vom Dezember 2026 fuehrt bereits QRUNAP2 mit Cross-Engine-Verifikation auf. Verifiziert wurden hier Titel und Publikationshinweis, keine Detailergebnisse; ein weiterer allgemeiner Enginevergleich allein waere daher besonders sorgfaeltig abzugrenzen. [P25]

Diese Richtung kann wertvoll sein, selbst wenn die resultierende Engine nicht schneller wird. Sie beantwortet, ob verschiedene Implementierungen ueberhaupt dasselbe Modell ausfuehren. Bei C14 zeigt bereits die Projektdokumentation, dass alternative Lesarten einer Regel erhebliche Auswirkungen auf Kosten haben koennen. Dort muss zuerst die Modellbedeutung geklaert werden, bevor eine Laufzeitdifferenz sinnvoll interpretiert wird. [R12]

## 6. Kontinuierliche und hybride Numerik: QSS und NO offen vergleichen

### QSS braucht einen passenden Strukturvorteil

Die beobachtete Langsamkeit ist als Messergebnis ernst zu nehmen. Steifheit allein entscheidet den Vergleich jedoch nicht. Fuer QSS ist auch relevant, ob nur wenige Zustandskomponenten aktiv sind und ein Ereignis nur einen kleinen Teil der rechten Seite aktualisieren muss. Ein dichter, synchron aktiver kleiner Zustand bietet wenig Gelegenheit, diesen Vorteil auszunutzen. Ein starker impliziter zeitdiskreter Solver bleibt deshalb eine notwendige Baseline.

Die 2026 erschienene Arbeit zur **Aktivitaetshomogenitaet** untersucht genau solche Strukturfragen. Sie enthaelt bereits Ideen zur Methodenwahl und zu gemischten Verfahren. Die 2026 online publizierte allgemeine LIQSS-Konstruktion erweitert ausserdem die Verfahrensfamilie. Ein weiterer allgemeiner Satz "QSS lohnt sich bei heterogener Aktivitaet" waere deshalb keine neue Erkenntnis. [P5], [P6]

Eine aussagekraeftige Studie braucht native beziehungsweise generierte sparse Implementierungen, dichte und sparse Jacobi-Varianten und problemgerechte RK/BDF-/Multirate-Vergleiche. Der CIFASIS-Solver ist ein relevanter externer Implementierungspartner. Gemischte QSS/zeitdiskrete Integratoren existieren bereits ebenfalls. [P7], [P8]

Eine engere offene Frage lautet: **Laesst sich die guenstige Methode bei wandernden aktiven Regionen und diskreten Moduswechseln rechtzeitig erkennen, ohne den Gewinn durch Erkennung, Zustandsuebergabe oder Fehlernachweis wieder zu verlieren?** Dafuer muessen auch Grenzereignisse zwischen Teilverfahren korrekt bleiben. C19R und die Saite bieten Aktivitaets- und Ausbreitungsmuster; C07/C09 liefern hybride Ereignisse. Ein kleines Parametergitter mit kontrolliert variierter Sparsity, Steifheit und Ereignisdichte kann die Mechanismen besser trennen als eine einzige grosse Demonstration.

### Neural Operators: Wiederholte Anfragen und passende Zielgroessen

Der Preprint von Huang und Stuart vom September 2026 untersucht NO gegen problemangepasste klassische Solver. Selbst bei voll amortisierten Trainingskosten finden sie unterschiedliche Kosten-Genauigkeitsbereiche; die erforderliche Genauigkeit und die vorhergesagte Zielgroesse sind entscheidend. Das stuetzt eine differenzierte Auswahl, keine universelle Ueberlegenheit eines Verfahrens. [P9]

Fuer die Gesamtkosten einer neuen Anwendung ist zusaetzlich zu pruefen:

\[
C_{\mathrm{Daten}}+C_{\mathrm{Training}}
 +N(C_{\mathrm{Inferenz}}+C_{\mathrm{Pruefung}}
 +p_{\mathrm{Fallback}}C_{\mathrm{Referenz}})
 < N C_{\mathrm{Referenz}}.
\]

Das ist ein vereinfachtes Amortisationsmodell. Es setzt unter anderem vergleichbare Anfragen und additive Zusatzkosten voraus. Ist bereits der erwartete Aufwand je Anfrage groesser als die direkte Referenzrechnung, hilft keine grosse Zahl N. Eine bessere Entscheidungsqualitaet kann trotzdem einen Nutzen begruenden; dieser muss dann eigens gemessen werden.

Interessante Rollen sind Vorconditionierung, Warmstarts, lokale Korrekturen, reduzierte Zielgroessen oder ein schneller Kandidatenfilter mit unabhaengiger Nachrechnung. Auch diese Rollen besitzen umfangreiche Vorarbeit. Der Beitrag muss deshalb beispielsweise in einem neuen Fehlervertrag an Ereignisgrenzen, einer nachgewiesenen Generalisierung oder einer bisher unzugaenglichen Anwendung liegen.

Im Modellierungsbereich verdient ausserdem die Kopplung algebraischer Zwaenge Aufmerksamkeit: Die FMI-Arbeit zu DAE-Schnittstellen auf der American Modelica/FMI Conference 2026 adressiert Grenzen schwarzer Schnittstellen fuer solche Systeme. Fuer ein eventuelles FV-LBM- oder DAE-Kopplungsprojekt sind Erhaltung, Konsistenz und Behandlung von Moduswechseln bessere erste Forschungsfragen als die Wahl einer NO-Architektur. Der Entwurfszweig zu Studie 135 ist noch kein abgenommener numerischer Wirksamkeitsnachweis. [P10], [R13]

## 7. Inverse Simulation und Lernen an Ereignissen

Vorwaertssimulation beantwortet, was ein gegebenes Modell erzeugt. Viele wertvolle Aufgaben fragen stattdessen: Welche Parameter, Anfangszustaende, Ereignisregeln oder aeusseren Einwirkungen sind mit beobachteten Daten vereinbar?

Bei einem Guard `g(x(t), theta) = 0` haengt die Ereigniszeit meist von `theta` ab. Wer nur durch die glatten Integrationsschritte differenziert und diese Zeitabhaengigkeit ignoriert, kann einen fuer die Optimierung falschen Gradienten erhalten. Zugleich kann sich bei einer Parameteraenderung die Ereignisreihenfolge aendern. Dann ist ein lokal korrekter Gradient nicht automatisch ueber diese Grenze hinweg gueltig.

Aktuelle Arbeiten machen diese Grenze ausdruecklich: Matei et al. behandeln 2026 DAEs mit zustandsabhaengigen Ereignissen; ihre Gradienten gelten lokal bei fester Ereignisreihenfolge und transversalen Guard-Durchgaengen. Vilar und Saiz kombinieren 2026 exakte diskrete Vorwaertspfade mit einem glatten Rueckwaertssurrogat. Dabei muss man statistisch korrekte Vorwaertspfade und die Eigenschaften eines Surrogatgradienten getrennt bewerten; aus ersteren folgt kein automatisch unverzerrter Gradient. [P11], [P12]

### Forschungsprojekt C: Inferenz ueber Ereignisgrenzen hinweg

**Hypothese:** Eine explizite Erkennung unsicherer Ereignisfolgen und ein Wechsel zwischen lokalen Gradienten und robusteren Suchschritten verbessert Kalibrierung oder Versuchsplanung gegenueber blindem Differenzieren.

Als erste kontrollierte Probleme eignen sich ein Stiftpendel mit Anschlag, Tankumschaltungen oder ein Warteschlangenmodell, in dem Ankunft, Bedienende und Abbruch in konkurrierender Reihenfolge auftreten. Gemessen werden Parameterfehler, Ereigniszeitfehler, rekonstruierte Modusfolge, Optimierungsbudget und die Kalibrierung der Unsicherheitsintervalle. Referenzen sind zentrale Differenzen mit Schrittweitenstudie, geeignete Sensitivitaets-/Adjungiertenverfahren sowie eine robuste gradientenfreie Methode. Bei stochastischen Modellen gehoeren gemeinsame Zufallszahlen beziehungsweise geeignete Score- oder Pfadgradientenverfahren dazu.

**Moeglicher neuer Beitrag:** Bedingungen oder Diagnosekriterien, unter denen lokale Gradienten fuer die konkrete hybride Klasse unzuverlaessig werden, und ein nachweislich besserer Umgang mit dieser Situation. Eine neue Bibliothek, die nur vorhandene Adjungiertenformeln implementiert, waere noch kein solcher Beitrag.

Eine zweite Variante betrifft die **Identifizierbarkeit**: Zwei Parameterkombinationen koennen nahezu dieselbe Mittelkurve erzeugen und sehr unterschiedliche Extremereignisse vorhersagen. Aktuelle Arbeiten zu amortisierter Inferenz in Agentenmodellen und zur Kalibrierung ungenauer stochastischer Simulatoren zeigen, dass dieser Bereich bereits aktive Methoden besitzt. C17 und C16 koennten untersuchen, welche zusaetzlichen zeitlichen, raeumlichen oder ereignisbezogenen Beobachtungen die Mehrdeutigkeit tatsaechlich aufloesen. [P13], [P14]

## 8. Reine Anwendungen: Welche Fragen sich aus ARGESIM entwickeln lassen

Ein Anwendungsbeitrag benoetigt keinen neuen Integrator. Er benoetigt eine relevante Frage, ein fuer diese Frage glaubwuerdiges Modell und ein Ergebnis, das ueber das erneute Loesen der Benchmarkaufgabe hinausgeht. Die folgende Tabelle unterscheidet vorhandene Versuchstraeger von vorgeschlagenen Erweiterungen. [R11], [R12], [R14], [R15]

| Versuchstraeger | Vorgeschlagene Anwendungsfrage | Entscheidende Zielgroesse | Zusaetzlich erforderlich |
| --- | --- | --- | --- |
| C02, flexibles Montagesystem | Welche WIP- und Dispatching-Politik bleibt bei Ausfaellen und Lastwechseln nahe der Blockierungsgrenze brauchbar? | Durchlaufzeitverteilung, Ausstoss, WIP und Deadlock-Wahrscheinlichkeit gemeinsam | Unsichere Last-/Ausfallmodelle und belastbare Randfallstatistik |
| C06, Notaufnahme | Welche Personal- und Prioritaetsregeln verhindern extreme Wartezeiten einzelner Klassen? | Wartezeitschwellen je Klasse, Auslastung und Tagesabschluss | Individuelle Verlaufsdaten statt nur Tagesmitteln; externe Daten fuer reale Anwendungsaussagen |
| C08, Kanal und Schleuse | Welche Steuerungsregel gewinnt unter einem festen Experimentbudget mit vorgegebener Auswahlzuverlaessigkeit? | Wahrscheinlichkeit einer falschen Policy-Auswahl und Rechenaufwand | Sequenzielle Budgetzuteilung gegen die bereits vorhandenen CRN-/Antithetik-Baselines |
| C14, Lieferkette | Welche Bestellregel bleibt unter mehreren plausiblen Modellinterpretationen gut? | Fehlmengenkosten, obere Kostenschwanzbereiche und Rangstabilitaet | Explizite Menge zulassiger Modellvarianten und Daten zu ihrer Plausibilitaet |
| C16, Restaurantdynamik | Welche Mechanismen erzeugen Konzentration, Aussterben oder starke raeumliche Ungleichheit? | Verteilungen und Uebergangswahrscheinlichkeiten neben mittleren Restaurantzahlen | Beobachtungsmodell, Identifizierbarkeit und Validierung weiterer Zielgroessen |
| C17, Epidemie als CA/ODE | Wann stimmen eine aggregierte Beschreibung und ein raeumliches Modell bei Interventionsvergleichen ueberein? | Rangfolge, Aussterbewahrscheinlichkeit und Peak-Verteilung | Variation von Netzwerk/Initialisierung und getrennte Kalibrierung und Pruefung |
| C19R, Grundwasser | Welche Pump- oder Messstrategie bleibt bei ungewisser Durchlaessigkeit und Quelle wirksam? | Durchbruchswahrscheinlichkeit, Restbelastung, Wasser-/Kostenaufwand | Raeumliche Konvergenz, heterogene Felder, inverse Unsicherheit und externe Anwendungsdaten |
| C20, komplexe Produktion | Welche Freigabe- und Ressourcenpolitik begrenzt seltene schwere Verspaetungen? | Auftragsspezifische Verspaetungsschwaenze statt nur Run-Mediane | Kontrollierte Nachfrage-/Stoerungsvariation und Risikoschaetzung |
| C22, nichtstandardisierte Warteschlangen | Wann kehrt eine Regel mit guten Mittelwerten ihre Vorteile bei stark schwankender Last um? | Hohe Quantile, Abbruch, Fairness zwischen Klassen und Policy-Rangfolge | Saubere Gleichzeitigkeitsemantik und unabhaengige Schaetzung seltener Ereignisse |

### Ein besonders klarer Anwendungsversuch: Rangwechsel bei seltenen Ereignissen

Fuer C20 oder C22 koennte man eine kleine Menge von Betriebsregeln vergleichen, waehrend Auslastung, Burststaerke, Ausfalldauer und Informationsverzoegerung kontrolliert variieren. Die eigentliche Aussage waere beispielsweise, dass eine bei mittlerer Last guenstige Regel in einem praezise beschriebenen Bereich die Wahrscheinlichkeit schwerer Verspaetungen erhoeht, und welcher Mechanismus diesen Rangwechsel verursacht. Das ist eine testbare Hypothese, kein vorweggenommenes Ergebnis.

Ein schneller Surrogatwert fuer die mittlere Wartezeit reicht dafuer nicht. Benoetigt werden direkte Simulation mit Fehlerintervallen und bei sehr seltenen Ereignissen eine passende Varianzreduktion. Zhao und Chen untersuchen 2025 bereits lernunterstuetztes Importance Sampling fuer Tandemwarteschlangen. Ein neuer Beitrag muss daher etwa nichtstationaere Lasten, komplexe Policies oder eine belastbare Uebertragung der Schaetzguete auf die Policy-Auswahl behandeln. [P15]

Multifidelity-Auswahl ist ebenfalls ein aktuelles Anwendungsgebiet: Li et al. untersuchen 2026 die Auswahl von Ladeinfrastrukturen mit unterschiedlichen Simulationsgenauigkeiten und einem festen Budget. Diese Arbeit ist eine konkrete methodische Nachbarschaft fuer Produktion, Schleusen oder Warteschlangen. Ein eigenes Experiment muss zeigen, wann billige Approximationen die Rangfolge erhalten und wann gezielte genaue Nachrechnungen notwendig werden. [P16]

Fuer C22 ist zudem die neue Release-Queue-Arbeit von Junglas, Pawletta und Jammer 2026 direkt angrenzend. "Komplexe Warteschlangenregeln allgemein modellieren" ist deshalb keine freie Neuheitsnische. Eine anwendungsbezogene Unsicherheits-, Risiko- oder Vergleichsstudie kann dennoch neue Erkenntnisse liefern. [P17]

## 9. Neural Operator im Linux-Kernel: moeglich, aber zuerst die richtige Funktion finden

### Was bereits existiert

Lernende Kernelpolitik ist ein aktives Forschungsfeld. `sched_ext` stellt offiziell eine BPF-Schnittstelle fuer Scheduler bereit. Fehler oder festhaengende ausfuehrbare Tasks koennen zur normalen Schedulingklasse zurueckfuehren. Diese Absicherung ersetzt keinen Nachweis von Fairness, Antwortzeit oder der Guete einer Vorhersage. [P18]

`cache_ext` wurde auf SOSP 2025 als anpassbare Page-Cache-Politik vorgestellt. Das veroeffentlichte Artefakt verwendet einen modifizierten Linux-6.6.8-Kernel. Man darf deshalb seine Eingriffspunkte nicht als bereits beliebig verfuegbare Standard-BPF-Funktionen eines unveraenderten Kernels behandeln. [P19]

**LearnedCache**, Preprint, Revision Juli 2026, setzt kleine Perzeptrons auf diesem Rahmen ein. Die Detailauswertung zeigt Grenzen: Bei hohem Cache-Druck ist eine aufwendigere Ranking-Variante wegen ihres Overheads unbrauchbar; bestehende Kernelheuristiken gewinnen auf einem Teil der realen Traces. Das Problem "bessere Vorhersage kostet zu viel" tritt also hier genauso auf wie bei PDES. [P20]

**LAPS**, Preprint, Revision Oktober 2026, klassifiziert Lasten und waehlt vorbereitete Schedulerpolitiken mit XGBoost und Tabellen. Das ist die aktuelle Fassung der frueher als Mixture-of-Schedulers beschriebenen Arbeit. Es handelt sich um eine langsamere Policy-Auswahlschleife, nicht um einen NO-Aufruf bei jedem Taskwechsel. Die Hardwareanpassung umfasst erneute Profilierung; sie darf nicht mit kostenloser Uebertragung auf beliebige Hardware verwechselt werden. [P21]

Mit **Heimdall, EuroSys 2025**, liegt zudem ein begutachteter Beitrag zu kleinen neuronalen Modellen fuer Storage-I/O-Admission vor. Die Arbeit verbindet geeignete Labels und Merkmale mit einer auf geringe Inferenzkosten ausgelegten Implementierung. Sie ist eine konkrete Systemanwendung, aber kein NO-Verfahren. [P26]

Damit sind "ML im Kernel", "gelernten Cache bauen" und "Scheduler automatisch auswaehlen" allein keine neuen Forschungsbeitraege. In der gezielten Recherche fand sich kein belastbarer allgemeiner Nachweis, dass ein FNO im Linux-Scheduling-Hotpath einen Nettovorteil bringt. Diese Suchbeobachtung ist kein Beweis, dass es keine entsprechende Vorarbeit gibt.

### Was ein echter Operator hier lernen koennte

Ein sinnvolles NO-Problem waere eine Abbildung von zeitlich oder raeumlich verteilten Eingaben auf einen zukuenftigen Verlauf, beispielsweise:

\[
\mathcal G_\theta:
\bigl(\mathcal H_t,\pi_{[t,t+T]},\eta\bigr)
\longmapsto
\{\widehat q_i(\tau),\widehat Q_{\ell_i}(\alpha,\tau)\}_{\tau\in[0,T]}.
\]

Die Historie H_t enthaelt beispielsweise Ankunftsintensitaeten, Warteschlangen, Speicher-/I/O-Druck und bisherige Ressourcenentscheidungen. Die Kandidatenpolitik pi ist entweder eine kuenftige Entscheidungsregel oder, im einfacheren Fall, ein vorgegebener Allokationsverlauf. Eta bezeichnet die Annahmen oder Prognosen zur kuenftigen Last. Die Ausgaben sind bedingte Prognosen fuer Rueckstaende und Latenzquantile zum Niveau alpha je Ressourcengruppe; aus der Vergangenheit folgt kein exakt bestimmter kuenftiger Zufallspfad. Die Gleichung ist ein Forschungsentwurf, kein vorhandenes Kernelmodell.

Ein echter Vorteil gegenueber einem kleinen Standardpraediktor waere etwa Uebertragbarkeit zwischen Messrastern, variabler Zahl von Queues oder bisher ungesehenen Burstformen bei brauchbarer Genauigkeit. Ein FNO garantiert diese Eigenschaften nicht durch seinen Namen. Fuer unregelmaessige CPU-/NUMA-/Queue-Topologien kann eine andere Operatorrepraesentation passender sein. Wenn ein kompakter Merkmalsvektor die Aufgabe bereits loest, sind lineare Modelle, Queueing-/Fluidmodelle, EWMA, kleine MLPs oder Baeume starke Baselines.

### Forschungsprojekt D: Vorausschauende Ressourcenpolitik mit messbaren Prognosekosten

**Hypothese:** Eine funktionale Vorhersage verbessert Entscheidungen bei wechselnden Lastphasen ausreichend, um Datenerfassung, Inferenz, Policy-Wechsel und Fehlprognosen zu bezahlen. Zu pruefen ist die Hypothese gegen eine reaktive gute Policy und gegen eine einfache vorausschauende Baseline.

Ein gestufter Versuch waere wissenschaftlich sauber:

1. Ein DEVS-/Warteschlangensimulator erzeugt kontrollierte Lasten mit bekanntem Mechanismus. Er dient zur Fehlersuche und zur Identifikation aussichtsreicher Regime.
2. Aufgezeichnete und zeitlich getrennte reale Lasten pruefen die Vorhersage. Training und Test werden nach ganzen Workloads/Phasen getrennt; zufaellig gemischte Nachbarfenster erzeugen sonst leicht Leckage.
3. Ein langsameres Modell im User Space liefert begrenzte Policy-Parameter an eine kleine Kernelpolitik. Der gewaehlte Kernel, die verfuegbaren Hooks und das Verhalten bei veralteten Parametern werden festgehalten.
4. Erst ein kontrollierter Systemversuch misst den Nettogewinn bei konkurrierenden Tasks. Eine Offline-Vorhersage auf einem Trace ist noch kein kausaler Nachweis fuer eine neue Schedulerpolitik.

Gemessen werden Durchsatz, hohe Latenzquantile, Ressourcenverbrauch, Fairness, Anpassungszeit und komplette Zusatzkosten. Bei Policy-Wechseln veraendert die Aktion auch die spaeteren Messdaten. Ein Modell, das nur unter der alten Policy trainiert wurde, darf nicht ohne Pruefung als kontrafaktischer Simulator eingesetzt werden.

**Moeglicher neuer Beitrag:** Ein klar nachgewiesener Transfer- oder Vorhersagevorteil, eine kontrollierte Fehlergrenze fuer Entscheidungen oder eine zuvor nicht wirtschaftliche Systemanwendung. "FNO in Kernel-C uebersetzen" waere primaer eine Implementierungsleistung. Direkte Inferenz im Kernel wird erst interessant, wenn die Vorteile gegenueber der User-Space-Variante nachgewiesen sind und die konkreten Ausfuehrungs- und Ressourcenbedingungen passen.

**Negativkriterium:** Ohne belastbaren End-to-End-Gewinn gegen eine gute Heuristik beziehungsweise einen einfachen Praediktor ist das groessere Modell fuer diese Anwendung nicht gerechtfertigt. Ein Gewinn nur auf bekannten Traces traegt den behaupteten Transferbeitrag nicht; eine eng begrenzte Anwendung muesste ihren Nutzen separat nachweisen. Der Simulator kann trotzdem als reproduzierbarer Test fuer andere Ressourcenpolitiken wertvoll bleiben.

## 10. Gemeinsames Versuchsprotokoll und naechste Arbeit

Die folgenden Arbeitsschritte sind eine vorgeschlagene Versuchsfolge. Diese Dokumentationsaenderung startet keine neuen Trainings-, MPI- oder Kernelkampagnen.

### Zuerst eine kleine, beweiskraeftige Auswahl

Fuer die Ausfuehrungsfrage: C19R, Saitenpraefix und ein diskretes Produktions-/Queue-Modell. Fuer Semantik: zwei gezielt konstruierte Gleichzeitigkeitsfaelle und C16/C22. Fuer eine reine Anwendung: ein C20- oder C22-Policyvergleich mit einer klar definierten Risikogroesse. Die Linux-Idee beginnt mit einer Kostenrechnung und einer vorhandenen starken Baseline, nicht sofort mit einem neuen Kernelmodul.

Die Auswahl muss nicht alle Richtungen zugleich finanzieren. Eine kleine Vorstudie je ernsthaftem Kandidaten kann zeigen, ob Daten, Effektgroesse und methodische Luecke fuer ein groesseres Projekt reichen.

### Vor jeder neuen Kampagne festlegen

- Fragestellung, fachliche Zielgroesse, minimale relevante Verbesserung und zulaessiger Fehler.
- Modell, Parameterraum, Randfaelle, Seeds, Quellstand und unabhaengige Referenz.
- Vergleichbare Genauigkeit und Arbeitsmenge; bei stochastischen Modellen eine passende Unsicherheitsauswertung.
- Kompilierung, Datenstrukturen, Kernbindung, physische Kerne, SMT, Speicher und Initialisierungs-/I/O-Grenzen.
- Saemtliche Zusatzkosten: Pilot, Graphanalyse, Datengewinnung, Training, Guard, Fallback, Kommunikation und Nachrechnung.
- Getrennte Trainings-, Auswahl- und Testfamilien; Transfer auf bisher ungenutzte Lasten und wenigstens eine andere Konfiguration.
- Abbruchkriterium, wenn die einfache Baseline ausreicht oder die behauptete Luecke bereits geschlossen ist.

Paired Designs und gemeinsame Zufallszahlen sind dort nuetzlich, wo die Kopplung sinnvoll definiert ist. Wiederholungen benoetigen eine zur beobachteten Streuung passende Anzahl; ein einzelner Bestwert reicht fuer einen Leistungsnachweis nicht. Korrektheit und Laufzeit werden getrennt geprueft: Eine schnelle falsche Ereignisfolge darf nicht als bessere Simulation gewertet werden.

### Welche Ergebnisse eine Publikation tragen koennten

| Ergebnis | Wissenschaftlicher Gehalt |
| --- | --- |
| Eine Vorhersageregel mit nachvollziehbarem Versagensbereich | Uebertragbare Erklaerung fuer Methodenauswahl statt einer neuen Rangliste |
| Ein Gegenbeispiel mit allgemeiner Ursache und Korrektur | Zeigt, wann eine verbreitete Modell-/Ausfuehrungstransformation nicht gueltig ist |
| Eine sauber abgesicherte Anwendungsentscheidung | Belegt einen relevanten betrieblichen Nutzen unter definierter Unsicherheit |
| Ein nachgewiesener Transfergewinn eines Operators | Zeigt, warum die funktionale Repraesentation ihren Aufwand rechtfertigt |
| Ein sorgfaeltiges negatives Ergebnis | Wertvoll, wenn Baselines stark sind und die Grenze ueber einen Einzelfall hinaus erklaert wird |

Die schwache Variante waere jeweils eine neue Softwarehuelle mit einem guenstigen Einzelplot. Die starke Variante verbindet Mechanismus, kontrollierten Vergleich und einen klar begrenzten Geltungsbereich.

## 11. Einordnung in die drei Baende

Band I kann Modellbedeutung, formale Semantik, Beobachtbarkeit im weiten Sinn, Identifizierbarkeit und Unsicherheit verbinden. Band II kann Diskretisierung, Kalender, kausale Abhaengigkeit, Parallelitaetsebenen und Kosten-Genauigkeitsbeziehungen zusammenfuehren. Band III kann inverse Probleme und Anwendungsentscheidungen aus Produktion, Logistik, Umwelt, Agentenmodellen oder Betriebssystemen behandeln. Regelung bleibt dabei eine moegliche Anwendung unter mehreren. [R1]

Eine gemeinsame Leitfrage fuer alle drei Baende lautet:

> Welche Teile einer Modellrechnung muessen fuer die gewuenschte Aussage korrekt bleiben, und welche Arbeit kann man kontrolliert vermeiden, approximieren oder parallel ausfuehren?

Diese Frage laesst Raum fuer einen neuen Formalismus, bessere Numerik, andere Ausfuehrung und eine rein fachliche Anwendung. Sie verlangt keinen vorab festgelegten Gewinner.

## Quellen

### Repository: Quellen am geprueften Hauptzweig-Commit

- [R1] README: Umfang, Buchstruktur und Labore.
- [R2] ARGESIM_COVERAGE: Implementierungs- und Validierungsstatus.
- [R3] `kennzahlen.csv`: archivierte Skalierungszeiten und Wiederholungszahlen.
- [R4] `diagnose_pdes.csv`: Ereignis-, Kommunikations- und Rollbackzaehler.
- [R5] Archivbeschreibung und Grenzen von Vollversuchen, Praefixen und Referenzen; der dort verlinkte `quellstand.json` dokumentiert die Archivprovenienz.
- [R6] Band II, Kapitel 20: Einprozess-Testrahmen und Synchronisationsmethoden; korrespondierend `nsa_devs/pdes.py`.
- [R7] QSS_SOLVERS: Implementierung und Grenzen des portablen Backends.
- [R8] C13-MPC-Studie: Konstruktion der linearen Rollouts; gespeicherte Werte in `docs/quality/grand_revision/traceability/data/m4_mpc_crane_study.json`.
- [R9] C19R-/Saiten-Entscheidungsstudie: gespeicherte Ergebnisdaten.
- [R10] HyperTime: Repraesentation und ausdrueckliche Begrenzung auf superdichte Zeit; ergaenzend `nsa_devs/scheduler.py` und C22-Modell.
- [R11] C16-DEVS-Spezifikation: Tages- und Wochenereignisse.
- [R12] C14-Validierung: Regelinterpretationen und Vergleichsgrenzen.
- [R13] Studie 135, separater Entwurfszweig: FV-LBM-Vertrag und mathematischer Arbeitsstand.
- [R14] Modellverzeichnis: C02, C06, C08, C17, C19R, C20 und C22 als Anwendungsanker.
- [R15] C02-Implementierung: Auslastung, Umlaufbestand und Deadlock-Grenzen.

### Primaerliteratur und offizielle Projektquellen

- [P1] Jensen et al. (WSC 2025): *DDA-PDES: A Data-Dependence Analysis Parallel Discrete-Event Simulation Framework for Event-Level Parallelization of General-Purpose DES Models*. Konferenzbeitrag.
- [P2] Su et al. (IJCAI 2026): *Hybrid-Adaptive Thread Tuning to Mitigate Simulation Execution Bottlenecks in High-Performance Reinforcement Learning Inference*. AutoThread; DOI 10.24963/ijcai.2026/42. Konferenzbeitrag mit Code.
- [P3] Brown et al. (PADS 2025): *Directing PDES and Surrogate Models in Loosely Coupled Hybrid Simulations*, DOI 10.1145/3726301.3728419. Verlinkt ist die institutionelle Primaerbeschreibung der beteiligten Forschungsgruppe.
- [P4] Jammer (2026): *Beschleunigung von Diskret-Ereignisorientierten Simulationsstudien unter Verwendung des DEVS-Formalismus auf HPC-Systemen*. ARGESIM FBS 43, DOI 10.11128/fbs.43. Monographie/Dissertation.
- [P5] Bergonzi, Castro, Kofman (online Januar 2026): Aktivitaetshomogenitaet und Quantized-State-Integration. SIMULATION, DOI 10.1177/00375497251392588. Journalbeitrag; verlinkte Autorenfassung.
- [P6] Bergonzi, Fernandez, Kofman (online Juli 2026; Band 2027): allgemeine LIQSS-Konstruktion, DOI 10.1007/s40314-026-03858-3. Journalbeitrag.
- [P7] CIFASIS: QSS Solver, offizielle Implementierung und Dokumentation.
- [P8] Di Pietro et al. (2020): gemischte Zustands-/Zeitdiskretisierung, Autorenfassung. Vorarbeit zu QSS/CVODE-Kopplung.
- [P9] Huang, Stuart (September 2026): *Cost-Accuracy Trade-offs: Neural Operator vs Classical Numerical Solver*. arXiv:2609.24021, Preprint.
- [P10] American Modelica/FMI Conference 2026: DAE-Schnittstellenbeitrag, offizieller Konferenzeintrag. Der Status einer geplanten Schnittstelle ist von einer bereits etablierten Standardgarantie zu unterscheiden.
- [P11] Matei, Zhenirovskyy, Wong (Mai 2026): *Differentiable Parameter Optimization for DAEs with State-Dependent Events*. arXiv:2605.05395, Preprint.
- [P12] Vilar, Saiz (Juli 2026): *Exact Discrete Stochastic Simulation With Deep-Learning-Scale Gradient Optimization*. Advanced Science, DOI 10.1002/advs.76297. Journalbeitrag.
- [P13] Renzini (Oktober 2026): *Assessing Parameter Identifiability in Agent-Based Models with Bayesian Amortized Inference*. JASSS 29(4), DOI 10.18564/jasss.6393. Journalbeitrag.
- [P14] Su, Klabjan (AISTATS 2025): *Differentiable Calibration of Inexact Stochastic Simulation Models via Kernel Score Minimization*. PMLR 258. Konferenzbeitrag.
- [P15] Zhao, Chen (WSC 2025): *When Machine Learning Meets Importance Sampling: A More Efficient Rare Event Estimation Approach*. Konferenzbeitrag.
- [P16] Li et al. (online Juli 2026): *Enhancing Electric Vehicle Charging Station Design Using Multifidelity Simulations*. DOI 10.1177/10591478261468125. Journalbeitrag, OnlineFirst.
- [P17] Junglas, Pawletta, Jammer (2026): *The Release Queue - a Generic Model for Queues with Complex Queuing Policies*. Procedia Computer Science, DOI 10.1016/j.procs.2026.10.682. Konferenzbeitrag.
- [P18] Linux-Kernel-Dokumentation: *Extensible Scheduler Class*. Aktuelle offizielle Schnittstellenbeschreibung, abgerufen am 7. Dezember 2026.
- [P19] Zussman et al. (SOSP 2025): *cache_ext: Customizing the Page Cache with eBPF*. Offizielles Artefakt mit modifiziertem Kernel.
- [P20] Qi (Revision Juli 2026): *LearnedCache: eBPF-Integrated Perceptron-Based Eviction Policies for the Linux Page Cache*. arXiv:2605.26168v2, Preprint.
- [P21] Wang et al. (Revision Oktober 2026): *Beyond the Monolithic Scheduler: Lightweight Adaptive Policy Switcher for Process Scheduling Optimization*. LAPS, arXiv:2511.11628v2, Preprint. Die aeltere v1 traegt einen anderen Titel und andere Messwerte.
- [P22] Marotta, Pellegrini, Andelfinger (PADS 2024): *Follow the Leader: Alternating CPU/GPU Computations in PDES*. DOI 10.1145/3615979.3656056, Konferenzbeitrag, Autorenfassung.
- [P23] Andelfinger, Cai (PADS 2025): *Slight Stochastic Shifts Suffice: Cross-Trajectory Vectorized Estimation of Simulation Gradients*. DOI 10.1145/3726301.3728410, Konferenzbeitrag, Autorenfassung.
- [P24] Jammer et al. (SNE 33(4), 2023): *A Simulator for NSA-DEVS in Matlab*. DOI 10.11128/sne.33.sw.10661, Software Note, Autorenfassung.
- [P25] SNE 36(4), Dezember 2026: offizielles Inhaltsverzeichnis mit *QRUNAP2: Reimplementing a Documented Subset of QNAP2 with Cross-Engine Verification*. Publikationshinweis geprueft; Detailergebnisse nicht ausgewertet.
- [P26] Kurniawan et al. (EuroSys 2025): *Heimdall: Optimizing Storage I/O Admission with Extensive Machine Learning Pipeline*. DOI 10.1145/3689031.3717496, Konferenzbeitrag, Autorenfassung.

[R1]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/README.md
[R2]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/ARGESIM_COVERAGE.md
[R3]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/pdes_partitionierung/experiments/skalierungsanalyse/ergebnisse/kennzahlen.csv
[R4]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/pdes_partitionierung/experiments/skalierungsanalyse/ergebnisse/diagnose_pdes.csv
[R5]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/pdes_partitionierung/experiments/README.md
[R6]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/band2/ch20_pdes_synchronisation.tex
[R7]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/QSS_SOLVERS.md
[R8]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/experiments/mpc_crane_study.py
[R9]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/physik_residual/experiments/entscheidung/messung/ergebnisse.json
[R10]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/nsa_devs/hypertime.py
[R11]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/C16_DEVS_SPECIFICATION.md
[R12]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/C14_VALIDATION.md
[R13]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/5b465983de8736d167d3a2687223878100f41ad5/docs/studies/135-fv-lbm-contract/README.md
[R14]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/tree/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models
[R15]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/C02_IMPLEMENTATION.md
[P1]: https://www.informs-sim.org/wsc25papers/con269.pdf
[P2]: https://ijcai.org/proceedings/2026/42
[P3]: https://www.anl.gov/mcs/article/argonnes-kevin-brown-presents-work-at-flagship-simulation-conference
[P4]: https://www.asim-gi.org/fachgruppen/grundlagen-und-methoden/gmms-publikationen/gmms-monographien-fbs/gmms-monographien-detail/beschleunigung-von-diskret-ereignisorientierten-simulationsstudien-unter-verwendung-des-devs-formalismus-auf-hpc-systemen
[P5]: https://fceia.unr.edu.ar/~kofman/files/ActHom.pdf
[P6]: https://link.springer.com/article/10.1007/s40314-026-03858-3
[P7]: https://github.com/CIFASIS/qss-solver
[P8]: https://www.fceia.unr.edu.ar/~kofman/files/mixed_mode_v5.pdf
[P9]: https://arxiv.org/abs/2609.24021
[P10]: https://pretalx.com/amfc-2026/talk/WFXUSX/
[P11]: https://arxiv.org/abs/2605.05395
[P12]: https://advanced.onlinelibrary.wiley.com/doi/10.1002/advs.76297
[P13]: https://www.jasss.org/29/4/10.html
[P14]: https://proceedings.mlr.press/v258/su25a.html
[P15]: https://www.informs-sim.org/wsc25papers/con204.pdf
[P16]: https://journals.sagepub.com/doi/full/10.1177/10591478261468125
[P17]: https://doi.org/10.1016/j.procs.2026.10.682
[P18]: https://docs.kernel.org/scheduler/sched-ext.html
[P19]: https://github.com/cache-ext/cache_ext
[P20]: https://arxiv.org/html/2605.26168v2
[P21]: https://arxiv.org/html/2511.11628v2
[P22]: https://philipp-andelfinger.net/pdfs/marotta2024follow.pdf
[P23]: https://philipp-andelfinger.net/pdfs/andelfinger2025slight.pdf
[P24]: https://www.peter-junglas.de/fh/publications/nsasimulatorSNE.pdf
[P25]: https://www.sne-journal.org/home
[P26]: https://ucare.cs.uchicago.edu/pdf/eurosys25-heimdall.pdf
