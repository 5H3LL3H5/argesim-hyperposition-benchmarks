> Historisches Planungsinventar vor der anschliessenden Umsetzungsfreigabe. Aktueller Arbeitsstatus: README.md und implementation_status.json.

# ARGESIM -- Plan zur Uebernahme der elf Tiefenreviews

Stand: 7. Dezember 2026. **Nur Planung; keine Kapitel-, Code-, Branch-, PR- oder Issueaenderung.**

Die 165 nummerierten Befundgruppen wurden auf main `8957cd9029ee66ba9d1eb9c313633b455290eff0` und v12 `626456e6f2127167b7db0e244ca22726bf40cd48` festgestellt. PR #139 wurde vom Hauptagenten aktuell mit Head `d9ef754ecd5af0ec189b7e0f09934f6840db64f1` gemeldet. **Keiner der 165 historischen Befunde wird in dieser Matrix als auf diesem Head noch offen oder bereits erledigt behauptet.** Vor Umsetzung ist je Befund ein gezielter Delta-/Fixabgleich erforderlich.

## Arbeitsprinzip

Die elf Berichte sind unveraenderliche Reviewquellen. Die Matrix bildet ein Arbeitsregister mit 20 thematischen Checklisten; sie schlaegt keine 20 neuen Top-Level-Issues vor. Bestehende Band- und Querschnittsissues bleiben fuehrend. Wiederholungen in Anhang, Aufgabe und Abbildung gehoeren zum selben fachlichen Korrekturvorgang. Ein zusammengesetzter Befund erhaelt zusaetzliche Paketbezuege, ohne seine Original-ID oder Begruendung zu verlieren.

Zuerst den gemeinsamen Ausgangsstand und aktuelle Zustaendigkeiten bestimmen. Dann Band I, II und III kapitel- und absatzweise bearbeiten, jeweils mit den unmittelbar betroffenen Aufgaben, Loesungen, Glossareintraegen und Captions. Fachliche Abhaengigkeiten ueber Kapitelgrenzen werden als Paketcheckliste gefuehrt. Bibliografie und Querverweise koennen als abgegrenzte Querschnittsarbeit vorbereitet werden; finaler gemeinsamer Satz erfolgt nach den fachlichen Aenderungen.

## Didaktische Abnahme fuer jedes Paket

Orientierung an Papulas 'Mathematik fuer Ingenieure und Naturwissenschaftler': technische Motivation, behutsame Einfuehrung aller Begriffe und Voraussetzungen, vollstaendige Rechenwege, erklaerende Bilder, kommentierte Loesungen zur Selbstkontrolle sowie genuegend Raum auch fuer schwierige Methoden. Dies gilt fuer alle drei Baende einschliesslich Uebungen, Loesungen, Beispielen, Codeerlaeuterungen und Captions, nicht nur fuer die Einleitung. Keine kuenstliche Seiten-, Kapitel- oder Absatzbegrenzung. Die didaktische Folge lautet: Phaenomen und Frage -> bekannte Groessen und Voraussetzungen -> nachvollziehbare Herleitung -> vollstaendig gerechnetes Beispiel -> Interpretation und Grenzen -> abgestufte Aufgaben mit kommentierter Loesung. Notwendige Zwischenschritte werden nicht zugunsten kuerzerer Kapitel gestrichen. Code und Messergebnisse werden erst nach dem erklaerten Modellvertrag eingeordnet.

## 20 Checklisten unter bestehenden Issues

Die folgenden Issue-Zuordnungen sind Vorschlaege anhand der aktuell vom Hauptagenten gemeldeten offenen Container. Vor ihrer Veroeffentlichung sind dessen vollstaendiger Body-/Kommentarabgleich und die aktuelle Zustaendigkeit massgeblich.

| Paket | Bestehende Issue-Kandidaten | Historische Hauptbefunde | Bereich |
|---|---|---:|---|
| WP01 -- Grundlagen, Referenzrechnungen und Beweisreichweite | #124, #128 | 5 | I.1--I.4; I.5; Anhang C |
| WP02 -- Explizite ODE-Solver, Adaptivitaet, FSAL und Dense Output | #124, #125, #128 | 7 | I.5--I.6; I.10; II.1--II.2; A/E |
| WP03 -- Implizite Verfahren, Newton und lineare Loeser | #124, #125, #128 | 8 | I.7; II.3; A; betroffene Figuren |
| WP04 -- DAE, konsistente Initialisierung, RATTLE und Energie | #124, #125, #126, #128 | 9 | I.2/I.8; II.4; III.2; A/C/E |
| WP05 -- Hybride Ereignisse, Wurzeln, Kontakte und C12 | #124, #125, #126, #128 | 11 | I.3/I.9; II.5; III.2; E |
| WP06 -- DEVS/PDES: Gleichzeitigkeit, Kausalitaet und Fortschritt | #125, #126, #128, #134 | 7 | II.6/II.10; III.3/III.6; A/E; Mikrozeitbilder |
| WP07 -- Ereigniskalender, Zeitstempel und Kostenaufgaben | #125, #128 | 4 | II.9; III.3; E |
| WP08 -- QSS-Familie: lokale Zeitbasen, Defekte und LIQSS-BDF | #125, #128 | 9 | II.7--II.8; A/E; QSS-Figuren |
| WP09 -- Benchmarkkatalog, physikalische Modelle und CLI | #134, #124, #126, #131 | 17 | I.1--I.2; III.2--III.3; Anhang B/E; Modellgrafiken |
| WP10 -- C19R, TVD, Green-Referenz und Peaceman | #126, #131, #134 | 8 | I.10; III.4; A/B/E; C19R-Figuren |
| WP11 -- LBM/CP2: Wandgeometrie, Bilanz und Referenzfaelle | #125, #126, #131 | 5 | II.11; III.5; E; Couette/CP2-Bilder |
| WP12 -- Messmethodik, Leistungsmodelle und Vergleichsprofile | #125, #126, #131 | 13 | II.1/II.12; III.1/III.6/III.8--III.9; D/E; Ergebnisbilder |
| WP13 -- Neural Operators: Einfuehrung, Diskretisierung und Prototypen | #127, #126, #124 | 12 | I.10; III.7--III.8; A/D/E; NO-Atlas |
| WP14 -- UQ, OOD, Hybridregeln und Fehlerzertifikate | #126, #127, #132 | 10 | III.9/III.12; A/D/E; UQ-/Methodenbilder |
| WP15 -- LQR, Beobachtbarkeit, KF/EKF und POD | #126 | 4 | III.10; A/E |
| WP16 -- MPC: Optimalitaet, harte Grenzen, Targets und Rueckfall | #126, #132 | 5 | III.11; E |
| WP17 -- Bibliografie und externe Quellenidentitaet | #123, #131 | 13 | bib_core/bib_band2/bib_band3; D/F; alle Zitierstellen |
| WP18 -- Evidenz, Qualitaetstore und Rechenstand | #132, #131 | 5 | III.1/III.12; F; Manifeste und Messregister |
| WP19 -- Abbildungen, Captions und abschliessender PDF-Satz | #124, #125, #126, #138, #132, #131 | 3 | alle Baende; 101 aktive Assets; v12-Inlinebild |
| WP20 -- Notation, Aufgabenpraemissen, Querverweise und Sprache | #133, #128, #124, #125, #126 | 10 | alle Kapitel; A/C/E; Migrationsuebersicht |

### WP01 -- Grundlagen, Referenzrechnungen und Beweisreichweite

**Soll:** Fehlerschranke, wahrer Fehler, numerische Referenz und Modellabweichung trennen; Klassifikation skalenbewusst und Beweisannahmen vollstaendig formulieren.

**Gezielte fachliche Abnahme:** 80-stellige Ausloeschungsreferenz, Trapezbudget, Zeitskalierungsprobe und nach aussen gerundeter Airy-Einschluss; algebraische Textkontrolle statt Vollsuite.

**Didaktische Abnahme:** Abkuehlung/Pendel und eine konkret ausgerechnete Quadratur: zuerst Zielgroesse und Einheiten, dann Modellannahmen, Herleitung, Groessenordnung, Rechnung und Aussagegrenze.

**Primaere Originalbefunde:** BandI:R01, BandI:R03, BandI:R06, BandI:R08, Fig:FIG-17.

**Zusaetzliche Teilbezuege:** Fig:FIG-14.

**Unnummerierte Ergaenzungen aus den Berichten:** SUP-BI-INTRO, SUP-BI-POLE.

### WP02 -- Explizite ODE-Solver, Adaptivitaet, FSAL und Dense Output

**Soll:** Lehrcode und Integratorvertrag deckungsgleich machen; Zeitfortschritt, Dimension, Endlichkeit, Budget und h_min behandeln; FSAL- und Interpolationsvoraussetzungen explizit nennen.

**Gezielte fachliche Abnahme:** Begrenzte Heun-Gegenfaelle, ein h_min-Fehlversuch, FSAL-Zaehlung und t^4-Hermite-Gegenprobe; lokale Toleranz mit einer kontrollierten globalen Zielgroesse vergleichen.

**Didaktische Abnahme:** Ein vollstaendiger Heun-/RK-Schritt am selben Modell, anschliessend Annahme/Ablehnung und ein Zwischenwert; jede Stufe, jede gespeicherte Groesse und jede Fehlergroesse erklaeren.

**Primaere Originalbefunde:** BandI:R02, BandI:D08, BandII:B2-01, BandII:B2-03, BandII:B2-04, AppA:A-01, AppE:E-03.

**Zusaetzliche Teilbezuege:** Fig:FIG-14.

**Unnummerierte Ergaenzungen aus den Berichten:** SUP-BI-DENSE.

### WP03 -- Implizite Verfahren, Newton und lineare Loeser

**Soll:** Volles und vereinfachtes Newton, Zeitadaptivitaet und Newton-Daempfung trennen; Pivot-/Residual-/Konvergenzvertraege vervollstaendigen und C19R-Struktur korrekt beschriften.

**Gezielte fachliche Abnahme:** Newton 19/729 und lineare Konvergenz kontrollieren; invertierbare Nullpivotmatrix; GMRES-m=1-Residual; 176 Eintraege auf sechs Diagonalen; betroffene kleine Loeserpfade.

**Didaktische Abnahme:** Vom skalaren Residuum ueber eine vollstaendig ausgerechnete Newton-Iteration zur Blockmatrix; Jacobian, Einheiten, Faktorisierung, Abbruch und Rueckgabe jeweils motivieren.

**Primaere Originalbefunde:** BandI:D01, BandI:D02, BandI:D03, BandII:B2-05, BandII:B2-06, BandII:B2-07, BandII:B2-08, Fig:FIG-04.

**Zusaetzliche Teilbezuege:** AppA:A-09, AppA:A-10.

### WP04 -- DAE, konsistente Initialisierung, RATTLE und Energie

**Soll:** Darstellung und reduzierbare DAE unterscheiden; Nichtkonvergenz nicht als Unloesbarkeit diagnostizieren; Startkonsistenz, Hamiltonstruktur, Bindungsfehler, Phase und Energie getrennt behandeln.

**Gezielte fachliche Abnahme:** RC-Elimination; nichtsingulaeres Index-3-BE-Beispiel; IC-Line-Search mit existierender Loesung; RATTLE-Startvertrag und konservativer Rueckwaertsschritt; Symmetrie/Symplektizitaet getrennt nachweisen.

**Didaktische Abnahme:** Kartesisches Pendel Schritt fuer Schritt: Gleichungen, Einheiten, Lage-/Geschwindigkeitsbindung, konsistenter Start, Projektion, Energie- und Phaseninterpretation; gedaempften Stiftkontakt als eigene Modellvariante.

**Primaere Originalbefunde:** BandI:R05, BandI:D04, BandI:D05, BandII:B2-09, BandII:B2-10, BandIII:B3R-23, AppA:A-04, AppA:A-05, AppD:D-03.

**Zusaetzliche Teilbezuege:** AppB:B-07, AppE:E-02, AppE:E-07, Fig:FIG-03, Fig:FIG-12, Fig:FIG-13.

### WP05 -- Hybride Ereignisse, Wurzeln, Kontakte und C12

**Soll:** Isolierung und Lokalisierung, Crossing und Kontakt, Astverlust und Moduswechsel trennen; Zeitklammer/Diagnose durchreichen; simultane Resets und absolute Termine explizit definieren.

**Gezielte fachliche Abnahme:** ULP-Nachbarintervall; aequivalente Guardformen; C1-Rest; gerichtete und tangentiale Nullstelle; zwei simultane Guards; unabhaengige C12-Kollisionen und langsamer Stoss mit begrenztem Horizont.

**Didaktische Abnahme:** Ballflug und zwei Kugelpaare als Zeichnung und Ereignistabelle; vor jedem Reset Zeit, Modus, Guardrichtung, Prioritaet und Zustandsaenderung ausrechnen; Grenzfaelle als eigene Beispiele.

**Primaere Originalbefunde:** BandI:R04, BandI:D06, BandI:D07, BandII:B2-11, BandII:B2-12, BandII:B2-13, BandIII:B3R-06, BandIII:B3R-07, BandIII:B3R-08, BandIII:B3R-09, AppE:E-04.

### WP06 -- DEVS/PDES: Gleichzeitigkeit, Kausalitaet und Fortschritt

**Soll:** Queue, Parallel-DEVS-Koordinator und Ressourcenprotokoll getrennt spezifizieren; Collect-before-transition, gleiche Zeitpaare und Makrofortschritt vertraglich festlegen; Paritaet nicht aus Teilpruefsummen folgern.

**Gezielte fachliche Abnahme:** Gleichzeitige Sender mit Beobachter; CMB-Ring mit (0,1)-Lookahead und festem Nachrichtenbudget; vollstaendiger Trace/Endzustand; Rueckrollfall im tatsaechlich gemeinten Pfad, falls dieser weiter beansprucht wird.

**Didaktische Abnahme:** Zeitlinien und Mikroereignistabelle mit 'vorher/nachher'; zeigen, welche Zustaende ein Beobachter sieht. Warum Prioritaet Determinismus und eine Ressourcenregel Deadlockfreiheit betrifft, getrennt herleiten.

**Primaere Originalbefunde:** BandII:B2-14, BandII:N04, BandII:N05, BandIII:B3R-10, BandIII:B3R-11, AppA:A-07, Fig:FIG-15.

**Zusaetzliche Teilbezuege:** AppE:E-04, Fig:FIG-14.

### WP07 -- Ereigniskalender, Zeitstempel und Kostenaufgaben

**Soll:** Ladder-Nullspannweite, exakte Grosszeiten, Kompaktifizierungsablauf, Epoche/Umlauf und vollstaendige Operationskosten konsistent darstellen.

**Gezielte fachliche Abnahme:** 40 gleiche Zeitstempel; 10**400 als zulaessiger/explizit abgelehnter Zeitwert; peek-bereinigte und gehaltene-Handle-Folge; sieben Heapoperationen bei u6 vollstaendig aufzaehlen.

**Didaktische Abnahme:** Denselben kleinen Ereignissatz durch Heap, Bucket und Ladder verfolgen; logischer Zustand, physische Slots und veraltete Eintraege nebeneinander tabellieren; erst danach asymptotische Kosten.

**Primaere Originalbefunde:** BandII:N06, BandII:N07, BandII:N12, BandII:N13.

**Zusaetzliche Teilbezuege:** AppE:E-02, AppE:E-04, AppE:E-05, AppE:E-07.

### WP08 -- QSS-Familie: lokale Zeitbasen, Defekte und LIQSS-BDF

**Soll:** Eigene RHS nach Quantisierung aktualisieren; Ursprung je Komponente fuehren; Defektskalierung fuer globale Ordnung nennen; Newton-Endpruefung und fehlgeschlagene RHS-Arbeit zaehlen; Band-/Periodenmodelle angleichen.

**Gezielte fachliche Abnahme:** QSS1 naechster Termin 0.211111...; zwei entkoppelte lokale Zeitbasen; r=1-Gegenbeispiel; Newtonbudget 1 versus 2; 17 statt 14 gezaehlte RHS; rationale Doppelwurzelprobe; alpha=0.05 gegen Archiv.

**Didaktische Abnahme:** Vom skalaren x/q-Diagramm ueber ein vollstaendig berechnetes Ereignis zur Kopplung zweier Zustaende; lokale Zeit s, globale Zeit t und Ursprung t_i sichtbar lassen. Jede hoehere Ordnung aus der vorigen motivieren.

**Primaere Originalbefunde:** BandII:B01, BandII:B02, BandII:N01, BandII:N02, BandII:N03, BandII:N08, BandII:N09, BandII:N10, BandII:N11.

**Zusaetzliche Teilbezuege:** AppE:E-02, AppE:E-07, Fig:FIG-14.

### WP09 -- Benchmarkkatalog, physikalische Modelle und CLI

**Soll:** 24 Modellblaetter mit tatsaechlichen Zustaenden, Einheiten, Parametern, Beobachtungen und Aufrufen abgleichen; C01 als Defektmodell; CP1/CP2/C15-Konventionen und C03/C09/C11/C17-Geltungsbereiche praezisieren.

**Gezielte fachliche Abnahme:** Drei fehlende CLI-Argumentmengen anhand Signatur und begrenztem Aufruf; CP1/CP2-IVP-Parameter; C15-RHS-Differenz; C01-Bilanz; Standard- und Lehrvarianten mit Quellenverweis gegeneinander pruefen.

**Didaktische Abnahme:** Jedes Blatt erklaert Phaenomen -> Skizze -> Zustaende/Einheiten -> Bilanz/Gleichung -> Parameter/Start/Rand -> messbare Zielgroesse -> Teilaufgabe und Aufruf. Kompakte Uebersicht nicht als vollstaendige Spezifikation ausgeben.

**Primaere Originalbefunde:** BandI:R07, BandIII:B3R-04, BandIII:B3R-05, BandIII:B3R-22, BandIII:B3R-24, AppB:B-01, AppB:B-02, AppB:B-03, AppB:B-04, AppB:B-05, AppB:B-06, AppB:B-07, AppB:B-08, AppB:B-10, AppE:E-01, Fig:FIG-03, Fig:FIG-13.

**Zusaetzliche Teilbezuege:** BandIII:B3R-03, BandIII:B3R-23, BandIII:B3R-25, AppE:E-03.

### WP10 -- C19R, TVD, Green-Referenz und Peaceman

**Soll:** Skalenfesten Limiter und vollstaendige TVD-Bedingungen beschreiben; Quadraturgenauigkeit pruefen; Druckbrunnenmodell von Konzentrationssensor trennen; Vorzeichen und Quellverbreiterung korrekt interpretieren.

**Gezielte fachliche Abnahme:** Minmod-Maximum-/TV-Gegenfall bei 1e-15; Green-Quellnaehe mit kontrollierter Referenz; ln4/ln8=2/3; Zellflaeche/Rate; Archivwerte 44134.39 und 42943.91 als positive Groessen plus Differenz.

**Didaktische Abnahme:** Zellmittel, Punktwert, Quellintegral und Sensorflaeche zeichnen; Bilanz ueber ein Kontrollvolumen herleiten, dann eine vollstaendig gerechnete Vergleichsgroesse; physikalische Bedeutung des Fehlerzeichens erklaeren.

**Primaere Originalbefunde:** BandIII:B3R-12, BandIII:B3R-13, BandIII:B3R-14, BandIII:B3R-15, BandIII:B3R-16, AppA:A-06, AppB:B-09, Fig:FIG-11.

**Zusaetzliche Teilbezuege:** BandIII:B3R-25, AppE:E-01.

### WP11 -- LBM/CP2: Wandgeometrie, Bilanz und Referenzfaelle

**Soll:** Kollision und Randstreaming bilanziell trennen; HWBB-Laenge und saemtliche dimensionslosen Groessen synchronisieren; Kavitaet und Couette nicht als gleiche Randwertaufgabe behandeln; Fehlerursachen bedingt formulieren.

**Gezielte fachliche Abnahme:** D2Q9-Momente und phasenweise Masse; N versus N-1 in Re/tau/t*; Couette-Randbedingungen oder ehrliche Gegenueberstellung; keine volle CFD-Kampagne fuer blosse Erklaerungskorrektur verlangen.

**Didaktische Abnahme:** D2Q9-Populationen am Wandknoten zeigen; zuerst Massen-/Impulssummen, dann Kollision, Streaming und fehlende Randlinks ausrechnen. Die zugehoerigen physikalischen Wandpositionen in derselben Zeichnung markieren.

**Primaere Originalbefunde:** BandII:N14, BandIII:B3R-17, BandIII:B3R-18, Fig:FIG-07, Fig:FIG-08.

**Zusaetzliche Teilbezuege:** AppE:E-02, AppE:E-03, AppE:E-07, Fig:FIG-06, Fig:FIG-09.

### WP12 -- Messmethodik, Leistungsmodelle und Vergleichsprofile

**Soll:** Optimierte reale Arbeit messen; Vergleichsmenge korrekt filtern; Batchdurchsatz/Latenz, Gesamt-/Worker-Durchsatz, gemessene Zahl/Kausalhypothese und uniforme/heterogene Ereigniskosten trennen.

**Gezielte fachliche Abnahme:** Optimierten RHS-Code kontrollieren; fremder Loeser darf Dolan--More-Minimum nicht aendern; Kosten-Gegenmodelle; exakte Haloenumeration; Warmup/Rohzeiten/Median und tatsaechliche Threadkontrolle nur bei weiter behaupteter Leistung.

**Didaktische Abnahme:** Ein identischer Mini-Datensatz von Rohzeiten ueber Median, Speedup und Profil fuehren; jede Achse und Normierung erklaeren. Zwei Ursachenmodelle mit derselben Kennzahl zeigen, bevor kausale Aussagen eingefuehrt werden.

**Primaere Originalbefunde:** BandII:B2-02, BandII:N15, BandII:N16, BandII:N17, BandIII:B3R-01, BandIII:B3R-02, BandIII:B3R-19, BandIII:B3R-20, BandIII:B3R-21, BandIII:B3A-08, AppE:E-05, Fig:FIG-06, Fig:FIG-09.

**Zusaetzliche Teilbezuege:** BandIII:B3R-25, AppE:E-02, AppE:E-07, Fig:FIG-14.

### WP13 -- Neural Operators: Einfuehrung, Diskretisierung und Prototypen

**Soll:** Funktionenraumabbildung, Abtastung und diskrete Netzrealisation trennen; interne Aliasfehler/Randparitaet/Modenaufloesung erklaeren; lokalen Prototyp, Training und zitierte Architektur eindeutig zuordnen.

**Gezielte fachliche Abnahme:** cos(3x)->Quadrat auf 8/16 Knoten; komplexer Multiplikator zerstoert Paritaet; DST-I T=0/Gramrang auf H=3 versus H=5; eindeutige Moden; C18-Sensitivitaeten und tatsaechliche Trainingsparameter abgleichen.

**Didaktische Abnahme:** Ein Anfangsfeld und sein Loesungsfeld als durchgehendes Beispiel; diskrete Daten, Fourierkoeffizienten, gelernte Transformation und Ruecktransformation vollstaendig durchrechnen. Erst danach FNO/GNO/SFNO-Varianten vergleichen; keine taxonomische Vollstaendigkeit behaupten.

**Primaere Originalbefunde:** BandIII:B3R-26, BandIII:B3A-04, BandIII:B3A-05, BandIII:B3A-06, BandIII:B3A-07, BandIII:B3A-09, BandIII:B3A-10, BandIII:B3A-22, AppA:A-03, AppD:D-02, Fig:FIG-05, Fig:FIG-10.

**Zusaetzliche Teilbezuege:** AppE:E-06, Fig:FIG-06, Fig:FIG-09.

**Unnummerierte Ergaenzungen aus den Berichten:** SUP-BI-NO.

### WP14 -- UQ, OOD, Hybridregeln und Fehlerzertifikate

**Soll:** Heuristik, marginale statistische Abdeckung und deterministisches Zertifikat getrennt definieren; tatsaechlichen Klassenumfang offenlegen; NaN/Inf pruefen; gemeinsame OOD-Probe und Austauschbarkeit korrekt begruenden.

**Gezielte fachliche Abnahme:** Codepfad fuer Projektion/Zertifikat; NaN-Gewicht und richtungsabhaengige Spektralprobe; 136 IID-Felder mit Split 75/19/19/23; Beta-Binomial-Kontrolle; affine Masseprojektion (-1,2); gleiche Probe fuer Fehler/Gewicht/Rueckfall.

**Didaktische Abnahme:** Zuerst ein konkretes fehlerhaftes Ersatzmodell und eine Zielgroesse; danach getrennt Residuum, Unsicherheitsintervall und Eingangsmonitor entwickeln. Am kleinen Beispiel zeigen, welche Garantie jede Stufe gibt und was bei fehlender Voraussetzung geschieht.

**Primaere Originalbefunde:** BandIII:B3A-01, BandIII:B3A-02, BandIII:B3A-03, BandIII:B3A-11, BandIII:B3A-20, AppA:A-02, AppA:A-08, AppD:D-01, AppE:E-06, Fig:FIG-12.

**Zusaetzliche Teilbezuege:** Fig:FIG-06, Fig:FIG-09.

### WP15 -- LQR, Beobachtbarkeit, KF/EKF und POD

**Soll:** Stabilisierbarkeit von Steuerbarkeit unterscheiden; robuste Diagnostik mit expliziter Skalierung; Kovarianzvalidierung umsetzen/beschreiben; Singulaerwerte von Rangfehlern trennen.

**Gezielte fachliche Abnahme:** Stabiler unsteuerbarer LQR-Modus; 18-Zustands-PBH/Kalman-Gegenfall; ungueltiges Q=-2 ablehnen und gueltige Joseph-Schritte erhalten; Volterra-Singularwerte und Restsummenexponent analytisch pruefen.

**Didaktische Abnahme:** Zweizustandsbeispiel vom Modell zur Messung, Rangfrage, Beobachter und Kovarianzrechnung; fuer POD zwei Snapshots ausrechnen und anschliessend die wandernde Front als Grenze linearer Reduktion erklaeren.

**Primaere Originalbefunde:** BandIII:B3A-12, BandIII:B3A-13, BandIII:B3A-14, BandIII:B3A-15.

**Zusaetzliche Teilbezuege:** AppA:A-09, AppA:A-10.

### WP16 -- MPC: Optimalitaet, harte Grenzen, Targets und Rueckfall

**Soll:** QP-Konvergenz/Feasibilitaet berichten; harte Grenzen nicht still lockern; stationaeres Target beschraenkt berechnen; NaN-Fallback und Offset-free-Voraussetzungen in Aufgabe/Code identisch fuehren.

**Gezielte fachliche Abnahme:** N=1-QP mit Optimum 0.5; unzulaessiger Ratenhorizont (0.6,1.0); geklipptes Target mit Residuum 4; NaN-Rollout ueber drei Takte; gueltiges Buchbeispiel als positive Kontrolle.

**Didaktische Abnahme:** Ein kurzer Horizont vollstaendig als QP aufstellen: Zustandsvorhersage, Kosten, Box-/Ratenintervalle, zulaessige Menge, Loesung und erster Stellwert. Unerreichbares Target und fehlende Beobachtung ausdruecklich als eigene Faelle erklaeren.

**Primaere Originalbefunde:** BandIII:B3A-16, BandIII:B3A-17, BandIII:B3A-18, BandIII:B3A-19, BandIII:B3A-21.

**Zusaetzliche Teilbezuege:** AppE:E-06.

### WP17 -- Bibliografie und externe Quellenidentitaet

**Soll:** Zehn belegte Metadatenkorrekturen, fuenf Titelpraezisierungen und datierte Webquellen einpflegen; finale Version/Onlinejahr trennen; offene Primaerzugriffe sichtbar lassen.

**Gezielte fachliche Abnahme:** Betroffene DOI/Titel/Autoren/Jahr gegen die bereits dokumentierte Primaerquelle; danach 112 eindeutige Schluessel und Zitataufloesung pruefen; keine komplette erneute Paperbegutachtung noetig.

**Didaktische Abnahme:** Literaturstatus und Beitrag zur konkreten Erklaerung benennen. Originalmethode, eigene Vereinfachung und eigene Rechnung sprachlich markieren; gut auffindbare Definitionen und direkte Primaerlinks bereitstellen.

**Primaere Originalbefunde:** AppF:F-03, Bib:BIB-01, Bib:BIB-02, Bib:BIB-03, Bib:BIB-04, Bib:BIB-05, Bib:BIB-06, Bib:BIB-07, Bib:BIB-08, Bib:BIB-09, Bib:BIB-10, Bib:BIB-11, Bib:BIB-12.

**Zustaendigkeit:** Fuehrend zunaechst #123. #131 liefert Quellen-/Abbildungstransfer zu und ist kein bestehender allgemeiner Bibliografieauftrag. Ein spaeteres eigenes Unterissue 'Bibliografie: Quellenidentitaet und Zitataussagen' ist nur bei eigener Zustaendigkeit/Abnahme sinnvoll; jetzt wird keines erstellt.

### WP18 -- Evidenz, Qualitaetstore und Rechenstand

**Soll:** Gate6 nur den ausgefuehrten Inhalt zuschreiben; Messumgebung pro Kampagne angeben; Threadzahl/Affinitaet und Hash/Signatur trennen; Archivsummen und gepruefte Statusregister exakt binden.

**Gezielte fachliche Abnahme:** Gate-Recorder mit/ohne run_extended; 117 Registereintraege; 252817273 Byte Manifestsumme; konkrete environment-Metadaten gegen die Behauptung; aktuelle Commitbindung separat durch Root pruefen.

**Didaktische Abnahme:** Eine Ergebniszeile bis zu Modell, Konfiguration, Rohdaten, Auswertung und Umgebung zurueckverfolgen. An einem begrenzten Gate erklaeren, was PASS, SKIPPED und nicht gepruefter Umfang jeweils aussagen.

**Primaere Originalbefunde:** BandIII:B3R-03, AppF:F-01, AppF:F-02, AppF:F-04, AppF:F-05.

**Zusaetzliche Teilbezuege:** BandIII:B3R-26, AppE:E-02, AppE:E-07.

### WP19 -- Abbildungen, Captions und abschliessender PDF-Satz

**Soll:** Inhaltskorrekturen beim jeweiligen fachlichen Paket erledigen; gemeinsame Figurenversion, Caption, Satzbreite und Quellenstand abschliessend synchronisieren; neue Einstiege tatsaechlich ausliefern.

**Gezielte fachliche Abnahme:** Betroffene Grafikwerte gegen jeweiligen Fachnachweis; Caption/Asset-Registry; finaler Commit im PDF-Manifest; alle geaenderten Seiten visuell und tragende Labels bei finaler Satzbreite lesbar; kein Neubau jetzt.

**Didaktische Abnahme:** Jede Grafik hat eine Leitfrage, erklaerte Achsen/Einheiten, eindeutige Parameter und eine Caption mit Befund/Grenze. Dichte Panels duerfen mehr Seiten erhalten; Lesbarkeit wird nicht durch Wegkuerzen der Erklaerung erkauft.

**Primaere Originalbefunde:** Fig:FIG-01, Fig:FIG-02, Fig:FIG-16.

**Zustaendigkeit:** Text und Captions gehoeren den jeweiligen Kapitelautoren unter #124/#125/#126. #138 bearbeitet ausschliesslich seine reservierten Registerpfade; #132 uebernimmt die unabhaengige PDF-Abnahme. #131 liefert Quellen-/Abbildungsnachweise. Daraus entsteht kein pauschaler gemeinsamer Edit-Auftrag an #138.

**Zusaetzliche Teilbezuege:** AppA:A-09, AppA:A-10, Fig:FIG-17.

### WP20 -- Notation, Aufgabenpraemissen, Querverweise und Sprache

**Soll:** Begriffe und Einheiten vereinheitlichen; Aufgaben und Loesungen auf dieselben Annahmen beziehen; Querverweise/Labels aufloesen; weiterfuehrende Aussagen ohne unbelegte Absolutheitswoerter erklaeren.

**Gezielte fachliche Abnahme:** 142 eindeutige Aufgaben-/Loesungszuordnungen erhalten; betroffene Einheiten/Annahmen unabhaengig lesen; 683 Migrationstargets nach Typ korrekt aufloesen; nur konkret geaenderte Rechnungen nachrechnen.

**Didaktische Abnahme:** Papula-orientierte Lehrhaltung als anschauliche, ausfuehrliche Ingenieurmathematik: Leser von bekannten Groessen zu jedem Rechenschritt fuehren; Symbole bei Einfuehrung erklaeren; Ergebnis interpretieren; passende abgestufte Uebungen. Keine kuenstliche Seiten- oder Absatzkuerzung.

**Primaere Originalbefunde:** BandIII:B3R-25, AppA:A-09, AppA:A-10, AppB:B-11, AppB:B-12, AppC:C-01, AppD:D-04, AppE:E-02, AppE:E-07, Fig:FIG-14.

**Unnummerierte Ergaenzungen aus den Berichten:** SUP-BI-EDITORIAL, SUP-BII-EDITORIAL1, SUP-BII-EDITORIAL2, SUP-BIII-EDITORIAL, SUP-APPC-DIDACTIC.

## Bekannte Hinweise auf neuere Varianten

Die folgenden Hinweise stammen aus dem aktuellen GitHub-Abgleich des Hauptagenten. Sie steuern die spaetere Nachpruefung und aendern noch keinen historischen Befundstatus.

- **BandII:B2-03:** Hinweis des Hauptagenten aus dem aktuellen PR-Review: Die Schrittweiten-Floor-Korrektur wird dort als F03 auf d9ef754 quellengeprueft gefuehrt. Vor Uebernahme dieses Status die exakte Pseudocodevariante und saemtliche hier betroffenen Stellen abgleichen. Die historische Tiefenreview-ID wird dadurch nicht automatisch erledigt; AppF:F-03 bezeichnet ein anderes Thema.

- **Fig:FIG-05:** Hinweis des Hauptagenten aus Issue #133: Im neuen NO-Atlas seien die fehlenden pi-Faktoren bereits korrigiert. Zuerst aktive Bildvariante, Generator, Caption und Einbindung gegen das alte Modalbild abgleichen. Die gesonderte DST-Aufloesungsfrage aus BandIII:B3A-07 bleibt eigenstaendig zu pruefen.

- **AppF:F-03:** Namenskollision beachten: Dieser Befund betrifft den Publikationsstatus der FMNO-Quelle und gehoert zu Bib:BIB-10. Er ist nicht identisch mit der F03-Schrittweiten-Floor-Korrektur des PR-Reviews.

## Statusuebergaenge und Abschlusskriterium

1. `NOT_REVALIDATED_ON_CURRENT_HEAD`: historische Feststellung, aktueller Fixstand ungeprueft.
2. `CONFIRMED_OPEN` oder `ALREADY_FIXED_NEEDS_EVIDENCE`: gezielter Quellvergleich gegen den tatsaechlich vereinbarten Ausgangscommit.
3. `PLANNED`: konkrete Stelle, Solltext/Algorithmusvertrag, fuehrendes bestehendes Issue und gezielter Nachweis festgelegt.
4. `IMPLEMENTED_NEEDS_REVIEW`: spaetere Aenderung vorhanden; keine automatische Erledigung durch blossen Commit/PR.
5. `VERIFIED_FIXED`: passende fachliche Kontrolle und didaktischer Abgleich belegt, Commit angegeben.
6. `NOT_APPLICABLE` oder `SUPERSEDED`: begruendet mit Quelle; nie allein wegen geloeschtem Beispiel, umbenanntem Zweig oder gruenem Gesamtstatus.

Ein vorhandenes Issue darf nicht allein aufgrund dieses historischen Inventars geschlossen werden. Ein erfolgreiches oder ausgelassenes CI ersetzt keine gezielte Pruefung des behaupteten Fixes. Umgekehrt erfordern Text-, Titel- oder Captionkorrekturen keine neuen Trainings-/CFD-Kampagnen. Nachweise bleiben proportional zum konkreten geaenderten Vertrag. Die technischen Nachweise stehen paketweise zur Auswahl; sie werden nicht fuer jede Wiederholungsstelle komplett erneut ausgefuehrt.

## Vollstaendigkeit und Deduplizierung

| Quelle | Nummerierte Gruppen |
|---|---:|
| BandI | 16 |
| BandII | 33 |
| BandIII | 48 |
| AppA | 10 |
| AppB | 12 |
| AppC | 1 |
| AppD | 4 |
| AppE | 7 |
| AppF | 5 |
| Bib | 12 |
| Fig | 17 |
| **Summe** | **165** |

Zusaetzlich bleiben neun unnummerierte Empfehlungsabschnitte als Planungsanhang erfasst. Ihre SUP-IDs wurden nur fuer diese Planung vergeben und werden nicht als neue urspruengliche Reviewfindings gezaehlt. Beispiele: AppF:F-03 ist eine Wiederholungsstelle zu Bib:BIB-10; die C01-Deutung in Band I/III, B/E und Bildern ist ein gemeinsames fachliches Thema; sechs Diagonalen in BandII:B2-08/Fig:FIG-04 benoetigen eine gemeinsame Quell-/Captionkorrektur.

`review_backlog.json` enthaelt je Befund die vollstaendige urspruengliche Begruendung, Original-ID, Bericht und Zeile, Quellenlinks, konkretes Soll, Abnahme, Paketzuordnung und Snapshotstatus. `review_backlog.csv` bietet dieselbe Planung kompakt fuer Tabellen/Boards. `work_packages.json` enthaelt die 20 Checklisten samt didaktischer Abnahme. Die Hashes der elf unveraenderten Berichte stehen in `report_source_manifest.json`.
