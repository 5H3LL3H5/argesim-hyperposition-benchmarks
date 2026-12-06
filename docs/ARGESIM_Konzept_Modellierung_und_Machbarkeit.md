# ARGESIM: Konzept für eine durchgängige Modell- und Aufgabenbeschreibung
**Entscheidungsvorlage · 6. Dezember 2026 · Entwurf; keine Änderungen an Buchquellen, Code oder Release**

## Empfehlung

Den vorhandenen Benchmark-Katalog zum Einstiegspunkt für **Aufgabe, Modell und jede einzelne Teilaufgabe** ausbauen. Im Lehrbuch die entscheidenden Gleichungen, Übergänge und Algorithmen zeigen, das ausführbare Experiment im Labor lassen. DEVS/NSA-DEVS und QSS als gemeinsame **Ausführungsoptionen** prüfen, nicht als Pflichtformalismus. UML nur dann einsetzen, wenn ein Diagramm eine Frage beantwortet, die der Ereignisgraph oder die Gleichungen nicht klären.

**Pilot: C10 Dining Philosophers II zuerst.** Dort lässt sich mit einem einzigen Beispiel prüfen, ob der Katalog vollständiger wird, ob ein Ereignisgraph didaktisch hilft und ob die Ordnung gleichzeitiger Ereignisse tatsächlich reproduzierbar ist. Kein weiterer Ausbau vor der Pilotabnahme; kein Umbau im laufenden Release.

## 1 · Nutzen und Machbarkeit

| Maßnahme | Nutzen und Aufwand | Empfehlung |
|---|---|---|
| Katalog: Aufgaben einzeln und präzise beschreiben | Hoher Nutzen: Reproduzierbarkeit und Verständlichkeit. Geringer bis mittlerer technischer Aufwand, aber fachliche Quellensichtung je Benchmark. | Zuerst. Vorhandenes Schema und CLI erweitern, kein Parallelkatalog. |
| Gezielter Pseudocode im Buch | Hoher didaktischer Nutzen, geringer Aufwand für einzelne Algorithmen. Vollständiges Umschreiben wäre teuer und erzeugt Doppelpflege. | Selektiv und beim nächsten relevanten Kapitel-Edit. Python-Labore behalten. |
| Ereignisgraph und Referenzspur für C10 | Hoher Nutzen: Gleichzeitigkeit und Deadlock werden sichtbar. Mittlerer Aufwand für Spezifikation und Sollspuren. | Kern des Piloten. Vorhandene Implementierung wiederverwenden, erst nach Sichtung ändern. |
| UML | Lohnt sich bei Betriebsmodi oder Schnittstellen; praktisch kein Gewinn bei bloßer Wiederholung des Ereignisgraphen. Pflegeaufwand steigt mit jeder zusätzlichen Darstellung. | Höchstens eine zusätzliche Sicht je Pilot. |
| DEVS/QSS als gemeinsamer Rahmen | Für diskrete Modelle direkt, für kontinuierliche oft approximativ, bei Gitter-/Fremdsolvern durch Kopplung. Flächendeckende Neuimplementierung wäre aufwendig und nicht automatisch lehrreicher. | Erst Abdeckungsmatrix und drei kontrastierende Nachweise. |
| Modelica/FMI | Hoher Nutzen, wenn Modell und Solver getrennt vergleichbar sind. Zusatzaufwand für Toolchain, Ereignisabgleich und Referenz. | Optionaler C13-Vergleich; FMI nur bei echtem Austauschbedarf. |
| C++23/26 und Rust | Kein notwendiger Baustein des Modellkonzepts. Umbau verschiebt Aufwand auf Toolchain, Paketierung und erneute Regression. | C++23 nur für konkret nützliche Funktionen mit geprüfter Toolchain; C++26 nicht als Baseline. Rust höchstens als isolierter, fairer Vergleich. |

### Was im Repository bereits vorhanden ist

Lesestichprobe auf `main`, keine Ausführung: Der [Katalog](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/main/argesim_benchmarks/catalog.py) hat Kennung, Modellklassen, Quelle und Status. Die [CLI](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/main/argesim_benchmarks/cli.py) hat bereits `describe`, und der [Runner](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/main/argesim_benchmarks/runner.py) bindet C10 lokal über **A und B** an. Die [Originalgliederung](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C10/C10-definition.pdf#page=2) ist **i.a, i.b und ii**. Der nächste konkrete Schritt ist daher der Abgleich der vorhandenen A/B-Ergebnisse mit den drei Originalpunkten, nicht die Erfindung weiterer CLI-IDs. Ob A/B heute sämtliche Originalartefakte liefern, ist mit der Stichprobe nicht belegt.

## 2 · Das Konzept: eine Quelle pro Information

1. **Benchmark-Eintrag:** Ziel, Originalquelle und Revision, Modellgrenze, erlaubte Varianten, mathematischer Formalismus und Modellreferenz. Wiederkehrende Daten wie Einheiten und Parameter nur einmal kanonisch ablegen.
2. **Teilaufgabenvertrag:** stabile fachliche ID; Zuordnung zur Original- und zur bestehenden CLI-ID; Szenario und geänderte Parameter; Start-/Randbedingungen; ggf. Zufallsverteilung, Zeit- und Konfliktregeln; abzugebende Größen, Format, Referenz, Vergleichsregel und Toleranz. Muss-Vorgaben ausdrücklich von empfohlenen bzw. frei wählbaren Verfahren trennen.
3. **Lehrbuchansicht:** Fragestellung, eine passende Grafik, Kernformeln oder knapper Pseudocode und mindestens ein von Hand prüfbarer Schritt. Praktische Pointer zum Katalog und Labor, statt Parameterlisten und Skripte zu kopieren.
4. **Labor und Evidenz:** bestehender Startbefehl und Implementierung; festgehaltene Version und Laufparameter; unabhängige Sollspur oder Referenz. Das Labor produziert Ergebnisdaten, nicht die einzige Definition der Aufgabe.

Den Pilot zunächst in das bestehende Datenmodell integrieren. Ein separates YAML-/JSON-Schema ist nur sinnvoll, wenn es eine konkrete Pflegeersparnis bringt, etwa wenn Buch und CLI dieselben Fakten automatisiert verwenden. Detaillierte erklärende Prosa darf im Katalog bleiben; nicht alles muss maschinenlesbar sein. Lokal prüfbar machen: IDs eindeutig, Zuordnungen vollständig, Links und Startbefehle vorhanden, Einheiten und Vergleichsregel angegeben. Buch- und Laborverweise an dieselben IDs binden.

## 3 · Welche Diagramme sich wirklich lohnen

| Leserfrage | Beste Darstellung | Einsatz |
|---|---|---|
| Was wird wann eingeplant, unter welcher Bedingung, und was wird beim Feuern geändert? | **Ereignisgraph nach Schruben**, kein UML-Zustandsdiagramm | C10-Hauptgrafik: Kreise als Ereignistypen, Updates in geschweiften Klammern, Pfeile mit Bedingung und Verzögerung. |
| Was passiert konkret bei gleichem Zeitstempel? | **Spurtabelle mit (t, μ)**; UML-Sequenzdiagramm optional | Für C10 ist die Tabelle erster Wahl: zwei Ansprüche, ein Stäbchen, ein Gewinner. Ein Sequenzdiagramm erst bei Bedarf, wenn die Nachrichten zwischen Philosophen und Vergabestelle gezeigt werden sollen. |
| In welchen Modi befindet sich ein einzelner Teilnehmer? | **UML-Zustandsdiagramm** oder Harel-Statechart | Für C10 optional für Denken/Warten/Essen, wenn es im Vergleich von Zustands- und Ereignissicht gebraucht wird. Für den C13-Regler eher sinnvoll, sofern es tatsächlich Betriebsmodi und Umschaltregeln gibt. |
| Wie sind Modell, Regler, Sensorik und Solver gekoppelt? | Schlichtes Blockbild oder **UML-Komponentendiagramm** | C13: Blockbild für den physikalischen Signalfluss; UML nur wenn Softwarekomponenten, Ports und Zuständigkeiten Gegenstand sind. |
| Was ist die Dynamik bzw. wie läuft ein numerischer Schritt? | Gleichungen, Pseudocode oder Fehlerdiagramm | Federwagen/QSS: Zustandsraumform und Nachrechnung, kein UML-Pflichtbild. |

UML ist standardisiert, Harel liefert den Hintergrund zu Hierarchie und Nebenläufigkeit. Keines von beiden legt automatisch die C10-Vergaberegel fest. Die publizierte C10-Stateflow-Lösung ist ein sinnvoller Vergleich, aber kein Ersatz für die Originaldefinition. [OMG UML 2.5.1](https://www.omg.org/spec/UML/2.5.1), [Harel](https://doi.org/10.1016/0167-6423(87)90035-9), [C10-Stateflow](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C10/C10-solution-Simulink.pdf), [C10-Ereignisgraph nach Buss](https://www.sne-journal.org/fileadmin/user_upload_sne/SNE_Issues_OA/SNE_13/sne.13.37.pdf#page=29).

## 4 · C10: Architektur und Abnahme

**Zeit und Vorrang trennen.** Im vorhandenen [NSA-DEVS-`HyperTime`](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/main/nsa_devs/hypertime.py) wird nach Makrozeit und Mikroschritt geordnet; der [Scheduler](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/main/nsa_devs/scheduler.py) nutzt bei Gleichstand zusätzlich Priorität und Einfügereihenfolge. Das ist gute Infrastruktur, aber keine fachliche Entscheidung darüber, wer ein Stäbchen erhält. Der C10-Konflikt zwischen Links- und Rechtszugriff muss als **explizite Vergaberegel** modelliert sein. Empfehlung für den Pilot: fällige Anforderungen eines logischen Vergabeschritts erfassen, den Originalvorrang auf derselben Ressource anwenden und die Entscheidung im Ereignisprotokoll sichtbar machen. Ob der C10-Runner heute diesen Scheduler benutzt, wurde nicht geprüft.

- **C10-i.a:** Ein Lauf bis zum Deadlock. Phasendauern pro Person und insgesamt mit Mittelwert und Standardabweichung, Stäbchennutzung einzeln und zusammen. Stichprobengröße und Behandlung am Deadlock noch laufender Phasen ausdrücklich festlegen.
- **C10-i.b:** Im selben Lauf einen realen gleichzeitigen Ressourcenkonflikt zeigen: Zeit/Mikroschritt, beide Anforderungen, Eigentümer vor und nach Vergabe, Gewinner und weiter wartender Teilnehmer.
- **C10-ii:** Mindestens 50 bestätigte Deadlock-Läufe, Min./Max. der Endzeit und Erkennungsverfahren. Zeitlimits oder leere fehlerhafte Agenda nicht als Deadlock zählen.
- **Zusätzlicher Solltest:** Fünf gleiche erste Denkzeiten (je 1) führen nach der Linksvergabe zum zyklischen Warten bei t=1. Separat den konkurrierenden Links-/Rechtswunsch testen, auch mit vertauschter Einfügereihenfolge. Der Gewinner darf sich dadurch nicht ändern. Ein Freigabefall prüft, dass wartende Teilnehmer nicht fälschlich als Deadlock gewertet werden.

**Abnahmekriterium:** Eine zweite Person kann alle Originalpunkte aus dem Katalog rekonstruieren, die Sollspur vor Ausführung erklären und das Experiment anhand der vorgesehenen Artefakte nachvollziehen. Sie braucht dafür weder den Quellcode noch die bereits bekannten Resultate.

## 5 · DEVS/QSS: drei Fälle statt eines Universalversprechens

- **C10 (direkt):** Den gewählten Ereignisgraphen und die DEVS-/NSA-DEVS-Ausführung gegen dieselbe Fachspur prüfen. Keine QSS-Schicht.
- **Federwagen (numerisch approximiert):** Originalgleichungen und analytische Lösung beibehalten. QSS und konventionellen Integrator als Varianten vergleichen; Zustands- und Energiefehler bei verfeinertem Quantum getrennt bewerten. Der Simulator bekommt eine gemeinsame Schnittstelle, nicht die Hoheit über die Modellbeschreibung.
- **Kavität (gekoppelt oder diskretisiert):** LBM zunächst als getakteten Block einbinden, wenn Kopplung einen Mehrwert bringt. Die synchrone Gittersemantik bewahren. Eine PDE→Raumdiskretisierung→QSS-Studie wäre ein eigenes Paket mit unabhängigen Raum-/Zeitfehlern; keine Gleichsetzung mit LBM.

Notiere je Benchmark: **spuräquivalent**, **approximiert**, **gekoppelt** oder **noch offen**; jeweils unter welchen Annahmen und durch welchen Nachweis. Das deckt alle Einträge transparent ab, ohne eine nicht belegte allgemeine Äquivalenz zu behaupten. [Kofman/Junco: QSS](https://www.fceia.unr.edu.ar/~kofman/files/qss.pdf), [Zeigler/Vahie: DEVS und kombinierte Modelle](https://informs-sim.org/wsc93papers/1993_0079.pdf).

## Umsetzungspfad und Stopregel

1. **C10-Katalogpilot:** Original gegen A/B abgleichen, Lücken dokumentieren, Teilaufgabenvertrag und Graph entwerfen, drei deterministische Spuren prüfen.
2. **Nur bei bestandenem Pilot:** Federwagen als schlanken Vergleich dazu; hybride Darstellung am C13-Kran ausprobieren, Modelica optional. Die Kavität als Gegenprobe für den Ausführungsrahmen separat halten.
3. **Vor Serienrollout:** Prüfen, ob ein neuer Eintrag ohne zusätzliche Tabelle, doppelte Parameterpflege oder überflüssige Grafik entsteht. Wenn nicht, Schema vereinfachen. Keine neue Modellierungssprache, kein automatischer Generator und keine Migration ohne messbaren Nutzen.

**Entscheidung:** Katalogpräzisierung und C10-Ereignisgraph befürworten. UML punktuell, für C10 nur als begründete Zweitsicht. DEVS/QSS als untersuchbare Referenzarchitektur weiterverfolgen, nicht als Vorgabe für alle Implementierungen.

## Redaktionelle Empfehlung: „Vertiefung“ statt „Forschung“ als dritte Übungsstufe

Im Buch gibt es die Stufen **Basis – Transfer – Forschung**. Die beiden als „Forschung“ markierten Aufgaben in Kapitel III.12 verlangen zum Beispiel einen Audit-Plan bzw. einen kombinierten Nachweisvertrag. Das sind anspruchsvolle Aufgaben mit einer vorgegebenen Fragestellung, aber noch keine eigenständige Forschungsarbeit. [Beispiele im Kapitelquelltext](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/main/book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex).

- **Basis:** ein eingeführtes Konzept nachvollziehen oder direkt anwenden.
- **Transfer:** ein bekanntes Vorgehen auf einen anderen Fall übertragen und die Wahl begründen.
- **Vertiefung:** mehrere Konzepte verbinden, Annahmen kritisch prüfen, eine Messung oder einen Nachweis entwerfen. Das Ergebnis ist anhand von Kriterien beurteilbar, auch wenn es mehrere vertretbare Lösungen gibt.
- **Optionales Forschungsprojekt:** separat kennzeichnen. Die Lernenden schärfen eine offene Frage selbst, wählen eine Untersuchungsmethode, erheben eigene Evidenz und diskutieren Grenzen. Es muss kein weltweit neues Ergebnis entstehen.

Damit bleibt das Anspruchsniveau unverändert, aber die Rubrik verspricht keine Forschung, wo eine vertiefende Entwurfs- oder Analyseaufgabe gemeint ist. Für C10: Ereignisspur nachvollziehen (Basis), Konkurrenzfall übertragen (Transfer), Änderung der Konfliktregel mit Gegenbeispiel und Begründung bewerten (Vertiefung). Eine offene Studie zu alternativen Vergaberegeln wäre ein separates Projekt. **Vorschlag für eine spätere Buchänderung:** Aufgaben exemplarisch prüfen und danach sichtbare Kategorie, Legende und gegebenenfalls Prüfregeln zusammen umstellen. Offizielle ARGESIM-Aufgabenbezeichnungen bleiben davon unberührt.

## Forschungsausblicke und PINN-Vergleich (Ergänzung)

**Band I:** knapper Ausblick zu den Grenzen numerischer Garantien. Ein kleines Residuum ist ohne geeignete Stabilitätsinformation kein allgemeines Fehlerzertifikat. Ein Beispiel verbindet Fehlerabschätzung, Randbedingungen und beobachtete Erhaltungsgrößen.

**Band II:** Werkstattkapitel „Offene Solverfragen“ mit vorhandenen QSS-/PDES-/LBM-Messungen. Negative Speedups, Ereignisdichte und Kommunikationskosten kausal untersuchen, statt nur Methoden aufzulisten. Literaturstand datieren; Resultate und offene Hypothesen trennen.

**Band III:** nach einem tragfähigen Pilot ein Kapitel „PINNs als PDE-Löser?“. Ein PINN passt üblicherweise eine Lösung für **ein konkretes** Vorwärts- oder Inversproblem an. FNO/DeepONet approximieren dagegen eine Lösungskarte für eine vorgegebene Problemfamilie. PDE-Foundation-Modelle wie Poseidon zeigen Transfer auf neue Aufgaben, aber keine universelle Zuverlässigkeit ohne Prüfung oder Anpassung. Ein Hybrid kann ein Netz als Startwert oder Korrektur verwenden und den klassischen Solver mit seinem regulären Abbruch- und Prüfverfahren weiterlaufen lassen; das Netz erbt dadurch keine allgemeine Fehlergarantie. [Raissi et al.](https://doi.org/10.1016/j.jcp.2018.10.045), [FNO](https://arxiv.org/abs/2010.08895), [Poseidon](https://proceedings.neurips.cc/paper_files/paper/2024/hash/84e1b1ec17bb11c57234e96433022a9a-Abstract-Conference.html), [HINTS](https://doi.org/10.1038/s42256-024-00910-x).

**Vergleichslabor:** 1D-Wärmeleitung mit analytisch lösbarem Startfall, klassischer Finite-Differenzen-/MOL-Referenz und PINN. Danach inverse Schätzung der Temperaturleitfähigkeit aus wenigen verrauschten Sensoren; klassische PDE-gestützte Kleinste-Quadrate-Schätzung auf denselben Daten als Baseline. Sensorpositionen/-zeiten vorab festlegen und Parametersensitivität prüfen: fehlende Identifizierbarkeit ist kein Trainingsfehler. Feldfehler auf unabhängigen Punkten, Rand-/Anfangsfehler, Parameterfehler und Streuung über mehrere Starts messen. Aufwand für Datenerzeugung, Training bzw. Optimierung und Vorhersage separat und gesamt ausweisen. Als Zusatzversuch gegebenenfalls Netz-Startwert plus klassischer Löser für ein wiederholt zu lösendes System testen; Zeit bis zur gleichen Toleranz vergleichen. Negative Resultate zeigen. [FEM-Vergleich](https://doi.org/10.1093/imamat/hxae011), [PINNacle](https://proceedings.neurips.cc/paper_files/paper/2024/hash/8c63299fb2820ef41cb05e2ff11836f5-Abstract-Datasets_and_Benchmarks_Track.html).
