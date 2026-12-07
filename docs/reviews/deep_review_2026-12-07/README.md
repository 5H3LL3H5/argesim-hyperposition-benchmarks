# ARGESIM v12: Tiefenreviews und Umsetzung

Christian hat am 7. Dezember 2026 die eigenstaendige Umsetzung, Issue-Claims,
Commits, Pull Requests und anschliessende Integration nach main beauftragt.
Der vorherige Planungsstand bleibt als nachvollziehbarer Eingang erhalten.

Arbeitsbranch: `work/v12-deep-review-papula-20261207`.
Ausgangspunkte sind PR #139 bei `d9ef754ecd5af0ec189b7e0f09934f6840db64f1`,
v12 bei `626456e6f2127167b7db0e244ca22726bf40cd48` und main bei
`8957cd9029ee66ba9d1eb9c313633b455290eff0`. Die bisher auf main vorhandenen
Aenderungen werden in den gemeinsamen Arbeitsstand uebernommen.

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

## Belegter CI-Ausgangspunkt

Am PR-Head `d9ef754` endeten die Workflows
[Studienbuch](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/actions/runs/47899997854)
und [reference-suite](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/actions/runs/47899993282)
mit `startup_failure`. Das ist kein erfolgreicher Testlauf. Die Ursache ist
aus diesem Status allein nicht abgeleitet. Neuer Quellstand, gezielte Tests,
PDF-Bau und visuelle Pruefung erhalten jeweils eigene Nachweise.

Eine Integration in main wird nicht mit einer vollstaendig abgenommenen
neuen PDF-Ausgabe gleichgesetzt. Bestehende eingefrorene Artefakte behalten
ihren eigenen Quell- und Nachweisstand, bis eine neue Ausgabe gebaut und
geprueft worden ist.
