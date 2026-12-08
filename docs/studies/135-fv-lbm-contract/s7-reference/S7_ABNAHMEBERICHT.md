# ARGESIM S7 – isolierter Referenzprototyp und Abnahmebericht

**Datum:** 8. Dezember 2026. **Ergebnis:** PASS für den beschriebenen lokalen
Algebra-/Optimierungsumfang. **88/88 Tests bestanden**, keine Fehler,
keine übersprungenen Tests. Zusätzlich wurden 160 synthetische
Verfahrens-/Nebenbedingungskombinationen seriell verglichen.

Der Code ist ein eigenständiges Python-/FP64-Referenzpaket. Es wurden keine
CFD-Läufe, Trainingsjobs, Repository-Änderungen, Builds, Board-Änderungen oder
externen Nachrichten ausgeführt. Die Freigaben #119/#120 werden nicht durch
diesen Bericht ersetzt.

## 1. Quellenstand und Provenienz

Die Untersuchung verwendet die [Spezifikation aus PR #147](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/d3f41d47feb2cb6cd0b1d53920234900520037eb/docs/studies/135-fv-lbm-contract/LIFTING_AND_OPTIMAL_RECONSTRUCTION.md)
und die [vorhandenen Vertragstests desselben Snapshots](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/d3f41d47feb2cb6cd0b1d53920234900520037eb/docs/studies/135-fv-lbm-contract/test_fv_lbm_contract.py).

| Nachweis | Festgehaltener Wert |
|---|---|
| Repository | `5H3LL3H5/argesim-hyperposition-benchmarks` |
| PR | [#147](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/147) |
| Mergezeit | 08.12.2026, 05:29:27 MEZ |
| Mergecommit | `d3f41d47feb2cb6cd0b1d53920234900520037eb` |
| Beobachteter Main-Commit | `3acb09c443359eca911324abd061deac8ef59e04` |
| Spezifikation: Git-Blob | `44ebcd5eaf0e7ee497b7e7c5ea6f66e996f30f15` |
| Vorhandene Tests: Git-Blob | `3cd65a86b51acc5b9911813cbcf31f2eb3793170` |
| Geprüfter Runtime-SHA256 | `90545ec3a381d3547765a39cd9a4533683000d61c613a223c195e9cf5bef8f15` |

Die beiden entscheidenden Quelldateien waren auf dem beobachteten Main
unverändert gegenüber dem Mergecommit. Ihre lokal archivierten Bytes wurden
gegen die Git-Blob-Hashes geprüft. Die ursprünglichen 20 Tests wurden
unverändert erneut ausgeführt; die neuen Ergebnisse sind separat gezählt.
Der historische Hinweis der Studie auf ein anderes 18-Test-Paket wurde
weder importiert noch in die Ergebniszahl aufgenommen.

**Gate-Stand:** [#119](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/119)
ist offen und AGY zugeordnet; vollständige klassische 2D-Abnahme bleibt
ausstehend. [#120](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/120)
ist offen und blockiert. #135 war beim Abruf bereits als abgeschlossen
geschlossen, obwohl die PR-Beschreibung ursprünglich ein Offenlassen
ankündigte. Diese Statusabweichung ändert keine fachliche Abnahmebedingung
und wurde nicht verändert. Issue-Snapshots liegen unter `sources/`.

## 2. Implementierter Umfang

| Studienstufe | Umsetzung | Aussagegrenze |
|---|---|---|
| S7.0 | Validierung der Basis und Nullkorrektur | Lokale Kontrolle; keine behauptete Abnahme eines produktiven FV-LBM-Schritts |
| S7.1 | Analytische D2Q9-Zielmomentprojektion; gemeinsame D3Q27-Projektion | Optimal für das angegebene lokale quadratische Ziel |
| S7.2 | Entropieminimierung auf der zulässigen Momentenfaser | Kein Beweis einer entropiestabilen Kollision oder Kopplung |
| S7.3 | Lineare Momentenabbildung, PSD-Metrik, L2-Regularisierung, Entropiestrafe, optionales Budget und Trust-Region | Konvexes lokales Rekonstruktionsproblem mit expliziter Zertifizierung |
| S7.4 | D3Q27-Nullraum, Realisierbarkeit, gemeinsame sechsparametrige Optimierung | Algebraische kinetische Erweiterung; keine 3D-Strömung |
| S7.5 | Zielmoment-Schnittstelle vorbereitet | Kein kausaler gelifteter Schätzer implementiert oder validiert |
| S7.6 | Nicht ausgeführt | Keine Neural Operators, keine Inferenzmessung, kein Training |

Die Runtime enthält keine Kopplung an Solver-Arbeitsbäume. Ein tatsächlicher
Normalfluss kann einschließlich fester übriger Beiträge zur Vorabprüfung
übergeben werden. Inkompatible Flüsse oder ungleiche Druck-, Kraft-, Zeit-,
Einheiten- und Zustandsgleichungskonventionen werden zurückgewiesen. Ohne
solche realen Eingangsdaten bleibt das Ergebnis ausdrücklich lokale Algebra.

## 3. D3Q27: exakte Gegenrechnung und gemeinsame Projektion

Für die neun einlaufenden Richtungen `(1,y,z)` mit `y,z∈{-1,0,1}` hat die
Matrix der unabhängigen Erhaltungszeilen `(1,y,z)` Rang drei. Die normale
Impulskomponente verdoppelt keine Bedingung, da sie die Massenzeile kopiert.
Der Nullraum besitzt somit sechs Dimensionen.

Mit den in der Spezifikation festgelegten Tensorprodukten und der
Momentenreihenfolge `yy, zz, yz, y²z, yz², y²z²` ergibt die rationale
Gegenrechnung exakt

```text
C N = 0,       rank(N) = 6,       B N = I_6.
```

Zusätzlich wurde die vollständige duale 9×9-Momententransformation geprüft.
Die Erhaltung aller Normalflusskomponenten gilt bei fixierten übrigen
Populationen, mehreren rationalen Gittergeschwindigkeiten und beiden
ausgerichteten Normalen. Eine unveränderte Normalkomponente ist keine
Aussage über beliebige schiefe Flächen.

### Realisierbarkeit

Für `S=sum f`, `Ty=sum y f`, `Tz=sum z f` ist die Bedingung

```text
S >= 9 eps + max(|Ty|, |Tz|)
```

notwendig und hinreichend für die ersten Momente mit `f_i>=eps`. Der
Beweis zieht den konstanten Boden ab und verteilt die verbleibende Masse
`R=S-9eps` auf vier Ecken mit Gewichten
`R/4 * (1+y Ty/R) * (1+z Tz/R)` für `y,z=±1`. Für `R=0` entsteht die
einzige Population `f_i=eps`. Zusätzliche zweite oder höhere Zielmomente
können trotz zulässiger erster Momente unerreichbar sein.

### Warum die sechs Amplituden gemeinsam optimiert werden

Der unabhängige exakte Gegenfall verwendet `f*=ones(9)` und die
Rohamplituden `(1,1,0,0,0,0)`. Jede der beiden ersten Korrekturen ist für
sich zulässig. Zusammen erzeugen sie in der mittleren Population den Wert
`-1`. Die gemeinsame euklidische Projektion lautet dagegen

```text
a_opt = (2/3, 2/3, 0, 0, 0, 1/3).
```

Die sechste Amplitude muss also mitbewegt werden, obwohl ihr ursprüngliches
Ziel null war. Die ausgegebene Population hat den Mittelwert-Eintrag nahe
null, alle anderen Einträge bleiben positiv. Die rationale Gegenrechnung
bestätigt KKT-Bedingungen und Variationsungleichung gegenüber sämtlichen
Polytopecken. Dadurch ist die globale Optimalität für dieses konvexe lokale
Ziel belegt; ein bloßer Vergleich mit einigen zufälligen Punkten wäre
hierfür schwächer.

## 4. OPT: Zielfunktion, Einheiten, Budget und Zertifizierung

Die generische Runtime normiert die Populationen mit der einlaufenden Masse
`S` und löst für `p=f/S`, `alpha=a/S`:

```text
J(alpha) = ||B(p+N alpha)-target/S||_W^2
           + lambda H(p+N alpha | w) + mu ||alpha||_2^2
```

mit gemeinsamer Positivität, optionalem Entropiebudget und optionaler
euklidischer Trust-Region im Populationsraum. Die Normierung und Gewichte
sind Teil der API. Der physikalische D2-Wrapper transformiert auch die
Regularisierung; dadurch wird die Einheitenumrechnung nicht nur auf das
Zielmoment angewendet.

### Analytische D2-Lösung

Mit der physikalischen Gittergeschwindigkeit `c`, dem totalen Zielabstand
`Delta` einschließlich der festen übrigen Populationen und dem Ziel
`w(2 c² a-Delta)²+mu a²` gilt

```text
a_unc = 2 w c² Delta / (4 w c⁴ + mu)
a_opt = clip(a_unc, eps-min(f_plus,f_minus), (f_normal-eps)/2).
```

Für `c=1, mu=0` folgt die bekannte Halbierung des Zielabstands. Die Tests
prüfen beide Endpunkte, den Nullbreitenfall, positiven Boden, feste übrige
Momentenbeiträge und mehrere physikalische Skalierungen. Die globale
Minimalität wird zusätzlich mit exakten Variationsungleichungen geprüft.

### Entropieminimum und Entropiebudget sind verschiedene Aufgaben

Der Entropieterm ist `H(f|w)=sum f_i log(f_i/w_i)` mit stetiger Fortsetzung
`0 log 0=0`. In D2 werden monotone Ableitungsnullstellen und die Grenzen des
zulässigen Intervalls explizit behandelt. Die unabhängige geschlossene
Gegenprobe für `f*=(4,0,2)` liefert
`a_H=-2+4 sqrt(3)/3≈0.309401076758503` und prüft damit einen Ausgangszustand
mit echter Nullpopulation.

Ein positiver Entropie-Strafkoeffizient erlaubt weiterhin einen Anstieg von
H, wenn dadurch das übrige Ziel genügend verbessert wird. Soll stattdessen
`H(f_new)<=H(f*)+eta_H` gelten, ist dies eine separate Nebenbedingung.
Beide Varianten sind implementiert und gegeneinander getestet.

### KKT-Nachweis

Alle Ungleichungen werden als `g_j(alpha)<=0` formuliert. Die Runtime prüft
primal zulässige Populationen und Zusatzbedingungen, nichtnegative
Dualmultiplikatoren, Stationarität von `grad J+sum lambda_j grad g_j` und
Komplementarität `lambda_j g_j=0`. Die Multiplikatoren werden unabhängig
aus den aktiven Nebenbedingungen rekonstruiert. Ein Erfolgscode des
Kandidatenlösers reicht nicht zur Annahme aus.

Für die QP-Fälle verwendet die Referenz deterministische Enumeration
unabhängiger aktiver Mengen. Für die nichtlinearen Entropiefälle erzeugt
SLSQP einen Kandidaten, anschließend folgen eine Nachverfeinerung und die
unabhängige Kontrolle. Dies berücksichtigt ausdrücklich, dass die
[SciPy-1.17-Dokumentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/optimize.minimize-slsqp.html)
die gelieferten Multiplikatoren dem internen QP zuordnet und nicht alle
Bound-Multiplikatoren zurückliefert.

Als zusätzliche Negativtests werden endliche, positive und konservative,
aber nichtstationäre Resultate künstlich als Solvererfolg ausgegeben.
Sowohl der Entropie- als auch der QP-Fall wird vom finalen Prüfer verworfen.

### Degenerierte Fälle und Gleichgewicht

Bei Budget null und einem Entropieminimum kann die zulässige Subniveaumenge
ein Einzelpunkt sein. Dort verschwindet die Entropieableitung, sodass ein
konkurrierendes Ziel unter Umständen keine regulären endlichen
KKT-Multiplikatoren besitzt. Die Implementierung meldet numerisch
stationäre Nullbudgetfälle als `ENTROPY_STATIONARY_BASELINE`. Das ist eine
gekennzeichnete unveränderte Ausgabe, kein Optimizerfolg und kein
reguläres KKT-Prädikat.

Ein ausdrücklich übergebenes akzeptiertes Gleichgewicht wird bei exakt
gleichen Eingabewerten mit `a=0` erhalten. Dieser Policy-Schritt wird als
`EQUILIBRIUM` ausgewiesen. Er behauptet kein Optimum des ansonsten
konkurrierenden unbeschränkten Zielterms. Ein positives winziges Budget
wird nicht fälschlich als Nullbudget behandelt; nicht auflösbare Fälle
fallen auf die unveränderte gültige Basis zurück.

## 5. Ausgeführte Tests

| Suite | Tests | Ergebnis |
|---|---:|---|
| Unveränderte vorhandene Vertragstests | 20 | PASS |
| Neue unabhängige rationale Gegenrechnung | 13 | PASS |
| Neue FP64-Referenz-/Optimierungstests | 53 | PASS |
| Unabhängige Negativtests der finalen Zertifizierung | 2 | PASS |
| **Gesamt** | **88** | **PASS** |

Der abschließende reine Testlauf benötigte 1,235 s Walltime und 1,235 s
CPU-Zeit nach dem Laden der Module. Python 3.12.16, NumPy 2.3.5 und SciPy
1.17.0; BLAS und OpenMP waren auf jeweils einen Thread gesetzt.

| Spezifikations-ID | Abgedeckte Eigenschaften |
|---|---|
| KIN-27-01 | Rationale Ränge, sechs Basisprodukte, duale Momententransformation, alle Normalflüsse, physikalische Skalierung |
| KIN-27-02 | Notwendigkeit/Hinreichendheit des Kegels, Eckenmischungen, Boden, degenerierte Faser/Träger, inkompatible höhere Ziele, gemeinsame Projektion |
| OPT-01 | Analytische D2-Lösung, physikalische Einheiten, beide Clips, Nullintervall, exakte globale Minimalität |
| OPT-02 | Gewichtetes Quadratikziel, H-Ableitung/Hesse-Matrix, Null- und Randfälle, unabhängige Populationsraum-Orakel, aktive Budgets, KKT, gemeinsame Trust-Region |
| OPT-03 | Ungültige Basis/Vorschläge, nichtendliche Werte, Fluss- und Konventionsfehler, Fixpunkt, deterministischer Fallback, FP64-Extremwerte, falsche Erfolgscodes |
| OPT-04 | Positivität/Erhaltung/Fixpunkt ohne Kontraktivität; keine unzulässige gekoppelte Stabilitätsbehauptung |

Die Skalierungsregression umfasst 300 D2-Fälle und 28 D3Q27-Fälle mit
Größenordnungen von `10^-250` bis `10^250`, zusätzlich subnormale Werte,
ungleiche Dynamikbereiche und verlorene Bodenabstände. Das sind
Stichprobentests mit festen Seeds, kein Beweis über sämtliche FP64-Eingaben.

## 6. FP64-Befunde und während des Reviews behobene Punkte

Die Ausgabekontrolle prüft die tatsächlichen Populationen nach allen
Rechenoperationen. Individuelles Abschneiden negativer Populationen ist
ausgeschlossen. Bei ausschließlich rundungsbedingter Bodenverletzung
wird der gesamte Nullraumvektor auf einem gemeinsamen Strahl verkürzt;
der direkte maximale Faktor ist
`min(1,min_{delta_i<0}(f_i-eps)/(-delta_i))`, gefolgt von einem Schritt
Richtung null. Anschließend werden alle Zertifikate erneut geprüft.

Im unabhängigen Review wurden insbesondere echte Entropieableitungen
unterhalb der für Kandidaten verwendeten Fortsetzungsschwelle, verlorene
positive Restpopulationen bei der Normalisierung, fälschliche
Degenerationsaussagen bei winzigen positiven Budgets und die Entropiewirkung
der tatsächlichen FP64-Massedrift nachgehärtet. Ein erster numerischer
Orakelvergleich bei aktiven Böden war im Zustand um `4,1e-8` ungenau;
die verfügbare exakte Symmetrielösung wurde als strengeres Orakel ergänzt,
ohne die Toleranz des Tests zu lockern. Die Reviewberichte bewahren diese
Entwicklung und die gezielte Nachprüfung auf.

**Gemessene Maxima in den 160 abschließenden Vergleichsfällen:**

| Größe | Beobachtung | Annahmegrenze |
|---|---:|---:|
| Erhaltungsresidual | `2,220446049250313e-16`, höchstens 1 ULP | `128*ulp(S)` |
| Absolute KKT-Stationarität | `2,7621e-9` | Skalierter Residual höchstens `2e-8` |
| Positiver Rest oberhalb H-Budget null | `8,4516e-15` | Fallbezogene ausgewiesene FP64-Entropietoleranz |
| Ungültige ausgegebene Populationen | 0 | 0 |
| Fallbacks im Vergleich | 0 | Getrennt erfasst, kein Optimizerfolg |

Die kleinen positiven H-Reste werden offen als numerische Residuen
ausgewiesen. Es wird keine exakte bitweise Entropie-Nichtzunahme behauptet.
Die unabhängige rationale Algebra bleibt von diesen numerischen Toleranzen
getrennt.

## 7. Vergleich der klassischen Baselines

Der Vergleich verwendet je acht synthetische Zustände für D2Q9 und D3Q27,
jeweils vier erreichbare Zielmomente und vier bewusst inkompatible zweite
Momente. Jede Basis ist auf `S=1` normiert; der Boden beträgt `1e-7`.
Alle Methoden einer Gruppe erhalten dieselben Populationen, Ziele und
Nebenbedingungen. Die Gruppe nur mit Positivität und die Gruppe zusätzlich
mit H-Budget null werden getrennt ausgewertet. Das ergibt 160 verschiedene
Kombinationen: 32 Basis-Kontrollen und 128 zertifizierte Optima.

S7.1 minimiert den Zielmomentfehler, S7.2 die Entropie, S7.3-L2 addiert
`mu=0.1`, S7.3-H-L2 zusätzlich `lambda=0.02`. Die Ziele sind daher
ausdrücklich verschieden. Alle Fehlerwerte unten sind mittlere lokale
euklidische Zielmomentfehler. Sie sind keine Strömungsfehler.

### Nur Positivität: mittlerer normierter Zielmomentfehler

| Methode | D2Q9 | D3Q27 |
|---|---:|---:|
| S7.0 Basis | 0,623247 | 0,563437 |
| S7.1 Zielprojektion | **0,261110** | **0,292728** |
| S7.2 Entropieminimum | 0,532321 | 0,737131 |
| S7.3-L2 | 0,262385 | 0,297049 |
| S7.3-H-L2 | 0,267408 | 0,305657 |

### Positivität und H-Budget null: mittlerer normierter Zielmomentfehler

| Methode | D2Q9 | D3Q27 |
|---|---:|---:|
| S7.0 Basis | 0,623247 | 0,563437 |
| S7.1 Zielprojektion | **0,284475** | **0,305479** |
| S7.2 Entropieminimum | 0,532321 | 0,737131 |
| S7.3-L2 | 0,285180 | 0,307793 |
| S7.3-H-L2 | 0,286375 | 0,310658 |

Die reine Zielprojektion erreicht unter den jeweils gleichen Bedingungen
den kleinsten lokalen Zielmomentfehler. Das ist bei korrekt gelöstem
konvexem Ziel erwartbar. Die Entropieminimierung reduziert H am stärksten,
kann dabei aber weiter vom vorgegebenen Momentenziel weggehen. Im
unbeschränkten Vergleich treten trotz Entropiestrafe noch positive
H-Änderungen auf, in D3Q27 maximal ungefähr `0,09715`. Erst das explizite
Budget erzwingt die H-Grenze innerhalb der deklarierten FP64-Toleranz.

### Rechenkosten dieses Referenzcodes

Es gab pro Kombination einen Aufwärmaufruf und fünf serielle Messungen;
die folgenden Werte sind Mediane der Fallmediane, einschließlich lokaler
Validierung und Ergebnisaufbereitung. Währenddessen lief keine zweite
Rechnung des Reviewagenten. Sie sind keine C++-, Produktions- oder
NO-Inferenzbenchmarkwerte.

| Verfahren | D2Q9 ohne H-Budget | D3Q27 ohne H-Budget | D2Q9 mit H-Budget 0 | D3Q27 mit H-Budget 0 |
|---|---:|---:|---:|---:|
| S7.0 | 0,008 ms | 0,009 ms | 0,008 ms | 0,009 ms |
| S7.1 | 0,322 ms | 3,194 ms | 3,291 ms | 4,582 ms |
| S7.2 | 0,608 ms | 3,278 ms | 0,628 ms | 3,272 ms |
| S7.3-L2 | 0,283 ms | 1,182 ms | 3,389 ms | 3,891 ms |
| S7.3-H-L2 | 0,487 ms | 3,101 ms | 3,566 ms | 5,204 ms |

Die Anzahl durchlaufener aktiver Mengen hängt vom Fall ab. Daraus erklärt
sich, warum ein regularisierter D3-QP-Fall in diesem kleinen Ensemble
günstiger ausfallen kann als die unregularisierte Enumeration. Eine
allgemeine Laufzeitrangfolge folgt daraus nicht. Rohdaten, CPU-Zeiten,
Statuswerte und Eingaben sind vollständig in den JSON-/CSV-Dateien.

## 8. Anschaulicher Einzelfall

Für `f*=(0.12,0.03,0.02)`, Ziel `Pi_yy=0.08`, `eps=0` und `c=1`:

| Verfahren | Amplitude a | Erreichtes Pi_yy | Zielresidual | Delta H |
|---|---:|---:|---:|---:|
| S7.0 | 0 | 0,05000000 | −0,03000000 | 0 |
| S7.1 | 0,01500000 | 0,08000000 | 0 | +0,00585912 |
| S7.2 | 0,00362669 | 0,05725338 | −0,02274662 | −0,00072527 |
| S7.3-L2 | 0,01463415 | 0,07926829 | −0,00073171 | +0,00545026 |
| S7.3-H-L2 | 0,01419537 | 0,07839073 | −0,00160927 | +0,00497674 |
| S7.1 mit H-Budget 0 | 0,00733907 | 0,06467814 | −0,01532186 | rundungsnah 0 |

Dieser Fall zeigt den Zielkonflikt unmittelbar: Exakte Zieltreue und
Entropie-Nichtzunahme lassen sich für diese Basis und dieses Ziel nicht
gleichzeitig erzielen. Die Grenze ist keine Optimiererschwäche. Das
Diagramm `results/s7_scalar_tradeoff.png` und die SVG-Fassung zeigen die
beiden lokalen Zielfunktionen auf demselben Amplitudenintervall.

## 9. Bedeutung als Baselines für Neural Operators

Ein späterer gelernter Koppler erhält mit diesem Paket eine konkret
prüfbare klassische Vergleichsbasis. Für ein bereits festgelegtes lineares
Momentenziel und dieselben Nebenbedingungen kann ein anderes Verfahren
den globalen konvexen Zielwert des exakten lokalen Optimums nicht
unterschreiten. Ein NO könnte in diesem Szenario beispielsweise dieselbe
Lösung bei geringeren amortisierten Kosten approximieren oder eine gute
Initialisierung liefern. Dann müssen Initialisierung, Zertifizierung,
Fallbackrate und Gesamtkosten gemeinsam gemessen werden.

Eine zweite Forschungsrichtung ist die bessere kausale Schätzung der
Zielmomente aus tatsächlich verfügbaren Daten. Diese ändert jedoch die
Informationsbasis beziehungsweise das Ziel, nicht den Rang des
physikalischen Nullraums. Eine faire Studie benötigt deshalb getrennte
Messgrößen für Zielschätzfehler, unvermeidbare Projektionsverluste,
Optimierungsfehler, Inferenzkosten, Training/Amortisation und am Ende
physikalische Strömungsfehler.

D2Q9 und D3Q27 bleiben getrennte kontrollierte Faktoren: Eine größere
kinetische Geschwindigkeitsmenge ist keine Eigenschaft eines trainierten
Feature-Lifts. Für S7.5 fehlen hier ein kausaler Schätzer und dessen
Präfixtests. Für S7.6 fehlen Modell, Training und Freigabe. Diese Größen
sind in den Rohdaten als nicht gemessen markiert, nicht als null.

## 10. Offene Abnahme und Abschlussentscheidung

**Lokal abgenommen:** exakte D3Q27-Algebra, gemeinsame konvexe Projektion,
analytische D2-Rekonstruktion, Entropieminimum, explizite Budgets,
Trust-Region, numerische KKT-Kontrolle, Gleichgewichtspolicy und
deterministische FP64-Rückfallroute im ausgeführten Testumfang.

**Nicht abgenommen:** gekoppelte FV-LBM-Stabilität, Kollisionsmodell,
Randbehandlung, Transport-/Transferfehler, räumliche oder zeitliche
Konvergenz, Widerstand/Auftrieb/Druck, 3D-Felder und Film. Der exakte
OPT-04-Gegenfall zeigt sogar einen glatten, positiven, konservativen und
gleichgewichtserhaltenden lokalen Vorschlag, der kleine Störungen um den
Faktor vier vergrößert. Die lokalen Garantien ersetzen daher keinen
gekoppelten Stabilitätsnachweis.

Die konkrete Freigabeentscheidung dieses Berichts lautet:
**PASS für den isolierten S7-Referenzprototyp; keine Freigabe von #119,
#120 oder einem CFD-/NO-Pilotlauf.** Das Paket kann als reproduzierbare
klassische Test- und Vergleichsbasis für eine spätere separat autorisierte
Integration verwendet werden.
