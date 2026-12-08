# ARGESIM PR #141 — unabhängiger Release-Regressionstest und Härtungspatch

**Datum:** 8. Dezember 2026. **Letzter GitHub-Abgleich:** 04:44 Uhr MEZ.

## 1. Entscheidung

**AGYs Reparatur der verlorenen 82 Core-ZIP-Einträge ist bestätigt. Die Versionsbindung an v12 ist weiterhin nicht erfüllt.** Das ursprüngliche Fehlermuster bleibt im produktiven Builder möglich, weil der Git-lose Veröffentlichungsfallback und die bloße Manifestkonsistenzprüfung nicht durch PR #141 beseitigt wurden.

Der beigefügte, noch nicht angewendete Patch ergänzt eine unabhängige Inhalts- und Provenienzprüfung, beendet die Veröffentlichung ohne Git mit einem Fehler und bindet die CI-Prüfung an eine ausdrücklich vorgegebene Release-Version. Die Tests manipulieren Archive und berechnen anschließend deren äußere Prüfsumme neu. Ein bloßer Hashabgleich kann die Testfälle deshalb nicht bestehen.

**Validierung des gelieferten Pakets:** 40 Testmethoden, 182 Untertests, insgesamt 202 ausgewertete Szenarien; keine Fehler, Fehlschläge oder übersprungenen Tests. Laufzeit des abschließenden Laufs: 20,907 Sekunden, Python 3.12.16. Syntax zusätzlich gegen Python 3.10 geparst. Git-Patchprüfung, Anwendung in einem isolierten Dateibaum, Bytegleichheit aller angewendeten Dateien und YAML-Parsing bestanden.

Es wurden keine bestehenden Repository-Dateien geändert, keine Commits oder Remote-Nachrichten erstellt, keine parallelen Agenten eingesetzt und keine vollständigen PDF-Neubauten oder numerischen Benchmarkläufe gestartet.

## 2. Unveränderliche Bezugspunkte

| Bezug | Commit / Nachweis |
|---|---|
| Ursprünglicher Codex-Befund | `6bf268ce7f4550a1c26b92fb47bfa2d659e92e5c`, Review am 08.12.2026 um 02:14:53 MEZ |
| Abschließender Head von PR #141 | `319cd82e18bccb0623b639134c3dab2965500c55` |
| Merge von PR #141 | `2700934d188b9ade2d4c52959dc30469d578bcf5`, 08.12.2026 um 03:12:33 MEZ |
| Überprüfter aktueller Main | `15fe5e722f65751347fce7f013145a92a044118c`, enthält die zusätzlichen Band-I-Arbeiten bis PR #144 |
| Builder-Blob an Fehlerstand, repariertem PR-Head und Main | `4a29189ff7712d1969bf0d6f4de31831aa01043c` |
| Workflow-Blob als Patchbasis | `113e5bf8b7c28fc3d88a078c6b4eabed00d8677a` |

Quellen: [PR #141](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/141), [Codex-Review](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/141#pullrequestreview-6232505111), [Änderungen seit dem Fehlerstand](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/compare/6bf268ce7f4550a1c26b92fb47bfa2d659e92e5c...319cd82e18bccb0623b639134c3dab2965500c55), [anschließende Main-Änderungen](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/compare/319cd82e18bccb0623b639134c3dab2965500c55...15fe5e722f65751347fce7f013145a92a044118c).

GitHub wurde über den verbundenen GitHub-Zugang gelesen. Für die Binärarchive wurden auf `poi` ausschließlich Git-Objekte gelesen; temporäre Prüfdateien lagen außerhalb des Repositorys. Der öffentliche Webabruf des PR war hier nicht verfügbar. Die Primärnachweise stammen aus den GitHub-Daten und den tatsächlich gelesenen Git-/ZIP-Bytes.

## 3. Was AGY bereits korrigiert hat

Der Workflow installiert jetzt Git im Satzcontainer, setzt die passende Git-Safe-Directory-Einstellung und prüft vor dem Build, dass ein gültiger HEAD existiert. Das wiederhergestellte Bachelor-ZIP wurde über den Git-gestützten Paketpfad erzeugt. Ein neuer Test kontrolliert am ausgelieferten Core-ZIP Metadaten, Mini-Einstiegspunkte und die Anwesenheit der im eingebetteten Feldindex aufgeführten Teile. Die Prüfsummen von ME09 und ME11 wurden ebenfalls aktualisiert.

Diese Korrekturen sind wirksam. Der Workflow senkt die Wahrscheinlichkeit, unbeabsichtigt im defekten Fallback zu landen, und der neue positive Test erkennt den konkret verschwundenen Inhalt. Er prüft allerdings weiterhin nicht, ob eine hexadezimal aussehende Commit-Angabe ein vorhandenes, zugelassenes Git-Commit ist oder ob sämtliche Dateien dem festgelegten Quellstand entsprechen. Die Feldteile werden dort auf Anwesenheit geprüft; ein veränderter Feldindex kann nicht selbst das unabhängige Sollinventar bilden.

Quellen: [Workflow am PR-Head](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/319cd82e18bccb0623b639134c3dab2965500c55/.github/workflows/studienbuch.yml), [ergänzter Veröffentlichungstest](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/319cd82e18bccb0623b639134c3dab2965500c55/tests/test_studienbuch.py).

## 4. Direkte Prüfung der echten Archive

### 4.1 Fehlerstand und reparierter PR-Head

| Merkmal | Fehlerstand `6bf268c…` | Reparierter PR-Head `319cd82…` |
|---|---:|---:|
| ZIP-Größe | 21.361.063 Bytes | 45.169.384 Bytes |
| Einträge / eindeutige Namen | 1.317 / 1.317 | 1.399 / 1.399 |
| Standardlabore | 7 | 7 |
| Mini-Experimente | 0 | 18 |
| M14-Buildmetadaten | fehlen | vorhanden |
| Feldindex | fehlt | vorhanden |
| Transferfeldteile | fehlen | 8 |
| ZIP-CRC | bestanden | bestanden |
| Unabhängiger Gate-Aufruf für v11.1 | FAIL, genau 82 fehlende Einträge | PASS |
| Unabhängiger Gate-Aufruf für v12 | nicht zur Fehlerreproduktion erforderlich | FAIL, Quellversion passt nicht |

Die Differenz enthält genau:

- 18 Mini-Experimente mit jeweils `README.md`, `SHA256SUMS`, `contract.json` und `run.py`: **72 Dateien**;
- `M14_BUILD.json`: **1 Datei**;
- `Feldpakete.json`: **1 Datei**;
- die acht Teile von `Transfer_und_Vergleichsfelder.zip`: **8 Dateien**.

Damit ist die ursprüngliche Zahl **72 + 1 + 1 + 8 = 82** unabhängig nachvollzogen. Keine Einträge wurden bei der Reparatur aus dem alten Namensbestand entfernt.

Die äußeren SHA-256-Werte lauten:

```text
6bf268c…  262de18b1027b2c4b8738abe8b714b82cf1255e27ed5d9410180f282e301b7fa
319cd82…  e3e1baaf419ff73d4b6b70b8c2c7c280484ad66da2b34e90a5aa568a6bfe6512
```

Das reparierte PR-Archiv nennt als Quellcommit `ad591b5b5794888c55111599cbb2a81467318422`. Der Prüfer hat dessen Existenz, Commit-Typ, Vorfahrenbeziehung sowie die Gleichheit des Builders und aller abgedeckten Paketinputs zum freigegebenen PR-Head geprüft. Die Abweichung vom PR-Head ist daher keine bloß tolerierte Zeichenkette, sondern eine überprüfte Beziehung zwischen Quell- und Veröffentlichungscommit.

Für die Transferfelder wurden zusätzlich sämtliche acht Git-Blobs, die Reihenfolge der Teile, die zusammengefügte Größe **23.681.232 Bytes**, der innere SHA-256-Wert und die lesbaren ZIP-Inhalte geprüft. Der zusammengefügte SHA-256-Wert ist `b18cc53bef5c2b3520fd3f175df2563e954bee87a42cd5ee9ca2ff2a9c3ce50c`.

Der vollständige Gate-Lauf einschließlich Ablehnung des echten Fehlerstands ist in `evidence/real_archives_gate.log` dokumentiert.

### 4.2 Anschließend erneuertes Main-ZIP

Main enthält bereits ein weiteres, nach den Band-I-Korrekturen erzeugtes ZIP:

```text
Commit: 15fe5e722f65751347fce7f013145a92a044118c
SHA256: 30d95eb44a17341a48c1a6e666e6cd1ecf3761e2ab2caab9812da6b3aa667162
Größe:  45.169.912 Bytes
```

Dieses ZIP hat ebenfalls **1.399 eindeutige Einträge**, keine hinzugekommenen oder entfernten Pfade und gültige CRCs. Gegenüber dem vollständig geprüften PR-ZIP änderten sich ausschließlich die M14-Metadaten und drei SVGs unter `book/figures/band1/`. Die Git-Blob-Hashes jeder dieser drei SVGs stimmen mit den Quelldateien des neuen Main überein; alle anderen Nutzdaten sind gegenüber dem geprüften PR-Archiv unverändert.

Der neue M14-Quellcommit lautet `107277ea9dbf0224486942f7eccd1449de822449`. Die Vorfahrenprüfung gegen Main lieferte Exitcode 0. Zwischen diesem Quellcommit und dem Main-Veröffentlichungsstand ändern sich nur das Bachelor-ZIP, Band-I-PDF, Gesamt-PDF und Buchstand-Manifest. Das aktuelle Manifest passt zum neuen ZIP-Hash und nennt weiterhin **v11.1**.

Dies ist ein **direkter Inhalts- und Provenienzvergleich der erneuerten Veröffentlichung**. Der vollständige neue Gate-Aufruf wurde am reparierten PR-Head ausgeführt; der spätere Main-Stand wurde anhand seines vollständigen Inhaltsdifferenzvergleichs, seiner CRCs, seines Manifests und seiner Git-Beziehung nachgeprüft. Diese beiden Nachweismethoden werden nicht als identischer Testlauf ausgegeben.

Nachweise: `evidence/main_archive_delta.json`, `evidence/main_manifest.json`; [aktuelles veröffentlichtes Manifest](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/15fe5e722f65751347fce7f013145a92a044118c/docs/ARGESIM_Buchstand.json).

## 5. Verbleibende Fehlerklassen

### F1 — Der unvollständige Fallback besteht weiterhin

`_publication_core_lab()` verwendet den Dateisystempfad ohne Git-Snapshot. Dieser Pfad ergänzt weder die M14-Metadaten noch den Feldkatalog und die Feldteile. `_collect_lab_tree()` ergänzt die Mini-Experimente nur im Snapshot-Zweig. Der Builder-Blob ist seit dem Fehlerstand unverändert.

Die Workflow-Reparatur verhindert diesen Fehler im korrigierten Containeraufbau. Sie ersetzt nicht die Absicherung des öffentlichen Builder-Einstiegs gegen andere Umgebungen ohne Git.

### F2 — Ein prüfsummenkonsistentes, unvollständiges Archiv kann die alte Prüfung bestehen

`check()` vergleicht den veröffentlichten Record mit einem erneut berechneten `distribution_record()`. Das bindet den Record an die vorhandenen Bytes. Wenn ein unvollständiges ZIP und ein dazu neu berechneter Record zusammen vorliegen, entsteht daraus kein Beweis, dass erforderliche Dateien vorhanden sind.

Der beiliegende Reproduzierer verwendet die unveränderten Funktionen `check()` und `distribution_record()` aus dem nach Git-Blob-ID geprüften Original. Er entfernt die 82 Einträge aus einem kleinen, vollständigen Testpaket und berechnet den äußeren Record neu:

| Prüfung | Resultat |
|---|---|
| Originales `check()` | ACCEPTED |
| Unabhängiger Gate | REJECTED, genau 82 fehlende Mitglieder |
| Äußerer ZIP-Hash | stimmt mit dem Manifest überein |

Die wissenschaftlichen Messwert-/Legacy-Prüfungen sind dabei bewusst isoliert; die PDF-Dateien sind Testplatzhalter, die nicht interpretiert werden. Dies ist ein reproduzierbarer Nachweis des Kontrollflussfehlers in den beiden Originalfunktionen, keine Behauptung über einen vollständigen historischen CLI-Lauf mit echten PDFs.

### F3 — Die Versionskennung ist nicht an das erklärte Releaseziel gebunden

Builder und beide überprüften Veröffentlichungsmanifeste enthalten `v11.1`. Der PR beschreibt die Arbeiten als Fortsetzung von v12. Zusätzlich verwendet der bestehende Workflow für Full noch `v10.0` im Artefaktnamen. Ein allein aus dem Builder oder Manifest abgeleiteter Sollwert würde diese Widersprüche nicht auflösen.

Für diesen Härtungsvorschlag ist **v12 der ausdrücklich gewählte externe Sollwert**. Das ist keine Behauptung, dass ein entsprechender kanonischer Tag oder ein vollständig konsistenter v12-Veröffentlichungsstand bereits existiert. Die Binärartefakte und ihre Versionsstrings werden nicht nachträglich umetikettiert.

Quelle für F1–F3: [aktueller Builder](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/15fe5e722f65751347fce7f013145a92a044118c/scripts/build_studienbuch.py), außerdem Workflow und Manifest oben.

## 6. Vertrag des unabhängigen Prüfers

### 6.1 Vertrauensanker und Profil

Der Aufrufer liefert einen vollständigen erwarteten Commit-SHA und eine erwartete Edition. Das zu prüfende Archiv kann seinen Vertrauensanker nicht selbst auswählen.

- **Core:** die konkret benannten sieben Labore `core_bachelor`, `cp2_feldlabor`, `cp2_genauigkeit`, `kavitaet_verlauf`, `pdes_partitionierung`, `qss_pruefung`, `revisionspruefung`.
- **Core-all und Full:** genau die 20 vereinbarten Standardlabore. Zusätzlich zu Core sind dies `bildpruefung`, `codano`, `cp2_operatoren`, `cp_dynamik`, `fno_benchmarks`, `fno_transfer`, `kavitaet_kleingitter`, `kavitaet_vollgitter`, `messplanung`, `modaloperator`, `operator_vergleich`, `physik_residual`, `transferatlas`.
- **Alle drei Profile:** genau die 18 namentlich festgelegten Mini-Experimente, alle ausgewählten kanonischen Dateien, gemeinsame Laufzeitmodule und die für das Profil erforderlichen Kompatibilitätspfade.

Die Prüfung zählt nicht lediglich Verzeichnisse. Ein fehlendes Labor oder Experiment lässt sich nicht durch ein gleichnamig strukturiertes Ersatzverzeichnis kompensieren. Pro ausgewähltem Standardlabor werden elf Strukturkomponenten verlangt. Darüber hinaus müssen alle weiteren vom festgelegten Git-Baum gelieferten Paketdateien vorhanden und bytegleich sein.

### 6.2 Vollständigkeit und Bytes

Das Sollinventar wird unabhängig vom produktiven Builder aus dem unveränderlichen Git-Baum und einem eigenen Paketvertrag abgeleitet. Der Prüfer importiert keinen Builder, lässt kein Vergleichs-ZIP durch den Builder erzeugen und führt keine Programme aus dem Archiv aus.

Abgedeckt sind auch `pruefen.py`, die alten `rechenlabor/`-Einstiegspfade, Solver-Kopien, die drei erforderlichen Pfadanpassungen sowie die profilabhängigen Dokument- und SVG-Kopien. Es werden sowohl fehlende als auch unerwartete Einträge erkannt. Die historische Zahl 1.399 ist kein fest eingebauter Vollständigkeitsersatz: Das Sollinventar folgt dem freigegebenen Quellstand.

Jede Mini-Datei muss mit ihrem Git-Blob übereinstimmen. Zusätzlich werden die Mini-Identität und die Vollständigkeit sowie der tatsächliche Inhalt jeder `SHA256SUMS`-Liste geprüft. Ein bereits im Git-Quellstand vergessenes Update dieser Listen fällt damit ebenfalls auf.

### 6.3 Feldarchive

Der Feldindex wird aus dem vertrauenswürdigen Git-Baum gelesen. Core verwendet die Abhängigkeiten der sieben Laborkonfigurationen; Core-all und Full verwenden den ganzen Katalog. Reihenfolge, Teile, Größen und Hashwerte stammen aus diesem Sollwert, nicht aus einem möglicherweise verkürzten eingebetteten Index.

Jeder Teil wird gegen seinen Git-Blob geprüft. Anschließend werden die Teile in der festgelegten Reihenfolge zusammengefügt, Gesamtlänge und SHA-256 geprüft und die enthaltenen ZIP-Einträge vollständig gelesen. Full verlangt zusätzlich jede expandierte Felddatei und vergleicht deren Bytes mit dem inneren Archiv.

Der tatsächliche vollständige Git-Katalog umfasst **10 Feldarchive mit 85 Teilen und zusammen 252.817.273 Bytes**. Alle 85 Teile sind im geprüften Git-Baum vorhanden. Die vollständige reale Full-Ausgabe wurde nicht neu erzeugt oder vollständig entpackt; ihr Produktionspfad und ihre Negativfälle sind mit kleinen, echten Git-/ZIP-Fixtures getestet. Das reale Core-Transferfeld wurde vollständig geprüft.

### 6.4 Git-Provenienz

Ein zulässiger Commit muss existieren und den Git-Objekttyp `commit` haben. Kurze SHAs, Zweignamen, erfundene 40-stellige IDs und Blob-IDs werden verworfen. Git-Replacements und einschlägige Git-Umgebungsüberschreibungen werden ausgeschlossen. Netzwerk-Nachladen von Git-Objekten wird unterbunden.

Für neue Kandidaten gilt die exakte Commitbindung. Im explizit angeforderten Vorfahrenmodus müssen zusätzlich gelten:

1. Der deklarierte Quellcommit ist tatsächlich Vorfahr des erwarteten Veröffentlichungscommits.
2. Die Quell-Edition ist identisch.
3. Der produktive Builder ist unverändert.
4. Das vollständige, vom Vertrag abgedeckte Paketinventar samt Bytes und Feldkatalog ist identisch.

Bei `git merge-base --is-ancestor` wird Exitcode 1 als reguläres negatives Ergebnis behandelt. Exitcodes 2, 128 oder andere Betriebsfehler werden als Fehler gemeldet und nicht als zulässiger Sonderfall interpretiert.

### 6.5 Version, ZIP-Struktur und Grenzen

Die erwartete Edition wird mit dem Builder im festgelegten Git-Commit, gegebenenfalls dem äußeren Manifest und den neuen M14-Editionsmetadaten abgeglichen. Alte Schema-1-Metadaten ohne Editionsfeld können für Bestandsdiagnosen über ihren überprüften Git-Commit bewertet werden; das Ergebnis kennzeichnet dies ausdrücklich. Neue Builder-Kandidaten müssen das Editionsfeld enthalten.

Doppelte ZIP-Namen, doppelte JSON-Schlüssel, unsichere Pfade, Symlinks und verschlüsselte Einträge werden verworfen. Die Dateien werden als Streams gelesen; verschachtelte Feldarchive werden einzeln temporär bereitgestellt. Ausführen oder unsicheres Extrahieren von Archivcode ist nicht Bestandteil des Prüfers.

Dies ist kein Signaturprüfer und kein Ersatz für die wissenschaftliche Richtigkeit der enthaltenen Experimente. Ein vollständig und korrekt paketierter, aber fachlich falscher Quellstand benötigt weiterhin eine fachliche Abnahme.

## 7. Inhalt des lokalen Patches

Der Patch verändert fünf Dateien:

| Datei | Wirkung |
|---|---|
| `scripts/release_archive_guard.py` | Neuer, eigenständiger Offline-Gate |
| `scripts/build_studienbuch.py` | Kein Git-loser Veröffentlichungsfallback; unabhängige Prüfung in `check()`; Prüfung jedes Core-/Full-Kandidaten vor Ersetzung; M14-Edition; bereinigte Git-Umgebung; externer Editionsparameter |
| `tests/release_fixture.py` | Kleine, unabhängig beschriebene Git-/ZIP-Testwelt |
| `tests/test_release_archive_guard.py` | Negativtests und isolierte Tests der tatsächlichen Producer-Funktionen |
| `.github/workflows/studienbuch.yml` | Gate-Tests und Pfadfilter; externe Zielversion v12; Übergabe in den Container; Full-Datei- und Artefaktname aus derselben Zielversion |

Das vorhandene Ziel-ZIP bleibt bei einer Gate-Ablehnung unverändert. Diese atomare Aussage bezieht sich auf das einzelne ZIP, nicht auf eine neue transaktionale Garantie für alle PDF- und Manifestausgaben zusammen.

Die zusätzliche Prüferquelle wird in den Quellen-Digest einbezogen. Dadurch werden alte Veröffentlichungsmanifeste nach einer tatsächlichen Integration des Patches erwartungsgemäß veraltet. Ein bloßes Neuschreiben des Manifests oder isoliertes Ändern von `REVISION` wäre kein ausreichender Release-Nachweis. Quelle, Versionsangabe, erzeugte Artefakte und zugehörige Abnahmen müssen anschließend gemeinsam aktualisiert werden.

## 8. Test- und Abnahmematrix

| Gegenstand | Status | Nachweis / praktische Grenze |
|---|---|---|
| Echte 82er-Regression reproduziert | PASS | Vollständiger neuer Gate auf altem Git-Archiv; exakt 82 fehlende Einträge |
| Repariertes Core-Archiv am PR-Head | PASS für v11.1 | 1.399 Pfade, Git-Bytes, Minis, innere Prüfsummen, Felder, Provenienz |
| Erneuertes Main-Core-Archiv | PASS für geprüfte Inhalts-/Provenienz-Differenz | 1.399 Pfade; nur Metadaten und drei Git-bestätigte SVGs geändert; CRC und Manifest stimmen |
| Freigabe als v12 | **FAIL** | Builder und aktuelles Manifest nennen v11.1 |
| Alte `check()`-Lücke | PASS als Fehlernachweis | Originalfunktionen akzeptieren isoliertes, unvollständiges Paket mit neuem Record |
| Neue Tests | PASS | 40 Methoden, 182 Untertests, 202 Szenarien, 0 Fehler/Fehlschläge/Skips |
| Tatsächlicher Producer auf kleinen Git-Fixtures | PASS | Core, Core-all, Full; keine PDF-Werkzeuge |
| Negativfall vor ZIP-Ersetzung | PASS | Bereits vorhandenes Ziel bleibt bytegleich |
| Git fehlt vor Veröffentlichung/PDF-Build | PASS | Alle drei Veröffentlichungseinstiege brechen vor Seiteneffekten ab |
| Full-Quellinventar | PASS | 20 Standardlabore, 18 Minis, alle 85 Feldteile vorhanden |
| Vollständiges reales Full-ZIP | NOT VERIFIED | Kein kompletter Full-Build und kein vollständiger realer Full-Archive-Lauf |
| Patch-Anwendbarkeit | PASS | `git apply --check --whitespace=error-all`; isolierte Anwendung, alle fünf Dateien bytegleich |
| Workflow-YAML und Python-Syntax | PASS | YAML geladen; Python-Syntax gegen Sprachversion 3.10 geprüft |
| Ruff | NOT VERIFIED | Kein lokaler Ruff; automatische Freigabeprüfung lehnte Übertragung des gesamten generierten Quellcodes für den Remote-Lint ab |
| Gesamte Repository-CI, PDFs, wissenschaftliche Ergebnisse | NOT VERIFIED | Nicht Teil dieses isolierten Regressionstests; kein Build ausgelöst |

Die Ruff-Ablehnung wurde nicht umgangen. Nach der Ablehnung wurden nur die zulässigen lokalen Prüfungen und kurze, ausschließlich lesende Abgleiche bereits vorhandener Remote-Archive fortgesetzt; der abgelehnte Lint-Code wurde nicht übertragen.

## 9. Reproduktion und Verwendung

Aus dem entpackten Testpaket:

```sh
python -B run_regression.py --json regression_results.json
python -B reproduce_legacy_gap.py
```

Ein tatsächliches Archiv lässt sich ohne Repository-Änderung mit dem CLI-Gate prüfen. Dafür sind ein lokaler Checkout mit den benötigten Git-Objekten, das Archiv und optional das äußere Manifest erforderlich. Commit und Sollversion müssen ausdrücklich gesetzt werden. Die Profiloptionen und ein vollständiger Aufruf stehen in der beiliegenden README.

Der Aufruf mit `--edition v12` muss den beobachteten Stand ablehnen. `--edition v11.1` erlaubt eine Diagnose des tatsächlich vorliegenden Formats, ersetzt aber keine v12-Abnahme. `--allow-ancestor` ist ausschließlich für eingecheckte Veröffentlichungen vorgesehen; neue Kandidaten werden strikt auf ihren Quellcommit und mit `--require-edition-metadata` geprüft.

Den Patch zunächst ausschließlich auf Anwendbarkeit prüfen:

```sh
git -C /absoluter/pfad/zum/checkout apply --check \
  /absoluter/pfad/ARGESIM_PR141_release_hardening.patch
```

Der Patch wurde hier nur in einem isolierten Dateibaum angewendet. Auf dem Benutzer-Repository wurden weder dieser Befehl mit Schreibwirkung noch Commit, Push, PR-Kommentar oder Workflow-Auslösung vorgenommen.
