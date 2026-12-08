> ASCII-Lesefassung. Das unveraenderte UTF-8-Original liegt in `original_reviews_utf8.zip`. Die Lesefassung ersetzt keine Originalevidenz; Unicode-Zeichen sind ausgeschrieben.

# ARGESIM Tiefenreview Anhang F: Rechenstand, Qualitaetstore und Literaturstatus

**Reviewdatum:** 7. Dezember 2026. **Arbeitsart:** lesende fachliche Pruefung; keine Aenderung am Repository.

**main:** `8957cd9029ee66ba9d1eb9c313633b455290eff0` * **rev/v12-visual-didactics:** `626456e6f2127167b7db0e244ca22726bf40cd48`.

**Schweregrade:** P1 = vor einer fachlichen Freigabe vorrangig zu korrigierende falsche Funktions- oder Garantieaussage; P2 = relevanter sachlicher, mathematischer, implementierungsbezogener oder reproduktionsbezogener Fehler; P3 = begrenzte Praezisierung, Sprache oder Darstellung. Wiederholungsstellen sind keine zusaetzlichen unabhaengigen Fehler.

**Fixierte Primaerquelle:** [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appF_literatur_und_rechenstand.tex) * [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appF_literatur_und_rechenstand.tex). Sofern nicht gesondert bezeichnet, gelten die Befunde fuer beide untersuchten Staende.

## Ergebnis und Umfang

Anhang F wurde vollstaendig gelesen (145 Zeilen), ebenso [scripts/run_quality_gates.py](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/scripts/run_quality_gates.py) (1.130 Zeilen). Die massgeblichen Quellen sind auf beiden Heads identisch. Zwei wesentliche neue Befunde betreffen die falsche Beschreibung von Gate 6 und eine zu pauschale Hardwareprovenienz. Der FMNO-Publikationsstatus ist zusaetzlich veraltet; dieser Sachverhalt wird unter BIB-10 nur einmal gezaehlt. Zwei weitere Hinweise betreffen Terminologie und Archivgroessen.

Kein Qualitaetsgate, PDF-Gesamtbau, Training oder Langzeitbenchmark wurde ausgefuehrt. Fuer Gate 6 wurde ausschliesslich die bereits gelesene Originalfunktion aus ihrem AST entnommen; `_run_step` wurde durch einen Recorder ersetzt. Der Nachweis zeigt daher zuverlaessig die gewaehlten Kommandos, ohne selbst Forschungsstudien zu starten.

## F-01 * P2 * Gate 6 fuehrt die versprochenen Forschungsstudien nicht aus

**Fundstelle auf main und v12:** [book/canonical/appendices/appF_literatur_und_rechenstand.tex](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appF_literatur_und_rechenstand.tex), Z. 51--59; [scripts/run_quality_gates.py](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/scripts/run_quality_gates.py), Z. 885--943, insbesondere 891--895 und 918--932.

Anhang F beschreibt Gate 6 als Langzeitlauf fuer Vollgitter-QSS3/4, grosse PDES-Netze und erweiterte Operator-Sweeps. Im Harness werden diese drei Gegenstaende lediglich als `deferred_workloads` gelistet. Auch mit `run_extended=True` entsteht nur ein einziger Schritt:

```text
python -m argesim_benchmarks.cli run-suite --profile definition --benchmark C01
```

Dieser Schritt heisst irrefuehrend `cp2_qss_definition_bounded` und besitzt ein Timeout von 300 Sekunden. Die Forschungsgegenstaende bleiben im Rueckgabewert gleichzeitig als "deferred" stehen. Ein erfolgreicher C01-Aufruf kann das Gate auf PASS setzen, ohne eine CP2-QSS-Vollgitterstudie, einen grossen PDES-Lauf oder einen NO-Sweep ausgefuehrt zu haben.

**Nachweis:** Die unveraenderte Originalfunktion wurde auf beiden Heads mit einem Recorder statt `_run_step` aufgerufen. `main/source_audit.json` und `v12/source_audit.json`, Feld `gate6_stub_probe`, enthalten Funktionszeilen, Kommando, Timeout und Ergebnis. Die Recorder-Probe fuehrt kein Kommando aus; sie beweist die Auswahl und die Statusaggregation, nicht einen historischen erfolgreichen C01-Lauf.

**Korrektur:** Entweder die drei konkret budgetierten Treiber implementieren und ihren Einzelstatus aggregieren oder den Abschnitt ehrlich als noch nicht angeschlossenes Forschungsgate bezeichnen. Solange nur C01 ausgefuehrt wird, Name und Beschreibung auf C01-Definitionstest begrenzen; die uebrigen Gegenstaende als `NOT_IMPLEMENTED`/`SKIPPED` ausweisen. Ein PASS darf nicht als Nachweis jener drei Studien verwendet werden.

Der Standardpfad ohne `run_extended` liefert bereits ausdruecklich `SKIPPED_EXTENDED`. Dieser Teil ist korrekt und muss nicht geaendert werden.

## F-02 * P2 * Die pauschale Referenzhardware ist mit den Archivmetadaten nicht vereinbar

**Fundstellen:** Anhang F, Z. 20--24; [labs/cp2_operatoren/results/messung/kavitaet_operatoren.json](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/cp2_operatoren/results/messung/kavitaet_operatoren.json) und `saite_operatoren.json`, jeweils `environment`; [labs/cp2_operatoren/experiments/labor_common.py](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/cp2_operatoren/experiments/labor_common.py), Z. 17--29. Beide Heads.

F behauptet, alle lokalen Laufzeit-, Speicher- und Skalierungsstudien seien auf dem genannten Intel Core i5-3340M mit zwei physischen Kernen und vier logischen CPUs ausgefuehrt worden. Die fuer die gedruckte CP2-Kostentabelle verwendeten Archive melden jedoch:

```json
{
  "python": "3.12.14",
  "torch": "2.15.0+cpu",
  "numpy": "2.3.5",
  "platform": "x86_64",
  "threads": 1,
  "cpu_count": 9,
  "device": "cpu",
  "cuda_available": false
}
```

Die Zaehlung stammt im gelesenen Erzeugercode aus `psutil.cpu_count(logical=True)`. Das passt nicht ohne zusaetzliche Erklaerung zu vier verfuegbaren logischen CPUs. Aus `cpu_count=9` allein laesst sich kein bestimmter tatsaechlicher Prozessor bestimmen; Container, Virtualisierung und die genaue Ressourcenzuteilung sind nicht dokumentiert. Die vorhandene Evidenz rechtfertigt aber die universelle i5-Zuordnung nicht.

**Korrektur:** Die Hardware-/Softwareumgebung pro Messkampagne oder Archiv ausweisen: CPU-Modell, physische/logische Zaehlung, Affinitaet bzw. Containerlimit, RAM, Threadgrenzen, Versionen und Datum. Die i5-Angabe auf die tatsaechlich nachgewiesenen Kampagnen begrenzen. Historische Zeiten nicht anhand einer nachtraeglich angenommenen gemeinsamen Maschine miteinander vergleichbar erklaeren.

Die abweichenden Versionsnummern sind fuer sich kein Fehler: unterschiedliche historische Kampagnen koennen verschiedene Umgebungen verwenden. Sie zeigen jedoch zusaetzlich, warum ein einziges Referenzprofil fuer saemtliche archivierten Tabellen nicht genuegt.

## F-03 * P2, Wiederholungsstelle zu BIB-10 * FMNO ist kein reiner Preprint mehr

**Fundstellen auf beiden Heads:** Anhang F, Z. 83--98, insbesondere 95; [book/canonical/bib_band3.bib](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/bib_band3.bib), Z. 229--239.

Die FMNO-Arbeit wird am Pruefdatum noch als reiner Preprint gefuehrt. Die [APS-Veroeffentlichung](https://journals.aps.org/pre/abstract/10.1103/n1nt-spjp) weist bereits **Physical Review E 114, 025301**, publiziert am **3. August 2026**, DOI `10.1103/n1nt-spjp`, aus. Auch die [ArXiv-Seite](https://arxiv.org/abs/2601.14810) enthaelt die Journalreferenz.

**Korrektur:** In den Block der publizierten Arbeiten verschieben und die Zeitschriftenangabe ergaenzen; ArXiv als zusaetzliche Archivkennung behalten. Die allgemeine Unterscheidung in Z. 83 ist richtig. Eine vorhandene ArXiv-Fassung macht einen Artikel nicht zum reinen Preprint.

Dieselbe Korrektur ist im Bibliografiebericht als BIB-10 dokumentiert und wird in einer Gesamtsumme nicht doppelt gezaehlt. Die schwer abrufbaren November-2026-Preprints HNO und PCMNO werden nicht deshalb als nichtexistent oder falsch klassifiziert.

## F-04 * P3 * "Pinnen" bezeichnet hier keine CPU-Affinitaet

**Fundstelle auf beiden Heads:** Anhang F, Z. 24; Harness `_run_step`, insbesondere Z. 234--240.

Das Setzen von `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` und `MKL_NUM_THREADS` auf 1 beschraenkt Threadzahlen. Es bindet einen Prozess oder Thread nicht an einen bestimmten CPU-Kern. Der Harness ueberschreibt diese drei Variablen tatsaechlich fuer seine Unterprozesse; diese konkrete Durchsetzung ist positiv.

**Korrektur:** "Serielle Baselines begrenzen die jeweiligen Bibliotheksthreads auf eins" schreiben. CPU-Affinitaet separat angeben, falls sie tatsaechlich gesetzt und gemessen wurde. Die Behauptung "ausnahmslos" nur auf ueberpruefte Treiber und Kampagnen beziehen. Die bereits im Band-III-Bericht diskutierten `setdefault`-Aufrufe einzelner anderer Listings sind kein Beweis, dass jede historische Archivmessung falsch lief.

## F-05 * P3 * Archivgroesse an das aktuelle Manifest anpassen

**Fundstelle auf beiden Heads:** Anhang F, Z. 72; [docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json), Feld `size` aller zehn Eintraege.

Die zehn deklarierten ZIP-Groessen ergeben zusammen **252.817.273 Byte = 241,105... MiB = 252,817... MB**. Im Text stehen dagegen ungefaehr 251 MiB beziehungsweise 263 MB. Die beiden gedruckten Einheiten sind untereinander plausibel umgerechnet, beziehen sich aber nicht auf die Summe des jetzigen Manifests.

**Korrektur:** Auf "rund 241 MiB / 253 MB komprimierte ZIP-Daten" aendern oder eindeutig sagen, welche zusaetzliche bzw. andere Datenmenge mit 251 MiB gemeint ist. Der Groessenvergleich liest ausschliesslich das Manifest; die grossen ZIP-Nutzdaten wurden in dieser Teilpruefung weder entpackt noch neu gehasht.

## Positive Kontrollen

| Behauptung / Gegenstand | Pruefung | Ergebnis |
|---|---|---|
| 117 Eintraege im Messregister, Z. 70 | CSV mit Header eingelesen und Datensaetze gezaehlt | Genau 117. |
| 224/456 Erfolge und Hashpraefix, Z. 71 | Vollstaendiger Vergleich mit Archivmatrix C und SHA-256 | Korrekt; Hash beginnt mit `56d65b536115`. |
| Manifestindex | JSON-Eintraege gezaehlt | Deklarierte und tatsaechliche 105 Records passen: 101 Figuren, zwei Datensaetze, zwei Tabellen. Die visuelle/inhaltliche Figurenpruefung steht im Hauptbericht. |
| Historische mLIQSS-Timeouts, Z. 71 | Statusbezeichnungen in C und Quelle | Als historische Archivwerte bezeichnet; keine stillschweigende Umwandlung in Resultate neuer Implementierungen. |
| C18, Z. 73 | Gegen die Kapitel-/Archivprovenienz gelesen | Die fehlenden Original-Rohdateien werden transparent von digitalisierten Vektorkurven unterschieden. Das bibliografische Jahr/Autorenproblem ist separat. |
| Gate 6 ohne Aktivierung | Originalfunktion gelesen | `SKIPPED_EXTENDED` statt vorgetaeuschtem Erfolg. |
| UQNO/CoDANO/Shikhman-Literaturstatus | Primaerquellen aus der Bibliografiepruefung | Finale TMLR-/NeurIPS-Angaben sind nicht durch fruehere ArXiv-Metadaten zu ersetzen. UQNO hat in der finalen Veroeffentlichung vier Autoren einschliesslich David Pitt. |
| Band-II-Bibliografie | Vollstaendiges Lesen von [book/masters/band2_solvertechnik.tex](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/masters/band2_solvertechnik.tex) | Der Master bindet selbst `bib_core,bib_band2` ein und verwendet Anhang F nicht. Der `else`-Zweig in F ist daher kein nachgewiesener Verlust der Band-II-Literatur. |

## Sprache und Reichweite der Zusagen

"Verbindliche Toolchain", "gepruefter BibTeX-Verbund", "verifiziert" und "reproduzierbar" bezeichnen unterschiedliche Nachweise. Ein gueltiger Hash belegt Dateigleichheit; ein syntaktisch konsistenter BibTeX-Verbund belegt keine richtigen Autoren; ein PASS eines begrenzten Gates belegt keine ausgelassenen Forschungsstudien. F sollte pro Aussage den tatsaechlichen Nachweis nennen. Die im Bericht dokumentierten positiven Kontrollen koennen dabei weitgehend bleiben; die pauschalen Universalformulierungen sollten enger werden.

Fuer die Versionsliste ist eine zusaetzliche Spalte "Kampagne / Datum / Manifest" besser als der Eindruck einer einzigen gegenwaertigen Sollumgebung fuer alle Zeiten. Die angegebenen Python-/Torch-Versionen historischer Archive wurden nicht installiert oder durch aktuelle Versionen ersetzt. Aussagen ueber "0 Warnungen" im vollstaendigen Publikationsbau wurden in dieser Teilpruefung nicht neu bestaetigt; ein vollstaendiger Bau wurde ausdruecklich nicht gestartet.

## Evidenz

`audit_sources.py` enthaelt den reproduzierbaren Gate-Recorder sowie Register-, Groessen- und Archivpruefungen. Ergebnisse auf beiden Heads: `main/source_audit.json`, `v12/source_audit.json`; relevante Felder `gate6_stub_probe`, `appendix_f_registers`, `matrix456`, `summary.manifest`. Das gemeinsame Quellmanifest unterscheidet vollstaendig gelesene Dateien, gezielt betrachtete Stellen und reine Daten-/Metadatenauswertung.
