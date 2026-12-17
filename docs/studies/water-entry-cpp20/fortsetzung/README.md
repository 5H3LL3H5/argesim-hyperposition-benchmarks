# Cloud-Weiterarbeit ohne erneutes Go

Die versionierte [100er-Liste](../Wassereintritt-100-Meilensteine.md) definiert
die Kriterien. [FORTSCHRITT.json](FORTSCHRITT.json) ist die dauerhafte Übergabe
auf `research/water-entry-cpp20`, nicht ein Arbeitsstatus auf einem lokalen
Rechner. Die Entscheidungslogik ist bewusst vom Simulator getrennt.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 fortsetzung/test_weiter.py
PYTHONDONTWRITEBYTECODE=1 python3 fortsetzung/weiter.py
```

Der Parser prüft die 100 IDs, den gerichteten Abhängigkeitsgraphen,
beleggebundene Entscheidungen, Sperren mit Grund und die Endbedingung.
Ein HOLD sperrt Nachfolger, nicht unabhängige Meilensteine. Fällt ein
Komponententest aus, ist der Fehler mit Reproduktion zu sichern;
ein Teilnachweis wird nicht als Gesamt-PASS eingetragen. Der Prüfer
wählt keine Jobs, startet keinen Prozess und ändert keinen Git-Branch.

## Ablauf des Cloud-Folgeauftrags

1. Genau den bestehenden Forschungsbranch und seinen Head frisch
   zurücklesen. Verifizierten Fortschritt und eventuell laufende Arbeit
   prüfen. Eine vorhandene Ausführung nicht duplizieren. Nur ein
   veröffentlichender Writer; Teilaufgaben höchstens in getrennten
   Bereichen bearbeiten. Kein Rechnerwechsel zu poi.
2. Zu Beginn die Liste prüfen und eine ausführbare, zum Hauptpfad
   passende Position wählen. Ist diese konkret blockiert, den Beleg
   festhalten und verfügbare unabhängige Arbeit wählen. Kein erneutes
   „Go“ für einen bereits vom Nutzer freigegebenen Schritt.
3. Den kleinstmöglichen aussagekräftigen Versuch einschließlich
   Negativkontrollen durchführen. Ressourcengrenzen und reproduzierbare
   Zwischenspeicherung beachten. Stundenlange Rechnungen erst starten,
   wenn Fortschritt und Wiederaufnahme technisch überprüfbar sind.
4. Eine neue numerische Revision erst nach lokalem Test normal auf
   den Forschungsbranch pushen und zurücklesen. Danach im geprüften
   Fortschrittsstand den **tatsächlich bestätigten** Evidenz-Commit und
   Pfad vermerken. Keine selbstreferenzielle oder erfundene Commit-ID.
   Fortschritts-Update ebenfalls mit erwartetem Parent und Readback.
   Bei neuer Fremdrevision zuerst abgleichen, nicht überschreiben.
5. Der nächste Cloud-Lauf liest Branch und Übergabe erneut. Fehlt bei
   einer kurz zuvor publizierten Änderung noch die verbuchte Entscheidung,
   den Nachweis zunächst zurücklesen und eintragen, nicht blind
   denselben Lauf wiederholen. Keine parallele zweite Automatisierung.
6. Nur materielle Ergebnisse oder einen handlungsrelevanten Blocker
   melden. Bei authentisch fehlenden Messdaten oder Rechten nichts
   erfinden und keine Gates umgehen. Unabhängige Arbeit weiterführen.

## Stop und Abnahme

Nicht bei einer Zwischenfreigabe stoppen. Abschließen erst, wenn die
physikalisch geprüften Fälle **und** die validierten Filme für **beide**
Benetzungen geliefert und zurückgeprüft sind. Eine ausdrückliche
Stornierung beendet die Fortsetzung ebenfalls. Bei einem dauerhaften
Blocker über alle verbleibenden Pfade den genauen Engpass melden.
Zeitliche Lücken zwischen Cloud-Aufrufen können auftreten; diese
Arbeitsfolge benötigt aber kein erneutes manuelles Anstoßen.
