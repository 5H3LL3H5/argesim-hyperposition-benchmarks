> ASCII-Lesefassung. Das unveraenderte UTF-8-Original liegt in `original_reviews_utf8.zip`. Die Lesefassung ersetzt keine Originalevidenz; Unicode-Zeichen sind ausgeschrieben.

# ARGESIM Anhang B -- Tiefenreview: ARGESIM-Katalog, Modellvertraege, CLI und Migration

**Reviewdatum:** 7. Dezember 2026. **Arbeitsart:** lesende fachliche Pruefung; keine Aenderung am Repository.

**main:** `8957cd9029ee66ba9d1eb9c313633b455290eff0` * **rev/v12-visual-didactics:** `626456e6f2127167b7db0e244ca22726bf40cd48`.

**Schweregrade:** P1 = vor einer fachlichen Freigabe vorrangig zu korrigierende falsche Funktions- oder Garantieaussage; P2 = relevanter sachlicher, mathematischer, implementierungsbezogener oder reproduktionsbezogener Fehler; P3 = begrenzte Praezisierung, Sprache oder Darstellung. Wiederholungsstellen sind keine zusaetzlichen unabhaengigen Fehler.

**Fixierte Primaerquelle:** [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex) * [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appB_argesim_katalog_migration.tex). Sofern nicht gesondert bezeichnet, gelten die Befunde fuer beide untersuchten Staende.

## Urteil und tatsaechlicher Pruefumfang

Anhang B ist als Einstieg in den Benchmarkkatalog brauchbar. Seine pauschale Zusage selbststaendiger, ausfuehrbarer und vollstaendig spezifizierter Referenzblaetter wird jedoch noch nicht erfuellt. **Drei abgedruckte CLI-Aufrufe scheitern unmittelbar, die CP1- und CP2-Oszillatorparameter widersprechen den registrierten Modellen, und die C15-Gleichung verwendet eine nicht erklaerte andere Zustands- und Indexkonvention.** Hinzu kommen wiederkehrende Ueberdehnungen von Validierungs-, Stabilitaets- und Modellbehauptungen. [Anhang B, Z. 10](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L10)

Alle 377 Quellzeilen einschliesslich der 24 Blaetter, Tabellen und Migrationsuebersicht wurden gelesen. Auf beiden Git-Staenden wurden saemtliche 24 `describe`-Aufrufe ausgefuehrt, insgesamt 48 erfolgreiche Standardbibliothek-Aufrufe mit `python -S`. Alle 24 gedruckten Tasknamen sind registriert. Die 24 direkten `run`-Aufrufe wurden gegen Parser, Entrypoint und Signatur geprueft; die drei dabei gefundenen Fehler wurden anschliessend jeweils auf beiden Staenden mit dem originalen CLI-Aufruf reproduziert. **Die anderen 21 Default-Workloads wurden hier nicht vollstaendig neu gerechnet.** Insbesondere ist eine 350.000-Schritt-Kavitaetsrechnung keine Voraussetzung dafuer, fehlende CLI-Parameter oder falsche Modellkonstanten festzustellen.

Die acht Bestehenszahlen aus der 456er-Matrix sind richtig: C03 4, C05 0, C07 26, C09 46, C11 49, C12 51, C13 2 und C21 46, jeweils von 57. Ihre Summe ist 224 von 456. Der gesonderte C-Review ueberprueft saemtliche 456 Status-/Scorefelder gegen das Archiv. Die Katalogstatus zaehlen 15 `validated`, 8 `implemented` und 1 `specified`; auch diese Angaben stimmen mit der Registry. Das bestaetigt die Wiedergabe der vorhandenen Evidenz, keine neue universelle Validierung aller Teilaufgaben. [Anhang B, Z. 35--85](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L35-L85)

## B-01 * P2 * Drei als ausfuehrbar abgedruckte CLI-Aufrufe sind unvollstaendig

| Blatt | Gedruckter Aufruf ohne Praefix | Tatsaechliche Fehlermeldung | Fehlende Pflichtparameter |
|---|---|---|---|
| A.15 / C02 | `run C02 main` | `missing a required argument: 'num_pallets'` | `num_pallets` |
| A.18 / C08 | `run C08 replication` | `missing a required argument: 'eastmax'` | `eastmax`, `westmax` |
| A.23 / C20 | `run C20 replication` | `missing a required argument: 'order_scenario'` | `order_scenario`, `plant_scenario` |

Alle sechs direkten Reproduktionen enden mit Exitcode 1. `run` uebernimmt die Pflichtargumente aus `_suite_arguments` nicht: Diese werden ausschliesslich durch `run-suite` verwendet. Deshalb kann eine erfolgreiche Suite den Fehler der gedruckten Einzelkommandos nicht heilen. [Anhang B, Z. 287--292](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L287-L292) [Anhang B, Z. 313--319](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L313-L319) [Anhang B, Z. 358--364](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L358-L364) [argesim_benchmarks/runner.py, Z. 57--68](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/runner.py#L57-L68) [argesim_benchmarks/runner.py, Z. 199--218](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/runner.py#L199-L218)

**Konkrete Korrekturvorschlaege:**

```bash
python3 -m argesim_benchmarks.cli run C02 main --kwargs-json '{"num_pallets":10}'
python3 -m argesim_benchmarks.cli run C08 replication --kwargs-json '{"eastmax":3,"westmax":3}'
python3 -m argesim_benchmarks.cli run C20 replication --kwargs-json '{"order_scenario":"OSc1","plant_scenario":"PSc1"}'
```

Diese Ergaenzungen entsprechen den registrierten Pflichtargumenten; sie sind keine Zusage kurzer Laufzeit der vollstaendigen Default-Experimente. Fuer didaktische Kurzlaeufe sollte das Buch zusaetzliche, ausdruecklich als Kurzlauf bezeichnete Dauer-/Mengengrenzen angeben. Belege: `printed_commands.json`, `printed_command_failures.json`.

## B-02 * P2 * CP1-A beschreibt einen anderen Oszillator

Das Blatt nennt $m=1$ kg, $k=100$ N/m, $x(0)=1$ m und $d\in[0{,}1;5]$ kg/s. Die registrierte CP1-A-Funktion verwendet dagegen $m=450$, $k=9000$, $x(0)=0{,}1$, $\dot x(0)=0$, $T=2$ und eine Daempfungsstichprobe aus $U(800,1200)$. Diese Unterschiede aendern Eigenfrequenz, Daempfung und Anfangsenergie; es handelt sich nicht um Rundung oder eine blosse Schreibweise. [Anhang B, Z. 141](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L141) [argesim_benchmarks/models/cp1_parallel.py, Z. 23--59](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/cp1_parallel.py#L23-L59)

Die gedruckte Gleichung $m\ddot x+d\dot x+kx=0$ ist richtig. Die Zahlen muessen auf das tatsaechlich registrierte Referenzproblem korrigiert werden. Soll daneben ein normiertes Lehrmodell stehen, muss es als eigene Variante einschliesslich einer nachvollziehbaren Skalierung ausgewiesen werden. `mathchecks.json` erfasst die Abweichung direkt aus dem erzeugten IVP.

## B-03 * P2 * CP2-A: Masse und Zufallsmodell stimmen nicht mit dem Code ueberein

Fuer CP2 wird $m=250$ genannt; `CP2MonteCarloParameters` setzt $m=450$, $k=9000$, $d=1000$. Das Zufallsmodell zieht je Trajektorie eine feste Daempfung aus $U(800,1200)$. Die anschliessend integrierte RHS ist deterministisch; sie enthaelt keine zeitabhaengige stochastische Kraft. Die Formulierung "unter stochastischen Stoerungen" muss deshalb genauer werden. [Anhang B, Z. 281](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L281) [argesim_benchmarks/models/cp2_parallel_and_distributed.py, Z. 31--59](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/cp2_parallel_and_distributed.py#L31-L59) [argesim_benchmarks/models/cp2_parallel_and_distributed.py, Z. 590--614](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/cp2_parallel_and_distributed.py#L590-L614)

Bemerkenswert ist, dass die Lernlandkarte LB-01 den Widerspruch 450 versus 250 bereits in ihrer Variantenfussnote dokumentiert. Eine solche Fussnote ersetzt die Korrektur des Referenzblatts nicht. **Vorschlag:** "Monte-Carlo-Parameterstudie des gedaempften Oszillators mit $m=450$, $k=9000$, je Realisierung konstantem $d\sim U(800,1200)$ und dem angegebenen Anfangszustand." Die amtliche Definition und eine eventuell bewusst abweichende Lehrvariante sollten getrennte Parameterzeilen erhalten.

## B-04 * P2 * C15 vermischt Ratenindizes und Konzentrationszustaende

Das Blatt schreibt $\dot c_1=-(k_{10}+k_{12})c_1+k_{21}c_2+u/V_1$, $\dot c_2=k_{12}c_1-k_{21}c_2$. Die registrierte Implementierung arbeitet mit Mengen $x_1,x_2$ und der offiziellen Konvention

$$
\dot x_1=f(t)-(k_{01}+k_{21})x_1+k_{12}x_2,\qquad
\dot x_2=k_{21}x_1-k_{12}x_2.
$$

Dabei sind $k_{01}=0{,}0041$, $k_{21}=0{,}0498$, $k_{12}=0{,}0585$ und $V_1=7{,}3$. Eine alternative pharmakokinetische Indexkonvention ist nicht an sich falsch, muss aber explizit auf die offizielle Konvention abgebildet werden. Auch $c_1=x_1/V_1$ allein definiert noch keine zweite Konzentrationskoordinate; bei verschiedenen Kompartimentvolumina erscheinen entsprechende Volumenfaktoren. [Anhang B, Z. 240--243](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L240-L243) [argesim_benchmarks/models/c15_clearance.py, Z. 33--84](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/c15_clearance.py#L33-L84)

**Unabhaengige Kontrolle:** Nach Ende der Infusion, bei $(x_1,x_2)=(100,50)$, liefert die implementierte RHS $(-2{,}465,2{,}055)$. Setzt man dieselben numerischen Raten mit den gedruckten Indexnamen ein, erhaelt man $(-3{,}77,3{,}36)$. Der Referenztext ist daher ohne zusaetzliche Umbenennung und Zustandstransformation nicht direkt mit dem Code vergleichbar. Am klarsten ist es, zunaechst die Mengen-ODE und danach die Messgroesse $c_1=x_1/V_1$ anzugeben. Dosis-, Zeit- und Volumeneinheiten gehoeren in dieselbe Tabelle.

## B-05 * P2 * C01: Defektzentren statt freie Lithium-Monomere

Die offizielle Vergleichsaufgabe heisst zwar "Lithium Cluster Dynamics", ihre Zustaende betreffen F-Zentren und deren Aggregate in bestrahltem Lithiumfluorid. Daraus duerfen keine freien Lithium-Monomere und dreieratomigen Lithiumteilchen gemacht werden. Die gewichtete Bilanz bleibt mathematisch richtig:

$$\frac{d}{dt}(3r+2m+f)=P-L_{loss}f.$$

Sie beschreibt hier gewichtete Defektaequivalente und ist nur bei verschwindender rechter Seite eine Erhaltungsgroesse. Die Einschraenkung $P=L_{loss}=0$ steht im Blatt bereits korrekt; die Bezeichnung "Atombilanz" ist zu ersetzen. [Anhang B, Z. 149--162](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L149-L162) [Offizielle C01-Beschreibung](https://www.argesim.org/benchmarks/c01).

Die Anfangswerte ergeben $3\cdot84{,}99+2\cdot1{,}674+9{,}975=268{,}293$. Diese Kontrolle bestaetigt die Algebra, nicht die falsche physikalische Benennung. Dieselbe Korrektur muss Kapitel, Aufgaben und Abbildungen erreichen, sonst lernt der Leser widerspruechliche Bedeutungen derselben Symbole.

## B-06 * P2 * Stabilitaetsabschaetzung und gemessene Schrittzahl trennen

Die rund $2{,}86\cdot10^6$ DP54-Schritte bei C05 entstehen aus einer Stabilitaetsabschaetzung fuer das schnelle lineare Teilproblem. Die Formulierung "benoetigt" macht daraus ohne Laufprotokoll eine tatsaechlich beobachtete Schrittzahl. Adaptivitaet, Anfangstransiente, Schaltungen, Ablehnungen und Implementierungsgrenzen koennen den realen Aufwand veraendern. [Anhang B, Z. 182--183](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L182-L183)

**Vorschlag:** "Die lineare Stabilitaetsgrenze legt fuer 3,5 s eine Groessenordnung von etwa 2,86 Millionen Schritten nahe. Die tatsaechlich gemessenen Zaehler werden separat mit Konfiguration und Status angegeben." Ebenso sollten die in der 138er-Studie erfolgreichen impliziten Konfigurationen benannt werden; daraus folgt keine Erfolgszusage fuer jede Toleranz und jeden Vertreter einer Solverfamilie. Detailrechnung: Band III, B3R-05.

## B-07 * P2 * C07, C09 und C11: den jeweiligen Modellvertrag praezisieren

**C07:** Der Wert $4{,}45\cdot10^{-16}$ m braucht eine eindeutig zugeordnete Lauf- und Metrikreferenz. $|\|q\|-\ell|$ hat die Einheit m; $|\|q\|^2-\ell^2|$ oder $|g(q)|$ haben m^(2). Eine korrekt kleine Bindungsabweichung des konservativen Pendels bestaetigt weder automatisch die gedaempfte Stiftdynamik noch die Genauigkeit von Phase und Kontaktzeiten. [Anhang B, Z. 190--193](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L190-L193)

**C09:** $\ln(3)/0{,}05\approx21{,}97$ s gehoert zur erlaeuterten lokalen Ein-Tank-P/ZOH-Naeherung mit festgelegtem Reglerverhaeltnis. Die vollstaendige nichtlineare, gekoppelte Fuzzy-Zweitankanlage erhaelt dadurch keine universelle Abtaststabilitaetsgrenze. Das Referenzblatt sollte den Modellbezug im selben Satz nennen. [Anhang B, Z. 200--202](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L200-L202)

**C11:** Die drei SCARA-Koordinaten sind nicht durchgaengig Gelenkwinkel. Zwei sind Drehkoordinaten, die dritte beschreibt eine translatorische Achse. Entsprechend besitzt der Zustandsvektor gemischte Einheiten. "Gelenkkoordinaten" ist die geeignete Sammelbezeichnung. [Anhang B, Z. 211](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L211) Die detaillierten Nachweise stehen in Band III, B3R-23/B3R-24 und den Aufgabenanalysen.

## B-08 * P2 * C17R: Ratenabbildung ist keine exakte Gleichheit der Epidemieverlaeufe

Die logarithmische Umrechnung diskreter Uebergangswahrscheinlichkeiten in konstante Gefaehrdungsraten ist unter festgelegtem Zeittakt und Homogenisierungsannahmen sinnvoll. Sie macht eine raeumliche CA-Realisierung mit lokalen Korrelationen jedoch nicht exakt identisch mit einer homogen gemischten SIR-ODE. Auch eine identische Gesamtinfektionsspitze folgt daraus nicht. [Anhang B, Z. 250--252](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L250-L252)

Die zwei Aussagen sollten getrennt werden: erst die bedingte Ein-Schritt-/Ratenkalibrierung, dann der empirische Vergleich von Mittelwert, Streuung, Spitzenhoehe und Spitzenzeit. Bei einem anderen Zeittakt $\Delta t$ sind die Faktoren $1/\Delta t$ in den Raten zu beruecksichtigen. Der Begriff "exakt" darf auf die jeweilige Wahrscheinlichkeits-Raten-Transformation beschraenkt bleiben.

## B-09 * P2 * Peaceman-Druckradius nicht ohne Modellherleitung als Konzentrationskorrektur verwenden

Das C19R-Blatt verknuepft die Brunnenablesung einer transienten Advektions-Dispersions-Konzentration mit einer Peaceman-Korrektur. Das klassische aequivalente Bohrlochmodell beschreibt eine spezielle Druck-/Flussbeziehung unter bestimmten geometrischen und diskreten Annahmen. Es ist kein allgemeiner Punkt-zu-Zellmittel-Korrektor fuer die hier gezeigte transiente Konzentration. [Anhang B, Z. 260--262](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L260-L262)

Fuer C19R sind Quelle, Zellmittel, Sensorfunktional, zeitliche Quadratur und unabhaengige Green-Referenz direkt zu definieren. Ein Peaceman-Beispiel kann als gesonderte Druckmodell-Illustration bleiben, muss dann aber klar abgegrenzt werden. Der ausfuehrliche mathematische Befund einschliesslich der falschen Zahlen im Kapitel steht in Band III, B3R-14 bis B3R-16; die zugehoerigen Bildstellen werden im Abbildungsreview erneut aufgefuehrt.

## B-10 * P2/P3 * Selbststaendigkeit und statistische Zusagen enger formulieren

Die Ankuendigung vollstaendiger selbststaendiger Referenzblaetter ist staerker als der Inhalt. Mehrere Blaetter nennen lediglich Modellklassen, Dateinamen und Rueckverweise; eine vollstaendige Gleichung mit allen Parametern, Anfangswerten und Rand-/Prioritaetsregeln ist daraus nicht unmittelbar ausfuehrbar. Das ist bei einer kompakten Kataloguebersicht voellig vertretbar, sollte aber so bezeichnet werden. [Anhang B, Z. 10](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L10)

Bei CP1-C fehlen beispielsweise die konkrete Wellengeschwindigkeit $c^2=1/a=1/2$ und der Nullstart im Blatt. Die fuenf konkreten Sensorpositionen der Definition sind $0{,}1L$, $0{,}25L$, $0{,}5L$, $0{,}75L$, $0{,}9L$; "$0{,}1L\dots0{,}9L$" laesst das Abtastraster offen. [Anhang B, Z. 143](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L143) [argesim_benchmarks/models/cp1_parallel.py, Z. 159--218](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/argesim_benchmarks/models/cp1_parallel.py#L159-L218) [Offizielle aeltere ARGESIM-Sammlung mit CP1](https://www.eurosim.info/fileadmin/user_upload_argesim/ARGESIM_Publications_OA/Reports/arep.01-02-03.pdf).

Bei C06 garantieren "100 unabhaengige Tagesreplikationen" allein keine Hoeffding-Genauigkeit. Zusaetzlich muessen die gepruefte Zufallsgroesse, sichere Wertebounds, gewuenschte Abweichung und Irrtumswahrscheinlichkeit feststehen. Eine im Archiv gemessene Spannweite darf nicht ohne Begruendung zur sicheren Verteilungsschranke werden. [Anhang B, Z. 308](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L308)

## B-11 * P2/P3 * Migrationsmatrix vollstaendig vorhanden, aber Ziel-ID-Schema nicht durchgaengig aufloesbar

Die behaupteten **12.218 Zeilen und 374 H2-Abschnitte** des alten Monolithen sind gegen die Git-Datei nachgezaehlt und stimmen. Die Migrationsmatrix existiert im Repository; ein durch Sparse Checkout nicht lokal ausgecheckter Pfad ist kein fehlendes Dokument. Die CSV enthaelt **588 Datensaetze**, davon 374 Unterabschnitte, 100 Abbildungen, 24 Benchmarks, 20 Labore, 23 Gesamtausgabe-Kapitel, 20 Studienbuch-Kapitel, 13 aeltere Markdown-Dateien und 14 eigenstaendige SVG-Eintraege. 579 Zeilen sind als `migrated`, 9 als `merged` markiert. [Anhang B, Z. 93](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L93) [docs/quality/grand_revision/migration_matrix.csv, Z. 1--589](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/quality/grand_revision/migration_matrix.csv#L1-L589)

Die maschinelle Pruefung beruecksichtigt sowohl woertliche `label`-Befehle als auch die von `bookfigure` erzeugten Abbildungslabels. Von **683 als LaTeX-Ziel-ID formulierten Referenzen loesen 664 auf**. Bei den uebrigen 19 Vorkommen gibt es zwei verschiedene Ursachen:

- **14 Abbildungsreferenzen benutzen eine vorhandene Asset-ID statt des tatsaechlichen LaTeX-Labels.** Beispiel: `fig:III_01_dp_policy_tree_v11` statt `fig:III_01_dp_tree_v11`. Die Grafik fehlt nicht; die ID-Arten sind vermischt.
- **5 Verweise betreffen drei nicht gesetzte Leitfragenlabels:** `sec:III_1_leitfrage`, `sec:III_2_leitfrage`, `sec:III_4_leitfrage`. Die jeweiligen Kapitel und Leitfragen existieren; die genannten Sprungziele nicht.

**Korrektur:** Getrennte Spalten `target_asset` und `target_label` oder ein expliziter Typ, danach exakte Labelnamen und ein automatischer Aufloesungstest. Die CSV-Status beweisen ausserdem nicht, dass saemtliche historische Aussagen semantisch unveraendert erhalten sind; dieser Review prueft Struktur, Zaehlung und Ziele, nicht eine neue Satz-fuer-Satz-Migration aller 12.218 Altzeilen. Detailzeilen und Gegenbeispiele stehen in `migration_target_checks.json` und `migration_target_rows.json`.

## B-12 * P3 * Nummerierung und lesbare Referenzvertraege

Die Blaetter heissen weiterhin A.1 bis A.24, obwohl sie in Anhang B stehen. Historische Kennungen duerfen erhalten bleiben, sollten aber als solche markiert werden: beispielsweise "Blatt B.14 (frueher A.14): CP2". Sonst passen Bildverweise "Anhang B.14" und sichtbare Abschnittsnamen unnoetig schlecht zusammen. [Anhang B, Z. 130](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L130)

Pro Blatt empfiehlt sich eine feste kurze Struktur: physikalisches Phaenomen; Zustaende mit Einheiten; Gleichungen; Parameter/Anfangs- und Randbedingungen; Teilaufgabe und ausfuehrbarer Aufruf; Referenz und Budget; Status mit Gueltigkeitsbereich. Konkrete Zahlen sollten nur dann als gemessen bezeichnet werden, wenn ein Datensatz, Laufumfang und Fehlermass unmittelbar zugeordnet sind. Das macht die vorhandene technische Substanz leichter pruefbar, ohne den Katalog in ausfuehrliche Kapiteltexte zu verwandeln.

## Positive Abgrenzungen, die beibehalten werden sollten

Die Einfuehrung unterscheidet zu Recht reine Ausfuehrung durch `run-suite` von anschliessender Validierung. Die C18-Daten werden ausdruecklich als digitalisierte Rekonstruktion und der Katalogstatus als `specified` bezeichnet. Bei C12 werden die physikalisch verschiedenen Standard- und Uebungsgeometrien direkt nebeneinander genannt. Die korrigierten historischen Bestehenszahlen sind korrekt uebernommen. [Anhang B, Z. 20--27](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L20-L27) [Anhang B, Z. 220--223](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L220-L223) [Anhang B, Z. 346--355](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L346-L355)

Die Zahl **24** ist nicht allein deshalb falsch, weil eine allgemeine ARGESIM-Uebersichtsseite noch 23 Aufgaben nennt. Die offizielle C22-Definition ist verfuegbar: Junglas/Pawletta, SNE 29(3), 2019, 111--115, DOI 10.11128/sne.29.bn22.10481. [Originaldefinition C22](https://www.sne-journal.org/fileadmin/user_upload_sne/SNE_Issues_OA/SNE_29_3/articles/sne.29.3.10481.bn22.OA.pdf). C22 gehoert damit zu Recht in den Katalog.

## Vollstaendige Blattpruefung

Die folgende Matrix erfasst jedes der 24 Blaetter. "Signatur gueltig" ist eine Schnittstellenpruefung und bedeutet nicht, dass der gesamte Default-Lauf hier neu ausgefuehrt und wissenschaftlich validiert wurde.

| Blatt / Quelle | Registry-Status | Gedruckter Task | Parser/Signatur | Fachliches Ergebnis |
|---|---|---|---|---|
| [A.1 / CP1](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L135) | validated | `B-validate` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-02/B-10: Oszillatorparameter berichtigen; Saitenparameter und Sensoren konkretisieren. |
| [A.2 / C01](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L149) | validated | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-05: Rechnung der gewichteten Bilanz richtig, physikalische Deutung als Defektzentren berichtigen. |
| [A.3 / C03](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L166) | validated | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | Blatt und registrierte Aufgabe konsistent; 4/57 historische Erfolge korrekt uebernommen. |
| [A.4 / C05](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L176) | validated | `validate` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-06: 2,86 Millionen Schritte sind Stabilitaetsabschaetzung; 0/57 historisch korrekt. |
| [A.5 / C07](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L186) | validated | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-07: Bindungsmetrik, Einheit und konservativen/gedaempften Lauf zuordnen; 26/57 korrekt. |
| [A.6 / C09](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L196) | implemented | `validate` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-07: Abtastgrenze nur fuer lokale P/ZOH-Naeherung; 46/57 korrekt. |
| [A.7 / C11](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L206) | implemented | `main` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-07: dritte Achse translatorisch, daher Gelenkkoordinaten mit gemischten Einheiten; 49/57 korrekt. |
| [A.8 / C12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L216) | validated | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | Standard- und Uebungsgeometrie richtig getrennt; Simultanvertrag siehe Band III; 51/57 korrekt. |
| [A.9 / C13](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L226) | validated | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | Hier kein zusaetzlicher Blattfehler bestaetigt; 2/57 historische Erfolge korrekt. |
| [A.10 / C15](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L236) | validated | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-04: Ratenindizes und Mengen-/Konzentrationsabbildung mit Code abstimmen. |
| [A.11 / C17R](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L246) | validated | `compare` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-08: exakte Ratenumrechnung bedeutet keine exakte Gleichheit raeumlicher CA und SIR-Verlauf. |
| [A.12 / C19R](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L256) | implemented | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-09: Peaceman-Druckmodell von transienter Konzentrationsmessung trennen. |
| [A.13 / C21](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L266) | validated | `event-contact` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | 46/57 historisch korrekt; transversale Ereignisse und Kontakt-/Faltengrenzen siehe B2-11--13. |
| [A.14 / CP2](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L276) | validated | `2` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-03: Masse 450 statt 250; zufaellige feste Daempfung statt stochastischer Kraft. |
| [A.15 / C02](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L285) | implemented | `main` | FEHLER; direkt reproduziert | B-01: num_pallets fehlt; direkter CLI-Lauf auf beiden Heads Exit 1. |
| [A.16 / C04](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L294) | implemented | `compare` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | Deadlock-/Protokollvergleich sinnvoll; genaue Versuchsparameter ueber Quellverweis. |
| [A.17 / C06](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L303) | validated | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | B-10: Hoeffding-Genauigkeit erfordert sichere Wertebounds, nicht nur 100 Replikationen. |
| [A.18 / C08](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L312) | validated | `replication` | FEHLER; direkt reproduziert | B-01: eastmax/westmax fehlen; direkter CLI-Lauf auf beiden Heads Exit 1. |
| [A.19 / C10](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L321) | implemented | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | Asymmetrisches Protokoll und Deadlockthema plausibel; kein zusaetzlicher Blattfehler bestaetigt. |
| [A.20 / C14](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L330) | implemented | `A1` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | Aufgabe A1 und registrierter Einstieg konsistent; kein zusaetzlicher Blattfehler bestaetigt. |
| [A.21 / C16](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L339) | validated | `A` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | Aufgabe A und registrierter Einstieg konsistent; kein zusaetzlicher Blattfehler bestaetigt. |
| [A.22 / C18](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L348) | specified | `all` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | specified und digitalisierte Daten transparent; Originalautor/Jahr siehe BIB-09. |
| [A.23 / C20](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L360) | implemented | `replication` | FEHLER; direkt reproduziert | B-01: order_scenario/plant_scenario fehlen; direkter CLI-Lauf auf beiden Heads Exit 1. |
| [A.24 / C22](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appB_argesim_katalog_migration.tex#L369) | validated | `jockeying` | gueltig; Default-Lauf hier nicht neu ausgefuehrt | Offizielle Definition vorhanden; 24er-Zaehlung richtig; Parameter-/Prioritaetsdetails aus Quellvertrag. |

## Prioritaet und Abnahme nach einer Ueberarbeitung

Zuerst die drei CLI-Aufrufe, CP1/CP2-Parameter und C15-Konvention berichtigen. Danach physikalische Deutungen und Gueltigkeitsbereiche angleichen. Anschliessend die maschinenlesbaren Migrationsziele reparieren und die redaktionelle Struktur vereinheitlichen. Fuer die spaetere Abnahme genuegt bei CLI-Korrekturen zunaechst ein kleiner ausdruecklich begrenzter Ausfuehrungslauf; schwere historische Performancekampagnen muessen deswegen nicht pauschal wiederholt werden. Die Repositoryquellen wurden in dieser Reviewphase nicht veraendert.
