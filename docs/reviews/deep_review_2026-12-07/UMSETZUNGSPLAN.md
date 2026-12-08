# Tiefenreviews am integrierten Buchstand vom 8. Dezember 2026

Ausgangspunkt ist [main nach PR 142](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/commit/ff5a50c187dffb03aaf63552cf4002d5f30a3e89). Die Reviews vom 7. Dezember beschreiben zum Teil fruehere Revisionen. Fuer eine Entscheidung zaehlen die Gleichung, das ausgefuehrte Programm und die Aussage in der aktuellen Ausgabe. Eine gruene Buch-CI prueft beispielsweise den Bau einer Musterloesung. Ob deren Zahlenwert richtig ist, entscheidet eine unabhaengige Rechnung.

| Reihenfolge | Gegenstand | Abschlussnachweis |
|---|---|---|
| 1 | Band I, 16 nummerierte Befunde | Handrechnung und lauffaehige Probe mit denselben Anfangsdaten wie im Buch. Uebung, Musterloesung und Abbildung gemeinsam lesen. |
| 2 | Band II, 33 Befunde | Voraussetzungen und Abbruchpfade im Lehralgorithmus mit dem produktiven Solver vergleichen. Eine Gegenprobe muss auch einen ungueltigen Fall unterscheiden. |
| 3 | Band III, 48 Befunde | Jede Zahl dem tatsaechlichen Experiment zuordnen. Bei Operatoren Trainingsverfahren, Referenz, Datenaufteilung, Gitter und Kostenmass benennen. |
| 4 | Anhaenge A bis F, Bibliografie, Abbildungen | 39, 12 und 17 Befundgruppen auf Definitionen, Belege und sichtbare Ausgabe zurueckfuehren. Zusammengehoerige Stellen beim jeweiligen Band bearbeiten. |
| 5 | Beide banduebergreifenden Dateien | F01 bis F13 mit dem integrierten Text und den Gegenproben abgleichen. Auch Vorschlaege ausserhalb der nummerierten Liste auf ihre weitere Anwendbarkeit pruefen. |
| 6 | Weitere ARGESIM-Dateien | Alle Eingaben erfassen. Historische Buchausgaben, Forschungsentwuerfe und Messungen gegen das jeweils passende Modell, Experiment oder Issue einordnen. |

## Die drei Sichtungsrunden

Die erste Runde umfasst 20 aktuelle Unterlagen mit grossgeschriebenem ARGESIM-Praefix. Dazu gehoeren die elf Tiefenreviews, vier Nachweispakete und fuenf Unterlagen zur Release-Pruefung. In Runde zwei folgen die beiden Gesamtberichte und ihr Nachweispaket. In Runde drei wurden die weiteren 194 Dateien einschliesslich der kleingeschriebenen Namen gesichtet. Die [Entscheidung zu F01 bis F13 und den frueheren Unterlagen](BANDUEBERGREIFENDER_ABGLEICH.md) ist mit den heutigen Buchstellen verknuepft.

## Welche Unterlagen liegen vor?

[Die 217 Dateien](SPACE_INPUTS.json) bilden 203 verschiedene Bytefolgen. Der Katalog enthaelt Dateinamen, Groesse und SHA-256. Bei ZIP-Dateien wurden die Eintraege vollstaendig dekomprimiert und gegen ihre CRC geprueft. Die Anzahl bytegleicher Eintraege im Git-Baum bezieht sich auf den oben genannten Ausgangsstand. Ein Hashvergleich beantwortet die Frage nach der Datenidentitaet. Fuer die fachliche Uebertragbarkeit muessen etwa Randbedingungen und Bezugsnorm zusaetzlich zusammenpassen.

[Die Originale der beiden banduebergreifenden Dokumente](banduebergreifende_originale_utf8.zip) enthalten den Gesamtbericht sowie das Korrekturpaket mit den urspruenglichen Formeln und Quellverweisen. Die elf bereits archivierten [Einzelberichte](original_reviews_utf8.zip) bleiben ueber ihr [Quellenmanifest](report_source_manifest.json) erreichbar. Die 13 F-Nummern des Gesamtberichts werden getrennt von den 165 Befundgruppen der Einzelberichte nachgewiesen. Derselbe Rechenfehler kann in mehreren Berichten vorkommen.

## Woran erkennen wir eine tragfaehige Korrektur?

Am RC-Kreis etwa kann man den algebraischen Strom aus der Maschengleichung berechnen. Erst das Einsetzen in die Kondensatorgleichung ergibt eine ODE fuer die Spannung. Beide Darstellungen lassen sich bei demselben Quellensprung pruefen. Bei einem neuronalen Operator ist analog festzulegen, welche Eingabe- und Ausgabefelder der Versuch tatsaechlich verknuepft und mit welcher Referenz man einen Fehler misst.

Der [Umsetzungsstand je Befund](implementation_status.json) unterscheidet historische Hinweise, noch offene Fehler, implementierte Aenderungen und konkrete fachliche Verifikation. Die unabhaengige Gesamtabnahme wird in [Issue 132](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/132) gefuehrt.

## Druckkontrolle

Fuer die 26 beanstandeten Diagramme nennt die [Druckkontrolle](druckkontrolle.json) jeweils Band, PDF-Seite, Anzahl der zugeordneten Beschriftungen und kleinste gemessene Schriftgroesse. Die [ausfuehrbare Kontrolle](check_figure_print.py) sucht die Abbildung anhand ihrer Beschriftungen und liest die Schriftgroesse direkt aus der gesetzten Buchseite. Die historischen Werte stammen aus dem Abbildungsreview.

Die drei nachgereichten Release-Dateien wurden in der ersten Prioritaet nachgezogen. Der [Abgleich mit dem bereits gemergten Buch](RELEASE_ABGLEICH_2026-12-08.md) nennt die tatsaechliche Edition und die geprueften Varianten.
