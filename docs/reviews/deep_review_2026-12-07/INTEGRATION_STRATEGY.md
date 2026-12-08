# ARGESIM: verlustfreie Integration der Tiefenreviews nach main

GitHub-Inventur: 2026-12-07, zuletzt um 22:52 UTC (23:52 CET) abgeglichen. Repository: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks.

## Entscheidung

Den bestehenden Branch `work/v12-deep-review-papula-20261207` als gemeinsame Integrationslinie fortfuehren. Er enthaelt die v12-Historie, die zusaetzlichen main-Aenderungen und inzwischen den neuesten PR139-Head. Darauf die fachlichen Korrekturen in nachvollziehbaren Commits abschliessen, einen gemeinsamen publikationsfaehigen Kandidaten pruefen und einen abschliessenden Pull Request nach main stellen. Der Main-Merge erhaelt die Historie durch einen normalen Merge-Commit.

Die alternative Kette PR139 -> v12, danach Korrektur-PRs -> v12 -> main ist moeglich. Im bestehenden Graph liefert sie keinen zusaetzlichen Inhaltsschutz. Wegen der gekoppelten Quellen-/PDF-/Laborpruefung wuerde sie weitere Zwischenstaende mit Publikationsbedarf erzeugen. Die bestehende Integrationslinie vereinigt die relevanten Historien bereits. #132 wird am tatsaechlichen Integrationskandidaten mit unveraenderten fachlichen und visuellen Kriterien abgearbeitet.

## 1. Vollstaendige offene GitHub-Inventur

Bei der Abfrage waren **ein Pull Request und 19 Issues offen**. Gelesen wurden die 19 Issue-Beschreibungen und alle 98 zugehoerigen Kommentare, einschliesslich der 43 Kommentare des aktuellen Boards #114 und der eingebetteten Quellen-Transfermatrix in #123. Dazu kommen Beschreibung, neuer Delta-Commit und die fuenf abgerufenen Diskussionsbeitraege von PR139. Die geschlossene historische Mailbox #107 mit 881 Kommentaren wurde nicht vollstaendig gelesen. Das genaue Lektuere-Scope steht in `ISSUE_READING_COVERAGE.md`.

### Offener Pull Request

| PR | Head / Ziel | Befund | Behandlung |
| --- | --- | --- | --- |
| [#139](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/139) | 4b12ac8dc8e83a3046974bc7456612e2c6bd540f -> rev/v12-visual-didactics | Vier Commits, 23 Dateien. Der neue Commit praezisiert UQNO, Modal-/Hybridvergleich, Punktwolken-Split und Reichweite der Gitteraussagen. | Vollstaendige Historie in die gemeinsame Linie aufgenommen. Erst nach erfolgreicher Integration nach main mit Commit-/PR-Nachweis als superseded abschliessen; vorher offen lassen. |

Die PR-Beschreibung und alte Reviewkommentare beziehen sich teilweise noch auf fruehere Heads. Eine fruehere Freigabe wird nur bei nachgewiesen unveraenderten Abhaengigkeiten weitergefuehrt. Der neue Delta-Commit wurde gelesen; daraus folgt keine vollstaendige wissenschaftliche oder PDF-Abnahme.

### Alle 19 offenen Issues

Live-Labels beim Abruf sind in der Tabelle wiedergegeben. Aeltere Ownernamen in Kommentaren bleiben historische Koordinationsbelege. Die vom Nutzer autorisierte Codex-Uebernahme wurde bereits auf #114 dokumentiert.

| Issue | Auftrag | Live-Status / Owner | Integrationsentscheidung |
| --- | --- | --- | --- |
| [#114](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/114) | [BOARD] Shared AGY <-> LettaHead Cloud Task Board (Option 1) | Index / - | Koordinationsindex beibehalten und aktuelle Integrationslinie verlinken; historische Tabellen nicht als Live-Status lesen. |
| [#119](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/119) | [CFD-VERIFY-01] Klassische Dortmunder/John-2D-Referenzen und section 5.7 abnehmen | claimed / agy | Getrennte klassische CFD-Abnahme; bestehende externe Rechnungen und fehlenden Manifest-/Dateneingang respektieren. |
| [#120](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/120) | [CFD-VERIFY-02] 3D-Referenzen unabhaengig pruefen und verifizierten Stroemungsfilm erstellen | blocked / - | 3D und Film bleiben an die 2D-Abnahme gebunden; kein Bestandteil der Buchkorrektur-Freigabe. |
| [#121](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/121) | [CFD-VERIFY-03] Solver und Tooling optimieren, neu verifizieren und eigenen Solver abnehmen | blocked / - | Solveroptimierung bleibt an #119/#120 gebunden; keine automatische Erledigung durch Textkorrekturen. |
| [#123](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/123) | [DIDACTIC-EPIC] v12 - Gesamtbuch: leichter Zugang, Bildatlas, Lesbarkeit und mathematischer Pseudocode | Epic / - | Fuehrendes Epic fuer den integrierten Buchstand; alle 34 Kapitel und Anhaenge behalten ihre Abnahmekriterien. |
| [#124](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/124) | [CLOUD-TASK-09] Didaktik v12: Band I - mathematische und physikalische Intuition | claimed / codex | Band I abschnittsweise fertigstellen; bestehende v12-Einstiege und bereits gepruefte Pendel-/Energiearbeit erhalten. |
| [#125](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/125) | [CLOUD-TASK-10] Didaktik v12: Band II - visuelle Solvertechnik und Algorithmen | claimed / codex | Neue lokale Korrekturen mit dem noch nicht eingecheckten alten 12-Kapitel-Paket und dessen 23 Befunden abgleichen; Anhang E/Captions mitziehen. |
| [#126](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/126) | [CLOUD-TASK-11] Didaktik v12: Band III - visuelle Benchmark- und Anwendungsdidaktik | claimed / codex | Band III ausser ch30; Aussagen, Runtime, Beispiele, Aufgaben und Loesungen gemeinsam korrigieren. |
| [#127](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/127) | [CLOUD-TASK-12] Didaktik v12: Neural-Operator-Bildatlas - 20 Architekturdiagramme | claimed / codex | Exakte 49 Dateien des Atlas v1, einschliesslich `book/canonical/band3/ch30_neural_operators.tex`, und den separaten Pipeline-Nachtrag sichern; 17 Quellen-PASS ersetzen weder Integration noch Layoutabnahme. |
| [#128](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/128) | [CLOUD-TASK-13] Didaktik v12: Buchweite Pseudocode- und Notationsrevision | claimed / codex | Vorhandenes Listinginventar weiterverwenden; mathematische Algorithmen, API-Beispiele und ausfuehrbare Labore getrennt behandeln. |
| [#129](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/129) | [CFD-VERIFY-01-R] Unabhaengiger Quellen- und Abnahmecheck fuer klassische 2D | in-review / letta | Gelieferten CFD-Quellenbericht erhalten; seine Abnahme ist keine produktive Solver- oder Feldabnahme. |
| [#131](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/131) | [CLOUD-TASK-14] Didaktik v12: Quellen-Transfermatrix und reproduzierbare Lehrgrafiken | claimed / codex | 69-Seiten-Teilmatrix erhalten; zwei fehlende Originale sowie Abbildungs-/Rechte-/Datenbelege bleiben explizit offen. |
| [#132](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/132) | [CLOUD-TASK-15] Didaktik v12: Unabhaengige Abnahme Mathematik, Lesbarkeit und PDF | blocked / letta | Fachliche Vorpruefung am integrierten Kandidaten, unabhaengige PDF-Pruefung nach echtem Bau; genau diesen Source-/Ausgabestand binden. |
| [#133](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/133) | [CLOUD-TASK-16] Deep Research Writing Style - evidence-based textbook editorial standard | claimed / codex | Vorhandenen Guide und neun Dateien des Reviewpakets sichern; mit dem Papula-orientierten Redaktionsstandard abgleichen. |
| [#134](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/134) | [CLOUD-TASK-18] ARGESIM-Katalog - Originaldefinitionen und vier didaktische Piloten | claimed / codex | Vier Pilotpakete samt v2-Korrekturen sichern und in B/E/F integrieren; 0/4 Pilotabnahmen nicht als erledigt ausweisen. |
| [#135](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/135) | [CLOUD-TASK-19] FV-LBM-Schnittstelle - erhaltende Kopplung und kinetische Korrektur | claimed / letta | FV-LBM-Studienbranch separat erhalten und als Forschungsentwurf beurteilen; keine Bedingung fuer die Tiefenreview-Korrekturen. |
| [#136](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/136) | [CLOUD-TASK-20] Vom Modell zum Mikrocontroller - gemeinsames Mess- und Rechenbudget | claimed / letta | Mess-/Rechenbudget-Entwurf separat erhalten; keine Hardware-/Timing-/WCET-Ergebnisse aus der Theorie ableiten. |
| [#137](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/137) | [CLOUD-TASK-21] Rechenbudget-Regler - kausale Auswahl von Gitter, Zeitschritt und Loeser | claimed / letta | Interventions-/Rechenbudget-Entwurf separat erhalten; keine neue CFD-Studie fuer die Buchintegration. |
| [#138](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/138) | [CLOUD-TASK-17] v12 shared figure registry - single integration owner | claimed / codex | Ein Writer fuer die drei gemeinsamen Register; erst nach bytegenauem Eingang der aktuellen Assets und Kapitelanker integrieren. |

Keines dieser 19 Issues wird allein wegen einer gelieferten Datei oder einer Anzahl bestandener Teilpruefungen geschlossen. Insbesondere bleiben 17/17 Atlas-Quellenkorrekturen ein begrenzter Meilenstein und 0/4 Katalog-Pilotabnahmen ein offener Gesamtstatus. Fuer Anhaenge A-F und Bibliografie wird die bestehende Paketmatrix unter #123 explizit weitergefuehrt; #134 deckt den Katalog ab, nicht automatisch alle Anhangthemen.

## 2. Nachgewiesene Git-Basis

| Quelle | Pin | Bedeutung |
| --- | --- | --- |
| main | 8957cd9029ee66ba9d1eb9c313633b455290eff0 | Enthaelt die drei main-eigenen Commits gegenueber v12, darunter PR130. |
| v12 | 626456e6f2127167b7db0e244ca22726bf40cd48 | Sechs Commits gegenueber dem gemeinsamen Ausgangspunkt; didaktische Grundarbeit. |
| PR139 aktuell | 4b12ac8dc8e83a3046974bc7456612e2c6bd540f | Direkter Nachfolger des zuvor integrierten d9ef754. |
| Erster Basis-Merge | 67c9397f526dc2e12a68691bd583a0c5080a5d88 | Direkte Eltern d9ef754 und main8957cd9. |
| Vollstaendiger Reviewimport | 50d9e12d25fcd8be3afcb89bf57ff426d0d03628 | 21 Dateien: elf Originale im ZIP, elf Lesefassungen, verlustfreie JSON-Matrix, CSV, Paketplan, Hashes und Standard. |
| Aktualisierte gemeinsame Basis | e88d78db953b6a051e978f566351be7c33196d3e | Enthaelt main, v12, aktuellen PR139 und den Reviewimport. |

`main` und `v12` waren divergiert: drei Commits nur auf main, sechs nur auf v12. Deshalb wird keine Seite durch den Dateisnapshot der anderen ersetzt. Der aktuelle Integrationsbaum hat SHA `ee5a3a7e8b330677a5e8dee5dfcbc1105b6fa290`. Die drei Vorfahrenpruefungen fuer main, v12 und PR139 bestanden auch am tatsaechlich verwendeten Commit e88d78d.

Vor diesem Merge wurden die 30 lokal geaenderten Dateien und drei neuen Testdateien gesichert. Alle 33 Dateiinhalte sind anschliessend SHA-256-identisch geblieben. Diese lokalen fachlichen Aenderungen sind noch nicht Bestandteil der veroeffentlichten gemeinsamen Basis. Der Nachweis betrifft Erhalt und Herkunft; er ist keine Abnahme der fachlichen Aenderungen.

Die Pins, Vorfahrenpruefungen und einzelnen Datei-Hashes stehen in [integration_preservation_receipt.json](integration_preservation_receipt.json). Die lokale Sicherung traegt SHA-256 8f8ee97a7048594ed2d463bd6a4eb1cfe265c3fa5dba3e3cbc5f768c7af1b88d; das Sicherungsarchiv selbst ist kein publizierter Quellcommit.

## 3. Bereits geleistete Arbeit ausserhalb der sichtbaren Commits sichern

Ein Issue-Kommentar kann eine Lieferung belegen, ohne deren Dateien in Git zu enthalten. Fuer jedes solche Paket braucht die Uebernahme die lesbaren Dateien, ihren Basiscommit, die Hashliste, den letzten Reviewstand und die neueren Korrekturen. Die alten Fassungen bleiben als nachvollziehbarer Eingang erhalten. Erst danach werden Ueberschneidungen mit unseren Korrekturen abschnittsweise zusammengefuehrt.

| Paket | Bereits gemeldeter Stand | Fuer verlustfreie Uebernahme erforderlich |
| --- | --- | --- |
| [Grundlagen-/Transformationsmanuskript in #123](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/123#issuecomment-7476524567) | Zusaetzliche Entwuerfe zu Lipschitz, Zustandsraum/Polen, Fourier/Laplace/Z, PDE-Typen und optionaler Cauchy-Vertiefung samt Diagrammen; laut Kommentar noch nicht im Buchbranch. | Exaktes Manuskript und Generatoren sichern, bestehende Kapitelstruktur und vorhandene Herleitungen erhalten, neue Teile fachlich abgleichen. |
| [Band-II-Kandidat #125](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/125#issuecomment-7479524720) | Zwoelf Kapitel, 164 von 226 Ankern inhaltlich geprueft; 50 PASS, 23 FAIL, 17 NOT VERIFIED; danach Korrekturen in separaten Arbeitsstaenden. | Letzten Kandidaten und Korrekturen zusammen mit deren Reviewnachweisen einlesen; kein Ueberschreiben durch eine aeltere komplette Kapiteldatei. |
| [Atlas v1 #127](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/127#issuecomment-7477792101) | 49 lokale Dateien, 20 SVG/PDF-Paare, 17/17 begrenzte Quellenkorrekturen bestanden, dort nicht committed. Separater spaeterer Pipeline-Overlay. | Genau v1 und den passenden Overlay sichern. Intake acb7b68c8a222ad453d07ab235634e3f46813b9dd89672d5e894e843b52cfb50; nicht v0 verwenden. Registry und Seitenlayout danach pruefen. |
| [Schreibstandard #133](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/133#issuecomment-7479061304) | Neun-Dateien-Reviewpaket; sechs Rubrikdeltas bestanden, sieben von zehn Beispielaspekten bestanden; offene Teilbefunde. | Bundle 287ec9301be46def59940036be694dfce6b6a05b8266ea12d024526f22563c36 einlesen und mit EDITORIAL_GUIDE.md abgleichen; private Stilproben nicht veroeffentlichen. |
| [Katalogpiloten #134](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/134#issuecomment-7484162550) | Vier Pilotentwuerfe; drei v2-Draftkorrekturen bestaetigt, sechs Bestandsbefunde und sieben Nachweise offen; 0/4 Pilotabnahmen. | Letztes Paket ceb589a7f96610ddc14b4b6bd9c20ceb0f518bc8b61e02fa806b569c2f6aec14 samt Originalaufgaben und Reviewbezug in B/E/F uebernehmen. |
| [Quellenmatrix #131](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/131#issuecomment-7474567767) | Zwei von vier Originalen, 69 physische Seiten, 59 Platzierungskandidaten und zehn ausdrueckliche Nicht-Uebernahmen. | Teilmatrix erhalten; fehlende Originale und konkrete Bildherkunft weiter offen fuehren. Seitenindex ist keine Bildfreigabe. |

Die sichtbaren Git-Commits sind bereits gesichert. Fuer die genannten nicht eingecheckten Pakete ist der Dateiabgleich noch offen; ein garantiert vollstaendiger Erhalt ihres Inhalts wird deshalb noch nicht behauptet.

## 4. Die uebrigen Branches

| Branch | Aktueller Pin | Noch eigene Arbeit gegen main | Entscheidung |
| --- | --- | --- | --- |
| docs/no-textbook-introduction-20261207 | 210e40738a1870a56be05015390873e9ff749bf7 | Zwei Commits, elf Dateien unter docs/studies. | Recherche und Einfuehrungsentwurf sichern und gezielt in die NO-Didaktik einarbeiten. Ein Merge dieser Dokumente allein aendert das Buch nicht. Alte integration.patch nicht blind anwenden. |
| docs/research-agenda-simulation-20261207 | 1a27c6fed6c38585e8f385cce5a816ff08b07a44 | Ein Commit, ein Dokument. | Forschungsagenda getrennt erhalten; Hypothesen nicht zu Buchergebnissen machen. |
| study/135-fv-lbm-contract | 5b465983de8736d167d3a2687223878100f41ad5 | Acht Commits, acht Dateien unter docs/studies. | Eigenstaendiger Forschungs-/Schnittstellenreview; keine Verlustgefahr durch Zurueckstellen, solange Branch erhalten bleibt. |
| experiment/cp2-fno-ab-accuracy | 71b2f7bfbd3515bc127e42f12f851fa30a7f296f | Fuenf eigene Commits, 328 main-Commits fehlen. Vier Experiment-/Workflow-/Test-/Dokumentationspfade. | Separat vergleichen und relevante Resultate gezielt sichern. Kein pauschaler Merge des alten Entwicklungsstands in die Buchkorrekturen. |
| chore/v11-1-truth-sync-and-cleanup | 84b7d365aae86c6001969629cf4221edd616434d | Keine eigenen Commits mehr; ein Commit hinter main. | Inhalt ist ueber PR130 integriert. Branch vorerst behalten. |

## 5. Befundmatrix und Redaktionsarbeit

Elf Tiefenreviews enthalten 165 nummerierte, quellenqualifizierte Befundgruppen und neun zusaetzliche Empfehlungen. Aufteilung: Band I 16, Band II 33, Band III 48, Anhaenge A-F 39, Bibliografie 12, Abbildungen/Captions 17. Mehrere Befunde koennen dieselbe Ursache beschreiben. Die 20 bestehenden Arbeitspakete verbinden solche Ursachen, erhalten aber jede Original-ID und Begruendung.

Jeder Befund wird am aktuellen integrierten Stand erneut beurteilt. Statusfolge: PENDING_REVALIDATION -> CONFIRMED_OPEN -> IMPLEMENTED_NEEDS_REVIEW -> VERIFIED_FIXED. ALREADY_FIXED oder NOT_APPLICABLE brauchen ebenfalls einen konkreten Nachweis. Historische PASS-Ergebnisse gelten nur fuer ihre beschriebenen Dateien und Bedingungen.

Eine Korrektur wird als zusammenhaengende Lehreinheit umgesetzt: Kapitelabschnitt, Voraussetzungen, Beispielrechnung, mathematischer Algorithmus, Python/C++-Implementierung, Aufgabe, Musterloesung und Caption. Die offene Verbindung zu einer Musterloesung oder Abbildung verhindert eine vollstaendige Erledigung auch dann, wenn ein Runtime-Test bereits besteht.

Papula-orientierte Ingenieurdidaktik bedeutet hier: konkrete technische Frage, Groessen/Einheiten vor Verwendung, geeignete erklaerende Abbildung, vollstaendige Herleitung mit Zwischenschritten, durchgerechnetes Beispiel, klares Verfahren mit Abbruch-/Fehlerfaellen und kommentierte Aufgaben. Schwierige Stellen erhalten mehr Raum. Die bestehende Kapitelstruktur bleibt erhalten; ein neuer Einstieg ersetzt keine abschnittsweise Ueberarbeitung. Aufgaben werden als Uebung oder Vertiefung eingeordnet.

Bei Neural Operators besonders pruefen: Funktionenraumabbildung versus diskrete Implementierung; Abtastung/Rekonstruktion; physikalische Randbedingungen; publizierte Architektur versus lokaler Prototyp; Schichtentiefe versus Zeitrollout; getrennte Trainings-/Validierungs-/Test-/Kalibrierdaten; empirische Genauigkeit versus theoretische Zusage; volle Kosten und Fallback-Vertrag. Die bereits in PR139 korrigierten Einschraenkungen bleiben erhalten.

## 6. Tatsaechlicher CI-Stand am aktuellen PR139-Head

[reference-suite](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/actions/runs/47909971481) und [Studienbuch](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/actions/runs/47909971488) wurden am Head 4b12ac8 wirklich ausgefuehrt. **Ein Check erfolgreich (operators), fuenf fehlgeschlagen (book sowie Python 3.10, 3.11, 3.12 und 3.13).** Die Logs aller vier Python-Jobs wurden gelesen: jeweils 845 Tests, ein Fehler und ein fehlgeschlagener Test; Skipzahlen unterscheiden sich zwischen Umgebungen. Das sind die PR139-Tests, keine Abnahme unserer noch lokalen Runtime-Aenderungen.

Die zwei wiederkehrenden Ursachen sind:

1. `test_published_textbook_and_lab_match_their_inputs` / `build_studienbuch.py --check`: Quellen, PDF- und Laborpakete sind noch nicht gemeinsam aktualisiert. Der book-Job stoppt bereits an diesem Vorabcheck; daraus folgt keine Aussage ueber einen ausgefuehrten LaTeX-Bau.
2. `test_w08_tex_regression_guards`: erwartet `firstnumber=26` in III.5. v12 hat das alte nummerierte Listing durch mathematische `algorithmus`-Bloecke ersetzt. Der Test muss die beabsichtigte neue Struktur, Labels und Reihenfolge pruefen. Den Test nicht deaktivieren und keine tote Zeichenfolge nur fuer einen gruenen Lauf einfuegen.

Die alten startup_failure-Laeufe bei d9ef754 sind historische Befunde. Sie duerfen nicht als aktueller CI-Status ausgegeben werden.

Die vorhandenen vier Buch-PDFs, zwei Rechenlabor-ZIPs, Laborquellen.zip und ARGESIM_Buchstand.json sind in den verglichenen Ausgangsstaenden unveraendert; das Manifest nennt v11.1. Der Quellenhash umfasst Buchquellen, Figuren, Labore und Runtimepakete. Eine alleinige Aktualisierung gespeicherter Hashes waere kein gueltiger Publikationsnachweis.

## 7. Umsetzung in nachvollziehbaren Schritten

1. **Eingang und gemeinsame Basis sichern:** erledigt fuer die sichtbaren Git-Staende und alle elf Tiefenreviews; neuer PR139-Head enthalten, 33 lokale Arbeitsdateien bytegleich erhalten.
2. **Noch nicht eingecheckte Pakete uebernehmen:** exakte Dateipakete aus Abschnitt 3 beschaffen und ihre Basis/Hashes/Reviews zuordnen. Inhaltliche Ueberschneidungen mit den aktuellen Korrekturen einzeln entscheiden.
3. **Fachliche Korrekturen abschliessen:** Runtime, Band I, Band II, Band III sowie Anhaenge/Bibliografie in verstaendlichen Commitgruppen; vorhandene Aufgaben, Herleitungen und negative Resultate erhalten. Die bekannten Heun-Rundungs- und Anschlussfehler vor Freigabe beheben.
4. **Abbildungen und Quellen synchronisieren:** Generator, Daten, SVG/PDF, Caption, Kapitelanker und Register als zusammengehoerige Version pruefen. Bibliografische Identitaet und tatsaechliche Zitataussage abgleichen.
5. **Unabhaengige fachliche Vorabnahme:** Der Pruefer ist nicht Autor der geprueften Aenderung. Maximal zwei aktive Agenten insgesamt; abgegrenzte Schreibbereiche und genau ein Git-/Register-Integrator.
6. **Eine gemeinsame Ausgabe bauen:** nach Quellabnahme den vollstaendigen Kandidaten mit vier PDFs, beiden Rechenlaborpaketen, Laborquellen und Manifest erzeugen. Keine neue CFD- oder Trainingskampagne aus dieser Redaktion ableiten.
7. **PDF- und Publikationsabnahme:** alle geaenderten Seiten, Referenzen, Umbrueche, Abbildungen, Legenden und Lesbarkeit pruefen; Nachweise an Source-SHA und Ausgabe-Hashes binden. Neue Aenderungen danach bedingen gezielte erneute Abnahme.
8. **Abschliessender Main-PR und Merge:** integrierte Commitliste, Befundstatus, Ausgaben und echte CI-Ergebnisse bereitstellen; Head und Basis unmittelbar vor Merge erneut lesen. Die bereits erteilte Nutzerfreigabe deckt die anschliessende Ausfuehrung ab.
9. **Aufraeumen anhand von Nachweisen:** PR139 nach erfolgter Uebernahme als superseded mit Verweis auf den Main-PR schliessen. Issues nur bei erfuelltem Auftrag schliessen; teilweise erledigte Meilensteine in offenen Issues festhalten. Branches erhalten.

## 8. Nachweis, dass vorhandene Arbeit erhalten bleibt

Vor dem Main-Merge muessen die dann aktuellen main-, v12- und PR139-Heads Vorfahren des Kandidaten sein:

```text
git merge-base --is-ancestor <aktueller-main-sha> <kandidat>
git merge-base --is-ancestor <aktueller-v12-sha> <kandidat>
git merge-base --is-ancestor <aktueller-pr139-head> <kandidat>
```

Diese Git-Pruefungen belegen die Historie. Zusaetzlich werden unveraenderte Dateien bytegleich abgeglichen und geaenderte Abschnitte einer begruendeten Befundkorrektur zugeordnet. Die frueher uncommitteten Pakete brauchen eigene Uebernahmenachweise; ihre Existenz in einem Kommentar reicht nicht. Historische Messdaten und Archive behalten ihren Herkunfts- und Versionsbezug. Der finale Quellen-/Ausgabestand muss konsistent sein. Laeuft ein Eingang inzwischen weiter, wird sein Delta vor der Freigabe neu integriert und die betroffene Abnahme aktualisiert.

## 9. Aktueller Umsetzungsstand und Grenzen

- Runtime: vor dem kurzzeitigen Umgebungsausfall tatsaechlich 66 Tests mit 34 darin enthaltenen Subtests, 0 Skips, inklusive CPU-Torch ausgefuehrt. Autorenpruefung; Aenderungen und neue Tests noch lokal.
- Band II: zwoelf Kapitel und Einleitung bearbeitet, alle 33 Befund-IDs zugeordnet; drei schon am Basisstand behoben, 30 im Text/Runtime bearbeitet. 17 Tests mit 35 enthaltenen Subtests, 0 Skips; 13 Pythonlistings aus den LaTeX-Quellen und zwei C++-Fragmente ausgefuehrt. Anhang-E-/Caption-Abgleich und unabhaengige Kapitelabnahme offen.
- Band I: erste Korrekturen in I.3/I.4/I.5/I.7. Die unabhaengige Heun-Gegenprobe bei t0=1e16, tend=t0+8, Schrittvorschlag3 und y'=1 ergab6 statt8: Zeitfortschritt und Zustandsupdate muessen konsistent gemacht werden. Das ist ein konkreter offener Befund.
- Band III, Anhaenge A-F, Bibliografie und Abbildungen: vollstaendige Tiefenreviews und Paketzuordnung vorhanden; die komplette neue Umsetzung/Abnahme ist noch nicht abgeschlossen.
- Die Umgebung ist wieder erreichbar; der lokale Arbeitsstand und die Receipts sind erhalten. Die vollstaendige Gesamtintegration nach main ist noch nicht erfolgt.
