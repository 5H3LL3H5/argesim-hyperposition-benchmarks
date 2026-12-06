# ARGESIM: Konzept fuer eine durchgaengige Modell- und Aufgabenbeschreibung
**Entscheidungsvorlage - 6. Dezember 2026 - Entwurf fuer spaetere Arbeiten**

Referenzstand dieser Quellstichprobe: v11.0-Release-Kandidat
`be19743ef2118efee6b850cd3102c0320a1b5dae`. Diese Vorlage aendert weder
Buchquellen noch Code oder Release-Artefakte und erteilt keine Freigabe.
Pilot, Sollspuren und Vergleichslabor sind Vorschlaege; in dieser
Vorlage werden keine neuen Simulationsergebnisse berichtet.

## Empfehlung

Den vorhandenen Benchmark-Katalog zum Einstiegspunkt fuer **Aufgabe, Modell und jede einzelne Teilaufgabe** ausbauen. Im Lehrbuch die entscheidenden Gleichungen, Uebergaenge und Algorithmen zeigen, das ausfuehrbare Experiment im Labor lassen. DEVS/NSA-DEVS und QSS als gemeinsame **Ausfuehrungsoptionen** pruefen, nicht als Pflichtformalismus. UML nur dann einsetzen, wenn ein Diagramm eine Frage beantwortet, die der Ereignisgraph oder die Gleichungen nicht klaeren.

**Pilot: C10 Dining Philosophers II zuerst.** Dort laesst sich mit einem einzigen Beispiel pruefen, ob der Katalog vollstaendiger wird, ob ein Ereignisgraph didaktisch hilft und ob die Ordnung gleichzeitiger Ereignisse tatsaechlich reproduzierbar ist. Kein weiterer Ausbau vor der Pilotabnahme; kein Umbau im laufenden Release.

## 1 - Nutzen und Machbarkeit

| Massnahme | Nutzen und Aufwand | Empfehlung |
|---|---|---|
| Katalog: Aufgaben einzeln und praezise beschreiben | Hoher Nutzen: Reproduzierbarkeit und Verstaendlichkeit. Geringer bis mittlerer technischer Aufwand, aber fachliche Quellensichtung je Benchmark. | Zuerst. Vorhandenes Schema und CLI erweitern, kein Parallelkatalog. |
| Gezielter Pseudocode im Buch | Hoher didaktischer Nutzen, geringer Aufwand fuer einzelne Algorithmen. Vollstaendiges Umschreiben waere teuer und erzeugt Doppelpflege. | Selektiv und beim naechsten relevanten Kapitel-Edit. Python-Labore behalten. |
| Ereignisgraph und Referenzspur fuer C10 | Hoher Nutzen: Gleichzeitigkeit und Deadlock werden sichtbar. Mittlerer Aufwand fuer Spezifikation und Sollspuren. | Kern des Piloten. Vorhandene Implementierung wiederverwenden, erst nach Sichtung aendern. |
| UML | Lohnt sich bei Betriebsmodi oder Schnittstellen; praktisch kein Gewinn bei blosser Wiederholung des Ereignisgraphen. Pflegeaufwand steigt mit jeder zusaetzlichen Darstellung. | Hoechstens eine zusaetzliche Sicht je Pilot. |
| DEVS/QSS als gemeinsamer Rahmen | Fuer diskrete Modelle direkt, fuer kontinuierliche oft approximativ, bei Gitter-/Fremdsolvern durch Kopplung. Flaechendeckende Neuimplementierung waere aufwendig und nicht automatisch lehrreicher. | Erst Abdeckungsmatrix und drei kontrastierende Nachweise. |
| Modelica/FMI | Hoher Nutzen, wenn Modell und Solver getrennt vergleichbar sind. Zusatzaufwand fuer Toolchain, Ereignisabgleich und Referenz. | Optionaler C13-Vergleich; FMI nur bei echtem Austauschbedarf. |
| C++23/26 und Rust | Kein notwendiger Baustein des Modellkonzepts. Umbau verschiebt Aufwand auf Toolchain, Paketierung und erneute Regression. | C++23 nur fuer konkret nuetzliche Funktionen mit gepruefter Toolchain; C++26 nicht als Baseline. Rust hoechstens als isolierter, fairer Vergleich. |

### Was im Repository bereits vorhanden ist

Lesestichprobe am oben genannten Commit, keine Benchmark-Ausfuehrung: Der [Katalog](../argesim_benchmarks/catalog.py) hat Kennung, Modellklassen, Quelle und Status. Die [CLI](../argesim_benchmarks/cli.py) hat bereits `describe`, und der [Runner](../argesim_benchmarks/runner.py) bindet C10 lokal ueber **A und B** an. Die [Originalgliederung](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C10/C10-definition.pdf#page=2) ist **i.a, i.b und ii**. Der naechste konkrete Schritt ist daher der Abgleich der vorhandenen A/B-Ergebnisse mit den drei Originalpunkten, nicht die Erfindung weiterer CLI-IDs. Ob A/B heute saemtliche Originalartefakte liefern, ist mit der Stichprobe nicht belegt.

Die [C10-Implementierung](../argesim_benchmarks/models/c10_dining_philosophers.py) gruppiert bereits Ereignisse mit gleicher ganzzahliger Zeit und protokolliert gleichzeitige Zugriffe samt Gewinner und Teilnehmerzustaenden. Der Pilot soll diese vorhandene Fachlogik nutzen und den Vertrag der ausgegebenen Spur pruefen, nicht zuerst den Kalender austauschen.

## 2 - Das Konzept: eine Quelle pro Information

1. **Benchmark-Eintrag:** Ziel, Originalquelle und Revision, Modellgrenze, erlaubte Varianten, mathematischer Formalismus und Modellreferenz. Wiederkehrende Daten wie Einheiten und Parameter nur einmal kanonisch ablegen.
2. **Teilaufgabenvertrag:** stabile fachliche ID; Zuordnung zur Original- und zur bestehenden CLI-ID; Szenario und geaenderte Parameter; Start-/Randbedingungen; ggf. Zufallsverteilung, Zeit- und Konfliktregeln; abzugebende Groessen, Format, Referenz, Vergleichsregel und Toleranz. Muss-Vorgaben ausdruecklich von empfohlenen bzw. frei waehlbaren Verfahren trennen.
3. **Lehrbuchansicht:** Fragestellung, eine passende Grafik, Kernformeln oder knapper Pseudocode und mindestens ein von Hand pruefbarer Schritt. Praktische Pointer zum Katalog und Labor, statt Parameterlisten und Skripte zu kopieren.
4. **Labor und Evidenz:** bestehender Startbefehl und Implementierung; festgehaltene Version und Laufparameter; unabhaengige Sollspur oder Referenz. Das Labor produziert Ergebnisdaten, nicht die einzige Definition der Aufgabe.

Den Pilot zunaechst in das bestehende Datenmodell integrieren. Ein separates YAML-/JSON-Schema ist nur sinnvoll, wenn es eine konkrete Pflegeersparnis bringt, etwa wenn Buch und CLI dieselben Fakten automatisiert verwenden. Detaillierte erklaerende Prosa darf im Katalog bleiben; nicht alles muss maschinenlesbar sein. Lokal pruefbar machen: IDs eindeutig, Zuordnungen vollstaendig, Links und Startbefehle vorhanden, Einheiten und Vergleichsregel angegeben. Buch- und Laborverweise an dieselben IDs binden.

## 3 - Welche Diagramme sich wirklich lohnen

| Leserfrage | Beste Darstellung | Einsatz |
|---|---|---|
| Was wird wann eingeplant, unter welcher Bedingung, und was wird beim Feuern geaendert? | **Ereignisgraph nach Schruben**, kein UML-Zustandsdiagramm | C10-Hauptgrafik: Kreise als Ereignistypen, Updates in geschweiften Klammern, Pfeile mit Bedingung und Verzoegerung. |
| Was passiert konkret bei gleichem Zeitstempel? | **Spurtabelle mit (t, mu)**; UML-Sequenzdiagramm optional | Fuer C10 ist die Tabelle erster Wahl: zwei Ansprueche, ein Staebchen, ein Gewinner. Ein Sequenzdiagramm erst bei Bedarf, wenn die Nachrichten zwischen Philosophen und Vergabestelle gezeigt werden sollen. |
| In welchen Modi befindet sich ein einzelner Teilnehmer? | **UML-Zustandsdiagramm** oder Harel-Statechart | Fuer C10 optional fuer Denken/Warten/Essen, wenn es im Vergleich von Zustands- und Ereignissicht gebraucht wird. Fuer den C13-Regler eher sinnvoll, sofern es tatsaechlich Betriebsmodi und Umschaltregeln gibt. |
| Wie sind Modell, Regler, Sensorik und Solver gekoppelt? | Schlichtes Blockbild oder **UML-Komponentendiagramm** | C13: Blockbild fuer den physikalischen Signalfluss; UML nur wenn Softwarekomponenten, Ports und Zustaendigkeiten Gegenstand sind. |
| Was ist die Dynamik bzw. wie laeuft ein numerischer Schritt? | Gleichungen, Pseudocode oder Fehlerdiagramm | Federwagen/QSS: Zustandsraumform und Nachrechnung, kein UML-Pflichtbild. |

UML ist standardisiert, Harel liefert den Hintergrund zu Hierarchie und Nebenlaeufigkeit. Keines von beiden legt automatisch die C10-Vergaberegel fest. Die publizierte C10-Stateflow-Loesung ist ein sinnvoller Vergleich, aber kein Ersatz fuer die Originaldefinition. [OMG UML 2.5.1](https://www.omg.org/spec/UML/2.5.1), [Harel](https://doi.org/10.1016/0167-6423%2887%2990035-9), [C10-Stateflow](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C10/C10-solution-Simulink.pdf), [C10-Ereignisgraph nach Buss](https://www.sne-journal.org/fileadmin/user_upload_sne/SNE_Issues_OA/SNE_13/sne.13.37.pdf#page=29).

## 4 - C10: Architektur und Abnahme

**Zeit und Vorrang trennen.** Im vorhandenen [NSA-DEVS-`HyperTime`](../nsa_devs/hypertime.py) wird nach Makrozeit und Mikroschritt geordnet; der [Scheduler](../nsa_devs/scheduler.py) nutzt bei Gleichstand zusaetzlich Prioritaet und Einfuegereihenfolge. Das ist gute Infrastruktur, aber keine fachliche Entscheidung darueber, wer ein Staebchen erhaelt. Der C10-Konflikt zwischen Links- und Rechtszugriff muss als **explizite Vergaberegel** modelliert sein: Bei gleichzeitigem Zugriff gewinnt laut Original der rechts sitzende Philosoph das links von ihm liegende Staebchen. Die offiziellen Laufversuche starten mit fuenf denkenden Philosophen; Denk- und Esszeiten sind diskret gleichverteilt auf den ganzen Zahlen 1 bis 10. Empfehlung fuer den Pilot: faellige Anforderungen eines logischen Vergabeschritts erfassen, den Originalvorrang auf derselben Ressource anwenden und die Entscheidung im Ereignisprotokoll sichtbar machen. Die allgemeine Scheduler-Ordnungsregel ist keine Aussage darueber, welchen Kalender der C10-Runner benutzt.

- **C10-i.a:** Ein Lauf bis zum Deadlock. Phasendauern pro Person und insgesamt mit Mittelwert und Standardabweichung, Staebchennutzung einzeln und zusammen. Stichprobengroesse und Behandlung am Deadlock noch laufender Phasen ausdruecklich festlegen.
- **C10-i.b:** Im selben Lauf einen realen gleichzeitigen Ressourcenkonflikt zeigen: Zeit/Mikroschritt, beide Anforderungen, Eigentuemer vor und nach Vergabe, Gewinner und weiter wartender Teilnehmer.
- **C10-ii:** Mindestens 50 bestaetigte Deadlock-Laeufe, Min./Max. der Endzeit und Erkennungsverfahren. Zeitlimits oder leere fehlerhafte Agenda nicht als Deadlock zaehlen.
- **Zusaetzlicher Solltest:** Als deterministischen Sonderfall fuenf gleiche erste Denkzeiten (je 1) vorgeben und pruefen, ob nach der Linksvergabe das erwartete zyklische Warten bei t=1 eintritt; dies ist kein Ersatz fuer die vorgeschriebene Zufallsverteilung. Separat den konkurrierenden Links-/Rechtswunsch testen, auch mit vertauschter Einfuegereihenfolge. Der Gewinner darf sich dadurch nicht aendern. Ein Freigabefall prueft, dass wartende Teilnehmer nicht faelschlich als Deadlock gewertet werden.

**Abnahmekriterium:** Eine zweite Person kann alle Originalpunkte aus dem Katalog rekonstruieren, die Sollspur vor Ausfuehrung erklaeren und das Experiment anhand der vorgesehenen Artefakte nachvollziehen. Sie braucht dafuer weder den Quellcode noch die bereits bekannten Resultate.

## 5 - DEVS/QSS: drei Faelle statt eines Universalversprechens

- **C10 (direkt):** Den gewaehlten Ereignisgraphen und die DEVS-/NSA-DEVS-Ausfuehrung gegen dieselbe Fachspur pruefen. Keine QSS-Schicht.
- **Federwagen (numerisch approximiert):** Originalgleichungen und analytische Loesung beibehalten. QSS und konventionellen Integrator als Varianten vergleichen; Zustands- und Energiefehler bei verfeinertem Quantum getrennt bewerten. Der Simulator bekommt eine gemeinsame Schnittstelle, nicht die Hoheit ueber die Modellbeschreibung.
- **Kavitaet (gekoppelt oder diskretisiert):** LBM zunaechst als getakteten Block einbinden, wenn Kopplung einen Mehrwert bringt. Die synchrone Gittersemantik bewahren. Eine PDE -> Raumdiskretisierung -> QSS-Studie waere ein eigenes Paket mit unabhaengigen Raum-/Zeitfehlern; keine Gleichsetzung mit LBM.

Notiere je Benchmark: **spuraequivalent**, **approximiert**, **gekoppelt** oder **noch offen**; jeweils unter welchen Annahmen und durch welchen Nachweis. Das deckt alle Eintraege transparent ab, ohne eine nicht belegte allgemeine Aequivalenz zu behaupten. [Kofman/Junco: QSS](https://www.fceia.unr.edu.ar/~kofman/files/qss.pdf), [Zeigler/Vahie: DEVS und kombinierte Modelle](https://informs-sim.org/wsc93papers/1993_0079.pdf).

## Umsetzungspfad und Stopregel

1. **C10-Katalogpilot:** Original gegen A/B abgleichen, Luecken dokumentieren, Teilaufgabenvertrag und Graph entwerfen, drei deterministische Spuren pruefen.
2. **Nur bei bestandenem Pilot:** Federwagen als schlanken Vergleich dazu; hybride Darstellung am C13-Kran ausprobieren, Modelica optional. Die Kavitaet als Gegenprobe fuer den Ausfuehrungsrahmen separat halten.
3. **Vor Serienrollout:** Pruefen, ob ein neuer Eintrag ohne zusaetzliche Tabelle, doppelte Parameterpflege oder ueberfluessige Grafik entsteht. Wenn nicht, Schema vereinfachen. Keine neue Modellierungssprache, kein automatischer Generator und keine Migration ohne messbaren Nutzen.

**Entscheidung:** Katalogpraezisierung und C10-Ereignisgraph befuerworten. UML punktuell, fuer C10 nur als begruendete Zweitsicht. DEVS/QSS als untersuchbare Referenzarchitektur weiterverfolgen, nicht als Vorgabe fuer alle Implementierungen.

## Redaktionelle Empfehlung: "Vertiefung" statt "Forschung" als dritte Uebungsstufe

Im Buch gibt es die Stufen **Basis - Transfer - Forschung**. Die beiden als "Forschung" markierten Aufgaben in Kapitel III.12 verlangen zum Beispiel einen Audit-Plan bzw. einen kombinierten Nachweisvertrag. Das sind anspruchsvolle Aufgaben mit einer vorgegebenen Fragestellung, aber noch keine eigenstaendige Forschungsarbeit. [Beispiele im Kapitelquelltext](../book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex).

- **Basis:** ein eingefuehrtes Konzept nachvollziehen oder direkt anwenden.
- **Transfer:** ein bekanntes Vorgehen auf einen anderen Fall uebertragen und die Wahl begruenden.
- **Vertiefung:** mehrere Konzepte verbinden, Annahmen kritisch pruefen, eine Messung oder einen Nachweis entwerfen. Das Ergebnis ist anhand von Kriterien beurteilbar, auch wenn es mehrere vertretbare Loesungen gibt.
- **Optionales Forschungsprojekt:** separat kennzeichnen. Die Lernenden schaerfen eine offene Frage selbst, waehlen eine Untersuchungsmethode, erheben eigene Evidenz und diskutieren Grenzen. Es muss kein weltweit neues Ergebnis entstehen.

Damit bleibt das Anspruchsniveau unveraendert, aber die Rubrik verspricht keine Forschung, wo eine vertiefende Entwurfs- oder Analyseaufgabe gemeint ist. Fuer C10: Ereignisspur nachvollziehen (Basis), Konkurrenzfall uebertragen (Transfer), Aenderung der Konfliktregel mit Gegenbeispiel und Begruendung bewerten (Vertiefung). Eine offene Studie zu alternativen Vergaberegeln waere ein separates Projekt. **Vorschlag fuer eine spaetere Buchaenderung:** Aufgaben exemplarisch pruefen und danach sichtbare Kategorie, Legende und gegebenenfalls Pruefregeln zusammen umstellen. Offizielle ARGESIM-Aufgabenbezeichnungen bleiben davon unberuehrt.

## Forschungsausblicke und PINN-Vergleich (Vorschlag)

**Band I:** knapper Ausblick zu den Grenzen numerischer Garantien. Ein kleines Residuum ist ohne geeignete Stabilitaetsinformation kein allgemeines Fehlerzertifikat. Ein Beispiel verbindet Fehlerabschaetzung, Randbedingungen und beobachtete Erhaltungsgroessen.

**Band II:** Werkstattkapitel "Offene Solverfragen" mit vorhandenen QSS-/PDES-/LBM-Messungen. Moegliche Ursachen fuer negative Speedups mit kontrollierten Variationen von Ereignisdichte und Kommunikationskosten untersuchen, statt aus vorhandenen Messungen allein Kausalitaet abzuleiten. Literaturstand datieren; Resultate und offene Hypothesen trennen.

**Band III:** nach einem tragfaehigen Pilot ein Kapitel "PINNs als PDE-Loeser?". Ein PINN passt ueblicherweise eine Loesung fuer **ein konkretes** Vorwaerts- oder Inversproblem an. FNO/DeepONet approximieren dagegen eine Loesungskarte fuer eine vorgegebene Problemfamilie. PDE-Foundation-Modelle wie Poseidon zeigen Transfer auf neue Aufgaben, aber keine universelle Zuverlaessigkeit ohne Pruefung oder Anpassung. Ein Hybrid kann ein Netz als Startwert oder Korrektur verwenden und den klassischen Solver mit seinem regulaeren Abbruch- und Pruefverfahren weiterlaufen lassen; das Netz erbt dadurch keine allgemeine Fehlergarantie. [Raissi et al.](https://doi.org/10.1016/j.jcp.2018.10.045), [FNO](https://arxiv.org/abs/2010.08895), [Poseidon](https://proceedings.neurips.cc/paper_files/paper/2024/hash/84e1b1ec17bb11c57234e96433022a9a-Abstract-Conference.html), [HINTS](https://doi.org/10.1038/s42256-024-00910-x).

**Vergleichslabor:** 1D-Waermeleitung mit analytisch loesbarem Startfall, klassischer Finite-Differenzen-/MOL-Referenz und PINN. Danach inverse Schaetzung der Temperaturleitfaehigkeit aus wenigen verrauschten Sensoren; klassische PDE-gestuetzte Kleinste-Quadrate-Schaetzung auf denselben Daten als Baseline. Sensorpositionen/-zeiten vorab festlegen und Parametersensitivitaet pruefen: fehlende Identifizierbarkeit ist kein Trainingsfehler. Feldfehler auf unabhaengigen Punkten, Rand-/Anfangsfehler, Parameterfehler und Streuung ueber mehrere Starts messen. Aufwand fuer Datenerzeugung, Training bzw. Optimierung und Vorhersage separat und gesamt ausweisen. Als Zusatzversuch gegebenenfalls Netz-Startwert plus klassischer Loeser fuer ein wiederholt zu loesendes System testen; Zeit bis zur gleichen Toleranz vergleichen. Negative Resultate zeigen. [FEM-Vergleich](https://doi.org/10.1093/imamat/hxae011), [PINNacle](https://proceedings.neurips.cc/paper_files/paper/2024/hash/8c63299fb2820ef41cb05e2ff11836f5-Abstract-Datasets_and_Benchmarks_Track.html).
