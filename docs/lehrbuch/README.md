# Numerische Simulation dynamischer Systeme

## Aktuelle Ausgabe v11.1

Drei Baende, 34 Kapitel und sechs Anhaenge A-F.
[Band I](../ARGESIM_Band_I_Grundlagen.pdf) |
[Band II](../ARGESIM_Band_II_Solvertechnik.pdf) |
[Band III](../ARGESIM_Band_III_Anwendungen.pdf) |
[Gesamtausgabe](../ARGESIM_SOLVER_STUDY.pdf) |
[Buchstand und SHA-256](../ARGESIM_Buchstand.json) |
[LaTeX-Quellen](../../book/canonical/).

Das [Bachelor-ZIP](../ARGESIM_Bachelor_Rechenlabor.zip?raw=true) ist Core:
7 Standardlabore und 18 Mini-Experimente. Full (`--full-lab ZIP`) enthaelt
20 Standardlabore, 18 Mini-Experimente und die erweiterten Altdaten-Pfade.
Beide verwenden bei Git-gestuetzter Paketierung den Stand `HEAD` und nennen
ihn in `M14_BUILD.json`. Das Operatoren-ZIP ist ein separates Produkt,
weder Core noch Full. Der Studienbuch-Workflow liefert Full als eigenes
Artefakt mit dem historischen Namen `ARGESIM-Rechenlabor-v10.0`.

## Historische Gesamtausgabe v9.22 und Messstudien

Die Studie zu zwei Diffusionsfeldern vergleicht Modaloperator, FNO, UNO, CoDA-NO, Hybridmodelle und D2Q5-LBM. [Kapitel 9.44](gesamtausgabe/kapitel/09.md#druck-modal-studie) | [Studienlabor, Trainingszustaende und Laufbefehle](gesamtausgabe/rechenlabor/modaloperator/README.md) | [Gemessene Gesamtzeiten mit LBM](gesamtausgabe/rechenlabor/modaloperator/results/runtime/total_jobs.csv) | [Eigenstaendig ausfuehrbares Operatorenlabor als ZIP](../ARGESIM_Operatoren_Vergleichsstudie.zip?raw=true)

Das Operatoren-ZIP enthaelt die Studie mit 42 Netzzustaenden und beiden LBM-Kernen. Nach dem separaten Entpacken beginnt der Versuch in `rechenlabor/modaloperator/README.md`; dieses Verzeichnis ist nicht Teil von Core.

**Christian Stenzel | Gesamtausgabe v9.22 | 18 Fachkapitel und vier Anhaenge**

Die mathematischen Grundlagen fuehren von Fehlermassen und Stabilitaet zu Zeitintegration, Ereignissen und raeumlicher Diskretisierung. Kapitel 6 erklaert die Kalender der QSS-Familie. Kapitel 16 prueft die Verfahren an der CP2-Kavitaet. Kapitel 18 vergleicht ihre Entscheidungen an den ARGESIM-Modellfenstern. Die Ausgabe enthaelt 100 nummerierte Abbildungen. [Kapitel 16 untersucht die Skalierung der Kavitaet](gesamtausgabe/kapitel/16.md#cp2-skalierung-auswertung) mit 1, 2, 4 und 8 Prozessen.

[CP2-Kavitaet vom Ruhezustand bis Takt 350 000](gesamtausgabe/kapitel/16.md#verlauf-pruefung)

[Historische v9.22-PDF](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8ecfccad7f42f5939126c94963d2397944c4f4f4/docs/ARGESIM_SOLVER_STUDY.pdf) | [Volltext und Kapitelfahrplan](gesamtausgabe/lehrbuch_numerische_simulation.md) | [Einzelkapitel](gesamtausgabe/kapitel)

## Messungen und Rechenlabor

Im Revisionsvergleich sind die Ergebnisse von 399 Basisfaellen, 456 erweiterten Einstellungen, 520 Auswahlversuchen und 138 RK23-Vergleichen paarweise zugeordnet. Die ergaenzende Skalierungspruefung enthaelt 82 Vertragsproben sowie zwoelf direkte Gegenlaeufe. Die Vollgitterstudie dokumentiert auch die bis zum Zeitlimit erreichten Zustaende.

[1.513 Vergleichszeilen (CSV)](gesamtausgabe/rechenlabor/qss_pruefung/messung/kontakt_v919/vergleich.csv) | [Wiederholungsprotokoll](gesamtausgabe/rechenlabor/qss_pruefung/README.md) | [Historische Labornotizen und Paketgrenzen](gesamtausgabe/Labor.md)

## Forschungsstudie zur Parallelisierung von QSS

Wann darf ein logischer Prozess bis zur naechsten vorhergesagten Schwelle vorausrechnen? Die Studie zu Kapitel 6 leitet sichere Zeitgrenzen und die Bedingungen fuer lokale Rollbacks her. Kapitel 6 fuehrt die Messungen mit bis zu acht Prozessen anhand der Grundwasserfahne ein. Kapitel 16 vergleicht LBM, klassisches AB2, adaptives DOP853 und Gruppen-QSS auf allen 257 x 257 Knoten bis zum selben Endtermin. [Lehrbeispiel und Uebung](gesamtausgabe/kapitel/06.md#pdes-vorausschau) | [Laufzeiten und Referenzfehler](gesamtausgabe/kapitel/16.md#cp2-voll-direktvergleich) | [Messpakete und Wiederholung](gesamtausgabe/rechenlabor/pdes_partitionierung/README.md)

[Forschungsstudie als PDF](QSS_PDES_Studie.pdf) | [Text und Quellen](QSS_PDES_Studie.md) | [Messwerte der seriellen Kontrolllaeufe](QSS_PDES_Referenzen.json) | [Python-Referenz](../../argesim_benchmarks/qss_pdes_calendar.py) | [Kalender- und Kausalitaetstests](../../tests/test_qss_pdes_calendar.py)

## Druckausgabe und Nachweise

`python scripts/build_studienbuch.py --check` vergleicht kanonische
Quellen und publizierte Dateien mit dem Buchstand, ohne neu zu bauen.
Fuer einen v11.1-Kandidaten mit nativer XeLaTeX-Umgebung oder Docker ein
separates Ausgabeverzeichnis verwenden:

```sh
python scripts/build_studienbuch.py --volume all --output-dir "$CANDIDATE_DIR"
python scripts/build_studienbuch.py --verify-pdf --volume all --output-dir "$CANDIDATE_DIR"
```

[Build und Pruefsummen](../ARGESIM_Buchstand.json) | [Historische Druckquellen](gesamtausgabe/druck) | [Archiv der frueheren 17-Kapitel-Ausgabe](studienbuch) | [Kapitelpruefung der frueheren Ausgabe](../ARGESIM_Kapitelpruefung.md)

### Abnahme der Lehrbuchbefunde

Unter [Actions -> Studienbuch](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/actions/workflows/studienbuch.yml) startet **Run workflow** die Pruefung des ausgewaehlten Git-Stands. Die Zusammenfassung nennt fehlgeschlagene Tests. Im Artefakt **ARGESIM-Lehrbuchbefunde** stehen pro ID das Pruefergebnis, der Bezug zur Quelle und, soweit ueber ein eindeutiges PDF-Lesezeichen gefunden, die physische Buchseite. Der Bericht enthaelt den vollstaendigen Commit und die SHA-256 der geprueften PDF.

Die ersten Abnahmetests pruefen die exakte Brent-Toleranz, die PDF-Anlagenschluessel und die Herkunft der Operator-Messdateien. Fuer die Messdateien bindet `source_commit` das Skript an einen Git-Baum und `source_script_sha256` an die verwendeten Skriptbytes. Das Archivregister wird gegen die Git-PDFs einschliesslich ihrer physischen Seitenzahlen geprueft. Die versionierte [Archiv-Soll-Liste](../ARGESIM_Review_Archivpflichten.csv) legt IDs und Status unabhaengig vom Linkregister fest. Fehlende, zusaetzliche oder umgestufte IDs schlagen im strengen Modus fehl. Beabsichtigte Aenderungen muessen in beiden CSV-Dateien ausdruecklich nachvollzogen werden. Die archivierte Einstufung bleibt eine redaktionelle Entscheidung. Fachliche Einzelbelege ohne registrierten Test tragen im Bericht den Pruefstatus `manual`. Der separate Wert `review_status` gibt die Einstufung aus dem Archivregister oder der optionalen Arbeitsliste wieder.

Fuer die Freigabe von `book-v*`-Tags, etwa `book-v11.1`, laeuft dieselbe Pruefung im strengen Modus. Der manuelle Start bietet dafuer die Option `release_check`. Eine automatisierte Veroeffentlichung kann den Workflow ueber `workflow_call` als vorgeschalteten Job fuer denselben Commit nutzen. Bei einem manuellen Release dient der erfolgreiche Lauf fuer den Tag als Freigabenachweis. Die fachliche Abnahme erfolgt anhand der verbleibenden Einzelbelege.

Lokal steht derselbe Pruefbefehl fuer einen Checkout mit den referenzierten Git-Commits zur Verfuegung.

```sh
python -m pip install pypdf==6.21.4
python scripts/pruefe_studienbuch_befunde.py --output /tmp/ARGESIM_Lehrbuchbefunde.json
```

`--strict` liefert bei einem fehlgeschlagenen Abnahmetest Exitcode 1. Der Befundpruefer meldet Zuordnungs- und Infrastrukturfehler mit Exitcode 2; separate Build-Schritte haben eigene Fehlerursachen. Mit `--arbeitsliste PFAD` lassen sich die IDs einer lokalen Arbeitslisten-CSV ergaenzen. Ihre Ausgangsrevision steht separat im Bericht. Seitenzahlen werden fuer die aktuelle PDF und fuer die belegten Archiv-PDFs ermittelt.

## Kompaktfassung zum Nachschlagen

Die folgenden Markdown-Kapitel bilden die fruehere Kurzfassung. Die Gesamtausgabe v9.22 steht oben.

| Kapitel | Leitfrage |
|---|---|
| [1 - Anfangswertproblem und Fehler](01-anfangswertproblem.md) | Wie unterscheiden sich Modellfehler, Einschrittfehler und Fehler am Messzeitpunkt? |
| [2 - Runge-Kutta](02-runge-kutta.md) | Wie liefern vier Steigungen einen Endwert, und wie regelt ein eingebettetes Paar seine Schrittweite? |
| [3 - Steifheit](03-steifheit.md) | Wann bestimmt Stabilitaet den Rechenaufwand, und wie daempfen implizite Methoden? |
| [4 - PDE und Linienmethode](04-pde.md) | Wie werden aus einem Feld gekoppelte Zustaende, und was zeigt die Grundwasseraufgabe C19R? |
| [5 - DAE und Konsistenz](05-dae.md) | Welche Startwerte sind zulaessig, und wie testet man die C21-Diodenschaltung? |
| [6 - DEVS und Geschichte](06-devs.md) | Was geschieht mit einer geplanten Ausgabe, wenn vorher ein Eingang eintrifft? |
| [7 - QSS und Solverwahl](07-qss.md) | Wann helfen lokale Zustandsaenderungen, hoehere Ordnung und implizite Quantisierer? |
| [8 - ARGESIM-Fallstudien](08-argesim.md) | Welche Genauigkeit und Arbeit erreichen die Verfahren bei Kontakten und Schaltern? |
| [9 - Praktikum](09-praktikum.md) | Wie laesst sich ein eigenes Vergleichsergebnis reproduzieren und widerlegen? |
| [10 - Loesungen und Glossar](10-loesungen.md) | Welche Zahlen, Einheiten und Gegenproben sichern die Rechnung ab? |
| [Bibliographie und Quellenverzeichnis](literatur.md) | Welche Arbeiten begruenden die Methode und welche Messdaten tragen den Vergleich? |

Die historischen Fachkapitel sind als separate Quellen zugaenglich. [DEVS und QSS](../QSS_DEVS_HISTORY.md) | [Solverwahl](../SOLVER_SELECTION.md) | [Methodenkatalog](../SOLVER_METHODS.md) | [Acht ARGESIM-Faelle](../SOLVER_COMPARISON.md)

Fuer den historischen Markdown-Satz mit Pandoc, WeasyPrint, lxml und Matplotlib dient `python scripts/build_solver_study.py --revision <Commit-SHA> --output kurzfassung.pdf`.

## Was verbessert die Genauigkeit der Fourier-Operatoren?

Der Zusatzversuch in Kapitel 16 untersucht sechs Zupfpositionen, vier Saitengitter, Zwischenzeiten und veraenderte Kavitaetsparameter. Fuenf Grafiken zeigen die Ortsfehler, Modenzahl, neuronale Korrektur, Uebertragung auf neue Bedingungen und den Vergleich der langen Kavitaetsrechnung mit Literaturprofilen. Die Abschlussfragen der frueheren 17-Kapitel-Ausgabe verweisen auf Rechnung, Beweis, Gegenbeispiel oder die benoetigten realen Messdaten. [Genauigkeitsstudie mit Python-Befehlen](../CP2_NEURAL_OPERATORS.md#genauigkeitsstudie-fuer-saite-und-kavitaet)
