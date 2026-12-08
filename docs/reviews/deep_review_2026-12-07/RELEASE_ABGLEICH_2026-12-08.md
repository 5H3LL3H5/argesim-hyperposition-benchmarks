# Nachtrag zur Pruefung vom 8. Dezember 2026

Der neuere Bericht zu PR 141 wurde um 04:48 Uhr MEZ gespeichert und untersucht main vor PR 145. Mit seinem Patch und seinem Nachweisarchiv ergaenzt er die erste Sichtungsrunde um drei Dateien. Ihre Pruefsummen stehen im [Eingangskatalog](SPACE_INPUTS.json). Bericht und Patch im ZIP sind bytegleich mit den separat gelieferten Fassungen. Alle 25 ZIP-Eintraege und die im Archiv verzeichneten SHA-256-Werte wurden geprueft.

| Gegenstand | Ergebnis am integrierten Buch | Folgerung |
|---|---|---|
| F1, Freigabe ohne Git | PR 145 entfernt den frueheren Dateisystem-Ersatzpfad. Der Produzent braucht den Git-Quellstand vor der Freigabe. | Die Aenderung bleibt erhalten. Der Test startet die echten oeffentlichen Funktionen fuer Core, Verpackung und vollstaendigen Buchbau. |
| F2, Archiv mit plausibler aeusserer Pruefsumme | PR 145 prueft das bereitgestellte ZIP bereits vor dem Ersetzen des Ziels. Der spaetere Bericht benennt weitere unabhaengige Sollwerte. | Der Pruefer kontrolliert die Namen der 20 Standardlabore und 18 Mini-Experimente, deren Vertraege und innere Pruefsummen, die Kompatibilitaetskopien und den exakten Dateibestand. |
| F3, Editionsbindung | Der freigegebene Buchstand traegt v11.1. Der Bericht verwendet v12 als externes Ziel, um den Unterschied sichtbar zu machen. | Die CI gibt die erwartete Edition vor. Ein Release-Tag book-vX waehlt vX, ein manueller Aufruf kann die Zielversion vorgeben. Die Quellversion, die neuen M14-Metadaten und das Auslieferungsmanifest muessen dazu passen. |
| Alte und neue Archive | Ein fruehes M14-Schema ohne Editionsfeld laesst sich im Diagnosemodus noch seinem Git-Commit zuordnen. | Bei neu erstellten Kandidaten ist die explizite Edition Pflicht. Ein aelterer Commit ist fuer eine eingecheckte Auslieferung nur zulaessig, wenn er Vorfahr ist und alle paketbestimmenden Eingaben uebereinstimmen. |

Die drei Profile unterscheiden sich im Lieferumfang. Core enthaelt sieben Standardlabore mit ihren benoetigten Feldern. Core-all sammelt alle zwanzig Labore und Feldteile. Full enthaelt zusaetzlich die entpackten Feldinhalte. Alle Profile enthalten die 18 Mini-Experimente.

Die neuen Pruefungen verwenden kleine echte Git- und ZIP-Dateien. Auf diese Weise laesst sich fuer jeden verlorenen Eintrag einzeln beobachten, ob der Pruefer die Luecke erkennt. Der Produktionspfad baut dieselben drei Profile aus dem festgelegten Git-Baum. Das bisher veroeffentlichte Core-Archiv auf main nach PR 145 hat 1.399 Eintraege. Im separat gebauten Full-Paket dieses Buchstands wurden 3.659 Eintraege, 20 Standardlabore, 18 Mini-Experimente und 85 Feldteile geprueft.

Die [Forschungsagenda](../../research/ARGESIM_RESEARCH_AGENDA_2026-12-07.md) sammelt Hypothesen und Versuchsplaene. Die [FV-LBM-Schnittstellenstudie](../../studies/135-fv-lbm-contract/README.md) belegt ihre algebraischen Aussagen in zwanzig ausfuehrbaren Tests. Ein Langzeitnachweis fuer einen gekoppelten Stroemungsloeser bleibt ein eigener Versuch. Der Buchtext in III.12 verwendet das nachrechenbare Momentenbeispiel.
