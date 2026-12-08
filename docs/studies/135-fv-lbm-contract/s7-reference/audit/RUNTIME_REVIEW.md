# Unabhängiges Review des ersten FP64-Prototyps

8. Dezember 2026. Dieses Dokument protokolliert die Erstprüfung und die
anschließende Nachprüfung. **Alle unten beschriebenen Befunde wurden vor dem
Abschluss korrigiert und gezielt nachgeprüft.** Es verbleibt aus diesem Review
kein offener Implementierungsbefund. Die unten genannten Grenzen der lokalen
mathematischen Aussage gelten weiterhin.

## Bestätigte Beispiele

- D3Q27, `f*=ones(9)`, Zielverschiebung `(1,1,0,0,0,0)`: Die Implementierung
  liefert die unabhängige exakte Projektion
  `(2/3,2/3,0,0,0,1/3)` innerhalb der FP64-Rundung und ein gültiges
  KKT-Zertifikat. Der minimale Populationseintrag liegt bei etwa `3,33e-16`,
  der gemessene Erhaltungsresidual ist null.
- D2Q9-Entropieminimum, `f*=(4,0,2)` und Gewichtsverhältnis `(4,1,1)`:
  Die Implementierung trifft den unabhängigen analytischen Wert
  `a=-2+4 sqrt(3)/3 = 0,309401076758503...`.
- Ein kleiner Zusatztest aus zehn deterministischen D3Q27-Zuständen mit
  Entropiebudget, Entropiepenalty, Vertrauensradius und einer Kombination
  wurde ausgeführt. In der zuerst geprüften Fassung wurden vier von 40
  Solvervorschlägen wegen nicht bestandener unabhängiger KKT-Prüfung korrekt
  auf den klassischen Zustand zurückgesetzt. Das ist keine Abnahmequote der
  Endfassung; es zeigt, warum Fallbacks getrennt von Optima zählen müssen.

## An den Hauptautor übermittelte Befunde

1. **Echte Entropieableitung für das Zertifikat.** Die Kandidatenerzeugung
   ersetzt Populationen unter `1e-100` durch eine glatte Fortsetzung. Die
   anfängliche Zertifikatsroutine verwendete dieselbe Ableitung. Bei sehr
   kleinen positiven Populationen prüfte sie daher die Fortsetzung, nicht
   die Ableitung des vereinbarten `H`. Finale Zertifikate müssen die echte
   positive Entropieableitung verwenden; bewegliche Nullpopulationen sind
   gesondert zu behandeln.
2. **Positives Budget ist kein Einzelpunkt.** Der Aufruf
   `reconstruct(D2,D2.weights,[.1],entropy_budget=1e-16)` wurde zunächst als
   `ENTROPY_SINGLETON` eingeordnet. Ein strikt positives Budget erlaubt
   mathematisch eine Umgebung. Eine numerische Nähe zum Minimum ersetzt
   keinen Degenerationsnachweis. Ein Einzelpunktstatus erfordert hier das
   explizit verschwindende Budget; numerisch nicht auflösbare Fälle müssen
   entsprechend gekennzeichnet oder zurückgesetzt werden.
3. **Träger aus unveränderten Basispopulationen bestimmen.** Null-Erkennung
   auf `p=f/S` kann durch Unterlauf positive Restpopulationen verlieren.
   Bei einem Eckwert `1e300` und übrigen Populationen `1e-100` sind die
   kleinen normalisierten Werte null, die ursprünglichen Werte aber positiv.
   Eine exakte Facetten-/Einzelpunktklassifikation muss vor dieser
   Normalisierung aus `f==eps` beziehungsweise `f-eps` erfolgen.
4. **Entropiebudget in ursprünglichen Einheiten.** Die Umrechnung
   `Delta H(f)=S Delta H(p)` setzt exakte Massengleichheit voraus. Für die
   tatsächlich ausgelieferten FP64-Populationen ist bei einem Masseresidual
   zusätzlich dessen Beitrag mit `log(S)` zu berücksichtigen. Eine stabile
   direkte Entropiedifferenz oder eine ausdrücklich dokumentierte
   Rundungsfehlerschranke macht den Budgetnachweis vollständig.

Alle Punkte wurden als lokale Reviewnachrichten übermittelt. Es erfolgte
keine Änderung des Repositorys und keine Nachricht auf GitHub oder an AGY.

## Nachprüfung der korrigierten Fassung

Die Schlussprüfung beschränkte sich auf die konkret gefundenen Risiken und
zwei zusätzliche Negativtests für die Zertifikatsprüfung.

| Befund | Korrektur / gezielt beobachtetes Verhalten | Urteil |
|---|---|---|
| Glatte Entropiefortsetzung im KKT-Zertifikat | `exact_entropy_grad` und Zertifizierung des tatsächlich ausgelieferten Zustands verwenden die tatsächlichen positiven Populationen; bewegliche Nullstellen sind ein ausdrücklicher Fehlerfall | Behoben |
| Positives Budget als Einzelpunkt | `1e-16` liefert im D2-Beispiel ein Optimum mit nichtverschwindendem `a`; `1e-30` wird ausdrücklich wegen nicht auflösbaren Budgets zurückgesetzt | Behoben |
| Normalisierungsunterlauf bei positiven Populationen | Der Zustand mit einem Wert `1e300` und acht Werten `1e-100` liefert `FALLBACK`, keine falsche Punktklassifikation | Behoben |
| Verlorener Rest oberhalb eines positiven Bodens | Zusatzfall `eps=1e-249`, `f=(nextafter(eps,+inf),eps,eps)` liefert ebenfalls `FALLBACK`; die in Rohwerten nichtleere Intervallbreite wird nicht als exakte Nullbreite ausgegeben | Behoben |
| Ursprüngliche Entropieeinheiten / Massedrift | `entropy_difference` berechnet die reale Differenz stabil mit `log1p`; der Budgettest berücksichtigt den tatsächlichen Masseresidual und dokumentiert seine Toleranz | Behoben |
| Unzulässiger exakter Singleton-Anspruch bei nur numerisch kleiner Entropieableitung | Status heißt nun `ENTROPY_STATIONARY_BASELINE`; er ist ausdrücklich kein Optimizerfolg und trägt kein reguläres KKT-Optimalitätszertifikat | Behoben |
| Angezeigter Zielfunktionswert | Der berichtete Wert verwendet das tatsächliche `H` der ausgelieferten Populationen, nicht die Kandidatenfortsetzung | Behoben |

Die unabhängige Zusatzdatei `test_runtime_certificate_audit.py` bestand
**2 von 2 Tests**. Sie injiziert jeweils einen endlichen und primal zulässigen,
aber nichtstationären Kandidaten:

1. ein vorgetäuschtes erfolgreiches Entropie-Solverergebnis, bei deaktivierter
   Nachpolitur;
2. eine vorgetäuschte erfolgreiche Active-Set-Lösung für ein erreichbares
   quadratisches Ziel.

Die finale KKT-Prüfung wies beide Vorschläge zurück und gab jeweils die
unveränderte klassische Population mit `FALLBACK` zurück. Diese Gegenprobe
geht über eine bloße NaN-Prüfung hinaus: Zulässigkeit und ein Erfolgsflag allein
reichen der Implementierung nicht als Optimalitätsbeweis.

Die 13 exakten rationalen Tests bleiben als separate, implementierungsunabhängige
Mathematiktests erhalten. Die zwei zusätzlichen Zertifikatstests benötigen den
FP64-Prototyp und dessen NumPy-/SciPy-Abhängigkeiten. Sie sind getrennt zu zählen.

## Abschließender Nachtrag: gemeinsamer Rückzug bei Bodenrundung

Der lokale Methodenvergleich zeigte anschließend einen vermeidbaren Fallback
für `D27-03` mit Entropiebudget null. Ein zulässiger Rundungsresidual am
Populationsboden erforderte mehr als 64 ULP-Schritte am ursprünglichen
Rückzugsfaktor eins.

Die Schlussfassung bestimmt den maximal zulässigen gemeinsamen Faktor direkt:

`t=min(1, min_{delta_i<0} (f_i-eps)/(-delta_i))`.

Anschließend wird `t` um einen `nextafter`-Schritt in Richtung null verschoben
und die gesamte Nullraumkorrektur mit demselben Faktor multipliziert. Diese
Änderung ist mathematisch korrekt: Jeder abnehmende Populationseintrag bleibt
oberhalb des Bodens, die gesamte Korrektur bleibt im selben Nullraum, und kein
einzelner Populationseintrag wird separat abgeschnitten. Ein materiell
unzulässiger Ausgangskandidat wird weiterhin vor dieser Behandlung abgewiesen.
Die tatsächlichen Entropie-, Erhaltungs- und KKT-Prüfungen folgen unverändert
auf den ausgelieferten Zustand.

Gezielt erneut ausgeführt wurde ausschließlich
`test_OPT_02_population_floor_roundoff_uses_joint_ray_retreat`: **PASS**.
Dieser Test gehört zu den 53 Runtime-Tests und wird hier nicht nochmals als
zusätzlicher unabhängiger Test gezählt. Der erneute Review ergab keinen offenen
Befund.

SHA-256 der damit abschließend geprüften Runtime:

`90545ec3a381d3547765a39cd9a4533683000d61c613a223c195e9cf5bef8f15`.
