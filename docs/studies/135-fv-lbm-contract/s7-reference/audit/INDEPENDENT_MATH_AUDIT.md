# Unabhängige mathematische Gegenprüfung: S7 / KIN-27

Stand: 8. Dezember 2026. Grundlage: die im Paket eingefrorene Spezifikation aus
ARGESIM PR #147, Merge `d3f41d47feb2cb6cd0b1d53920234900520037eb`.
Die Untersuchung betrifft den lokalen Rekonstruktionsvertrag. Sie stellt keine
CFD-Abnahme, gekoppelte Stabilitätsanalyse oder Prüfung der Gates #119/#120 dar.

## Vorgehen und Ergebnis

Die unabhängige Datei `test_kin27_exact.py` verwendet nur Python-Standardbibliothek
und rationale Arithmetik. Sie importiert den FP64-Prototyp bewusst nicht. Die
Momente werden unmittelbar aus den Gitterkoordinaten gebildet. Damit sind die
exakten Orakel unabhängig von der Implementierung des Optimierers.

Der letzte Lauf am 8. Dezember 2026 bestand **13 von 13 Tests**. Er benötigte
0,182 Sekunden im verwendeten Python-3.12-Interpreter. Laufzeiten sind lokale
Beobachtungen und keine allgemeine Leistungszusage.

## 1. Vollständige Momententransformation

Ordnung der neun einlaufenden Richtungen: `(1,y,z)` mit `y,z=-1,0,1`, zuerst y,
dann z als schneller laufender Index. Die neun Momentexponenten sind

`(0,0), (1,0), (0,1), (2,0), (0,2), (1,1), (2,1), (1,2), (2,2)`.

Aus `b0=(0,1,0)`, `b1=(-1,0,1)/2`, `b2=(1,-2,1)/2` folgt die eindimensionale
Dualität `sum_y y^p b_q(y)=delta_pq`. Für die Tensorprodukte liefert sie die
vollständige Identität `M9 T9=I9`. Insbesondere gelten exakt

- Rang der Erhaltungszeilen `(1,y,z)`: 3;
- Rang der sechs Nullraumbasisvektoren: 6;
- `M_conserved N=0`;
- `M_higher N=I6` in der spezifizierten Ordnung.

Die neun Momente bestimmen sämtliche neun einlaufenden Populationen eindeutig.
Ein Ziel für alle sechs höheren Momente ist deshalb genau dann erreichbar, wenn
die dadurch eindeutig rekonstruierte Population den vorgegebenen Boden erfüllt.
Die Realisierbarkeit der ersten drei Momente allein genügt dafür nicht.

## 2. Normalfluss und Geltungsbereich

Für die ausgerichtete Fläche mit Normale `n=±e_x` hat jede veränderte Richtung
denselben Betrag der Normalgeschwindigkeit. Für Populationen in Dichteeinheiten
und Gittergeschwindigkeit `c` sind die geänderten Flusskomponenten

`delta F=(±c sum delta f, ±c² sum delta f,
          ±c² sum y delta f, ±c² sum z delta f)`.

Sie verschwinden für jede der sechs Basisspalten und damit für jede lineare
Kombination. Die Tests setzen diese Korrekturen in einen vollständigen
D3Q27-Zustand ein und lassen die übrigen 18 Populationen unverändert. Drei
rationale Geschwindigkeiten und beide Normalenrichtungen werden geprüft.

Für schiefe Flächen gilt diese Aussage nicht ohne neuen Vertrag: Eine reine
yy-Korrektur verändert bei `n=(1,1,0)` den tangentialen Impulsfluss. Hierzu liegt
ein expliziter Negativtest vor.

## 3. Realisierbarkeit: konstruktiver Notwendigkeits-/Hinreichendkeitsbeweis

Setze `r=S-9 eps`. Notwendig ist

`r>=0, |Ty|<=r, |Tz|<=r`.

Denn nach Abzug des Populationsbodens bleiben nichtnegative Gewichte auf dem
Quadrat `[-1,1]²`, deren Absolutmomente jeweils höchstens ihre Masse betragen.

Für `r>0` ist die Bedingung auch hinreichend. Auf den vier Ecken `(sigma,tau)`
mit `sigma,tau=±1` wähle die Restpopulation

`q_sigma,tau=(r+sigma Ty)(r+tau Tz)/(4r)`.

Alle vier Werte sind nichtnegativ; ihre Summen sind exakt `r,Ty,Tz`. Auf den
anderen fünf Richtungen ist die Restpopulation null. Anschließend wird zu jeder
Population `eps` addiert. Für `r=0` sind notwendigerweise `Ty=Tz=0`; dann ist
`f_i=eps` die eindeutige Lösung.

Die Tests prüfen den konstruktiven Beweis auf einem rationalen Raster mit drei
verschiedenen Böden und die notwendige Bedingung auf 500 deterministischen
positiven Zuständen. Zusätzlich werden die degenerierte Einzelpunktmenge am
Boden, eine Einzelpunktmenge an einer Quadrat-Ecke und ein eindimensionales
Segment auf einer Quadrat-Kante gegen vollständige Vertex-Aufzählung geprüft.

## 4. Explizites Gegenbeispiel für unabhängiges Amplituden-Clipping

Für `f_i*=1`, `eps=0` sind die Korrekturen `a_yy=1` und `a_zz=1` einzeln
zulässig. Zusammen führen sie aber in der mittleren Richtung `(y,z)=(0,0)` zu
`1-1-1=-1`.

Setzt man das Rohziel

`a_raw=(1,1,0,0,0,0)`

und die euklidische Metrik im spezifizierten Amplitudenraum, lautet die exakte
gemeinsame Projektion

`a_opt=(2/3,2/3,0,0,0,1/3)`.

Damit bewegt sich auch das gemischte vierte Moment. Das gehört zur Lösung des
definierten gemeinsamen Optimierungsproblems. Es wäre nicht richtig, nur die
beiden ersten Komponenten getrennt zu begrenzen.

Für `J=||a-a_raw||²` ist der einzige notwendige positive Dualmultiplikator
`lambda_center=2/3`; er erfüllt mit `f_center=0`

`grad J-N_center^T lambda_center=0`, `lambda_center>=0`,
`lambda_center f_center=0`.

Der minimale Zielfunktionswert ist `1/3`. Bei der Konvention `J=||a-a_raw||²/2`
halbiert sich der Dualmultiplikator. Eine andere positiv definite Metrik erzeugt
im Allgemeinen eine andere Projektion; die Metrik muss deshalb zur Aussage
gehören.

Das Orakel zählt alle zulässigen Populationsecken auf: Wegen dreier unabhängiger
Gleichungen hat jede Ecke höchstens drei Restpopulationen oberhalb des Bodens.
Für jede Kombination aus einer, zwei oder drei Richtungen wird das kleine
rationale Gleichungssystem gelöst. Die Variationsungleichung

`grad J(a_opt) dot (a_vertex-a_opt)>=0`

gilt an sämtlichen Ecken. Wegen Konvexität gilt sie damit überall im Polytope;
dies ist ein globaler Optimalitätsnachweis und kein Vergleich auf einem
zufälligen oder diskreten Amplitudenraster.

## 5. KKT-, Entropie- und Fixpunktfälle

Für das glatte Innenraumproblem mit

`J=||B(f*+Na)-b||_W² + lambda_H H(f*+Na) + mu||a||²`

und Bodenrestriktionen `eps-f*-Na<=0` sowie Entropiebudget
`H(f*+Na)-H(f*)-eta_H<=0` lautet die Stationarität

`grad J - N^T alpha + beta grad_a H = 0`,

mit nichtnegativen `alpha,beta`, primaler Zulässigkeit und beiden
Komplementaritätsbedingungen. Ein Entropiepenalty allein erzwingt kein Budget.

**Ausnahme ohne Constraint Qualification:** Ist `eta_H=0` und `f*` bereits das
Entropieminimum seiner Momentenfaser, ist die zulässige Sublevelmenge ein
Einzelpunkt. Zugleich kann `grad_a H=0` gelten. Für ein widersprechendes Ziel mit
`grad J!=0` existiert dann kein endlicher Standard-KKT-Multiplikator. Beispiel:
D2Q9 `f*=w=(4,1,1)`, `N=(-2,1,1)`, `J=(2a-1)²`. Bei `a=0` sind
`H'=0`, `H''=3>0`, aber `J'=-4`. Die Gleichung `-4+beta*0=0` ist unlösbar.
Ein exakter Degenerationsnachweis ersetzt hier die gewöhnliche KKT-Prüfung.

**Nullpopulationen:** `0 log 0=0` definiert den Entropiewert stetig, aber nicht
eine endliche Entropieableitung. Bei erzwungenen Nullen muss entweder auf den
positiven Träger reduziert oder der degenerierte Fall ausdrücklich behandelt
werden. Ein Aufruf von `log(0)` oder ein stilles Ersetzen durch einen anderen
Boden verändert sonst Problem oder Ergebnis.

**Akzeptiertes Gleichgewicht:** Der explizite Bypass `a=0` ist eine
Vertragsentscheidung. Bei widersprechendem Ziel ist das im Allgemeinen nicht
das Minimum des Problems ohne diese zusätzliche Fixpunktregel. Der Status
muss die Fixpunktregel benennen und darf keinen unzutreffenden KKT-Nachweis für
das ursprüngliche Zielproblem behaupten. Das Gleichgewicht muss vom Aufrufer
als akzeptiert bestimmt sein; die Entropieminimierung darf nicht stillschweigend
das physikalische Gleichgewichtsmodell neu definieren.

**Fallback:** Nur ein vorher validierter klassischer Zustand erlaubt `a=0` als
sicheren Fallback. Falsche Flusskonvention, Druckeichung, Kraftzeitlage,
nichtendliche Populationen oder ein verletzter Boden müssen vor der Optimierung
als ungültiger Basisschritt abgewiesen werden. Für Rundungsprobleme gilt: keine
einzelne Population abschneiden; stattdessen eine konservative Korrektur oder
den vollständigen klassischen Zustand zurückgeben und den Status protokollieren.

## 6. Aussagegrenzen

Die lokalen Erhaltungs- und Positivitätseigenschaften sind keine hinreichende
gekoppelte Stabilitätsbedingung. Auch ein perfekter lokaler Zielfunktionswert
misst keine Strömungsfeldgenauigkeit. S7.4 verändert den diskreten
Geschwindigkeitssatz und muss bei späteren Vergleichen als eigener Faktor
behandelt werden. Ein Vergleich mit Neural Operators darf die gleiche
Zieldefinition, kausale Information, Zulässigkeitsmenge und Abnahme verwenden;
Trainingskosten, Inferenz, Optimierung und Fallback müssen getrennt bleiben.

Ein zusätzlicher exakter OPT-04-Test zeigt das auch für einen glatten,
gleichgewichtserhaltenden lokalen Vorschlag: Sei `f_eq=(1,...,1)` und
`f*=f_eq+delta N_yy`. Die Korrektur `a_yy=3 delta` erzeugt
`f_new=f_eq+4 delta N_yy`. Für `delta=1/10^6` bleiben alle Populationen positiv,
Erhaltungsgrößen und Normalflüsse gleich, und das exakte Gleichgewicht bleibt
Fixpunkt. Der Abstand zum Gleichgewicht wächst aber um Faktor vier. Dieser
Test behauptet keine Entropiebudget-Erfüllung und weist gerade darauf hin, dass
die genannten Eigenschaften allein keine Kontraktion ergeben.

Die vorliegenden Tests öffnen weder das 2D-Gate #119 noch das 3D-/Film-Gate
#120. Für S7.5/S7.6 sind keine neuen Daten oder trainierten Modelle entstanden.
