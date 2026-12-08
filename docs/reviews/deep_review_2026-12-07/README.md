# ARGESIM v12: Tiefenreviews und Umsetzung

Der [Umsetzungsplan](UMSETZUNGSPLAN.md) fuehrt durch die drei Sichtungsrunden. Der [Abgleich der Gesamtberichte](BANDUEBERGREIFENDER_ABGLEICH.md) erklaert, welche Aussagen heute gelten. Fuer die 165 nummerierten Einzelbefunde und neun zusaetzlichen Empfehlungen enthaelt der [Bearbeitungsstand](implementation_status.json) konkrete Quellstellen und Gegenproben. Die formale unabhaengige Abnahme laeuft ueber Issue 132.

## Ausgangslage am 7. Dezember

Christian hat am 7. Dezember 2026 die eigenstaendige Umsetzung, Issue-Claims,
Commits, Pull Requests und anschliessende Integration nach main beauftragt.
Der vorherige Planungsstand bleibt als nachvollziehbarer Eingang erhalten.

Arbeitsbranch: `work/v12-deep-review-papula-20261207`.
Die gemeinsame Basis `e88d78db953b6a051e978f566351be7c33196d3e` enthaelt
PR #139 bei `4b12ac8dc8e83a3046974bc7456612e2c6bd540f`, v12 bei
`626456e6f2127167b7db0e244ca22726bf40cd48` und main bei
`8957cd9029ee66ba9d1eb9c313633b455290eff0`. Der urspruengliche PR139-Pin
`d9ef754ecd5af0ec189b7e0f09934f6840db64f1` bleibt als historischer Eingang
nachvollziehbar. Die Integration nach main erfolgte in PR #140. PR #141 und #142 ergaenzten die neu gebauten Ausgaben und die ersten Band-I-Korrekturen.

## Fortschritt auf main

- [Bandweise Umsetzung und Quellenabgleich](UMSETZUNGSPLAN.md) mit den beiden Gesamtberichten und dem Katalog der ARGESIM-Dateien.

- [Band I: To-do-Liste zum Tiefenreview](BAND_I_TODO.md) mit Abgleich nach #140, ausgefuehrten Gegenproben und offenen Abnahmekriterien.

## Aktuelle Integrationsentscheidung

- [INTEGRATION_STRATEGY.md](INTEGRATION_STRATEGY.md): alle 19 offenen Issues,
  PR139, neun Branches, noch nicht eingecheckte Lieferpakete und Reihenfolge
  bis zur gemeinsamen Quellen-/PDF-/Laborabnahme.
- [ISSUE_READING_COVERAGE.md](ISSUE_READING_COVERAGE.md): tatsaechlich gelesene
  Beschreibungen, Diskussionen und Tiefenreviews sowie ausdrueckliche Grenzen.
- [github_inventory.json](github_inventory.json): maschinenlesbarer
  GitHub-Snapshot mit Source-Pins, Status und aktuellen PR139-CI-Ergebnissen.
- [integration_preservation_receipt.json](integration_preservation_receipt.json):
  Vorfahrenpruefungen und SHA-256-Nachweis fuer alle 33 erhaltenen Arbeitsdateien.

Die Integrationsstrategie ist fuer die weiteren Schritte massgeblich.

## Vollstaendiger Eingang

| Reviewquelle | Nummerierte Befundgruppen |
|---|---:|
| Band I | 16 |
| Band II | 33 |
| Band III | 48 |
| Anhaenge A-F | 39 |
| Bibliografie | 12 |
| Abbildungen und Bildunterschriften | 17 |
| Gesamt | 165 |

Neun unnummerierte Empfehlungen sind zusaetzlich gekennzeichnet. Die 165
Gruppen sind historische Feststellungen mit teilweise gemeinsamen Ursachen,
keine Behauptung von 165 unabhaengigen, weiterhin offenen Fehlern.

- `original_reviews_utf8.zip` enthaelt alle elf unveraenderten Originalberichte.
- `reports/` enthaelt ASCII-Lesefassungen entsprechend der Repositorykonvention.
  Umlaute und mathematische Unicode-Zeichen sind dort ausgeschrieben. Fuer
  unveraenderte Formulierung, Typografie und Formeln ist das Original massgeblich.
- `report_source_manifest.json` bindet Originale und Lesefassungen an SHA-256.
- `review_backlog.json` enthaelt alle Originalbegruendungen verlustfrei als
  JSON-Zeichenketten, Quellen, Prioritaeten und Paketzuordnungen.
- `review_backlog.csv` bietet eine kompakte ASCII-Lesefassung der Matrix.
- `WORK_PACKAGES.md` und `work_packages.json` enthalten die 20 Checklisten.
  Die Pakete werden vorhandenen Issues zugeordnet und erzeugen keine 20
  zusaetzlichen Top-Level-Issues.
- `inventory_validation.json` dokumentiert die vollstaendige Erfassung.
- `EDITORIAL_GUIDE.md` legt die gewuenschte Erklaertiefe fest.
- `implementation_status.json` fuehrt den aktuellen Umsetzungs- und Pruefstand.

Die quellenqualifizierten IDs bleiben stabil: `BandI:D01` und `AppD:D-01`
sind verschiedene Befunde. Die F01-F13 von PR #139 bilden ebenfalls einen
eigenen Namensraum. Ein gleicher Zahlenbestandteil bedeutet keine Erledigung.

## Umsetzung und Abnahme

Jede Befundgruppe wird zuerst am integrierten Stand abgeglichen. Der Status
unterscheidet `PENDING_REVALIDATION`, `CONFIRMED_OPEN`,
`IMPLEMENTED_NEEDS_REVIEW`, `VERIFIED_FIXED`, `ALREADY_FIXED` und
`NOT_APPLICABLE`. Die beiden letzten Urteile benoetigen ebenfalls einen
konkreten Quell- oder Pruefnachweis. Fehlende Voraussetzungen werden als
Einschraenkung dokumentiert; ein nicht ausgefuehrter Test wird nicht als PASS
gefuehrt. Korrekte Rechnung, angemessene Aussage und verstaendliche Erklaerung
sind getrennte Abnahmekriterien.

Fuehrend bleiben #123 und die Buchauftraege #124-128, #131, #133, #134 und
#138. Die unabhaengige Abnahme #132 bleibt eigenstaendig. CFD #119-121/#129
und die Forschungsauftraege #135-137 werden durch diese Buchintegration
nicht als ausgefuehrt oder abgeschlossen erklaert.

Kapitel, Aufgabenstellung, Musterloesung, Glossar, Algorithmus, Code und
zugehoerige Caption werden als zusammenhaengende Lehreinheit korrigiert.
Ein gezieltes Gegenbeispiel prueft einen geaenderten numerischen Vertrag;
eine Textkorrektur erfordert keine neue Trainings- oder CFD-Kampagne.
Die beiden Agenten arbeiten mit getrennten Dateibereichen und pruefen
jeweils die Aenderungen des anderen. Gemeinsame Dateien und Git-Integration
haben einen einzigen Writer.

## Historischer CI-Ausgangspunkt

Am PR-Head `d9ef754` endeten die Workflows
[Studienbuch](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/actions/runs/47899997854)
und [reference-suite](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/actions/runs/47899993282)
mit `startup_failure`. Das ist kein erfolgreicher Testlauf. Die Ursache ist
aus diesem Status allein nicht abgeleitet. Neuer Quellstand, gezielte Tests,
PDF-Bau und visuelle Pruefung erhalten jeweils eigene Nachweise.

Am neueren PR139-Head `4b12ac8` wurden die Workflows ausgefuehrt: operators
bestand; book und die vier Python-Jobs scheiterten an der noch ausstehenden
gemeinsamen Publikation beziehungsweise dem veralteten W08-Listingtest.
Die konkreten Logs und Korrekturen sind in der Integrationsstrategie verlinkt.
Der Archivimport ist keine fachliche oder PDF-Abnahme. Vor dem abschliessenden
Main-Merge muss ein konsistenter gemeinsamer Quellen-/Ausgabestand gebaut und
geprueft werden; vorhandene historische Ausgaben behalten bis dahin ihren
eigenen Quell- und Nachweisstand.
