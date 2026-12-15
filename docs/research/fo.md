# Forschungsfragen nach v12 | QSS, SciML und Ortsdiskretisierung

**Wo steckt ein eigener wissenschaftlicher Beitrag?** Am besten belegt sind
Vergleiche, bei denen genau eine Entscheidung variiert. Welche Messung fehlt?
Welche lokale Rechnung verbessert die Zielgroesse? Was kann ein Modell aus
seinen Eingaben prinzipiell erkennen?

| Thema | Im Projekt belegt | Offene Forschungsfrage |
| --- | --- | --- |
| [SciML und Messplanung](#1-sciml-und-messplanung) | 352 Szenarien mit einer exakt berechneten Vergleichsstrategie | Wann lohnt Lernen gegen eine einfache Regel? |
| [Ortsdiskretisierung](#2-ortsdiskretisierung) | Kraftquadratur auf denselben Feldern und Freiheitsgrade an der FV-LBM-Grenze | Wie viel Fehler entsteht beim Auswerten oder Koppeln? |
| [Neuer Versuchsvorschlag](#3-welche-zellflaeche-lohnt-die-nachrechnung) | Exakte Rechnung mit vier Zellen in dieser Notiz | Welchen unsicheren Flaechenfluss sollte man zuerst nachrechnen? |
| [GINO](#4-gino-zwei-kreise-mit-denselben-sensoren) | Scharfe Fehlerschranke und Gegenprobe am Eingabepfad | Wie viel Geometrieinformation erreicht das Netz? |
| [QSS](#5-qss-verfahren-und-eigene-varianten) | Eigene Implementierungen, Testreihen und ein nichtmonotoner Horizonttest | Wann verliert die Bisektion einen zulaessigen Bereich? |
| [PDES und Lookahead](#6-pdes-und-lookahead-aus-modellwissen) | Gegenbeispiel fuer QSS1 bis QSS3 und Berechnung mit vorgegebenen Schranken | Was kann die Modellierungsebene pro Ausgang beweisen? |
| [Prioritaeten](#7-was-sich-als-eigenstaendige-arbeit-lohnt) | Stand und Grenzen der Belege | Welche Aussage ist als naechstes pruefbar? |

**Leseschluessel.** Diese Notiz betrachtet den [Quellstand von PR 152](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/tree/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc)
mit Commit `85cf1d3aaa46f7fa318cf74d5202d52e379e77dc` und Tree
`c31645782df1259b3e937b6ed3d13096bcd06b33`. Die Links auf Buch und Code
beziehen sich auf diesen Stand. Die Beispiele mit Projektimporten sind in
einer Umgebung dieses Commits aus dem Projektverzeichnis auszufuehren.
Jeder Python-Block steht fuer sich. Fuer die Gegenproben wurden keine Modelle
trainiert. Archivzahlen sind abgelesene oder aus vorhandenen Daten neu
ausgezaehlte Werte. Sie sind keine neuen Laufzeitmessungen.

**Was bedeutet hier "eigen"?** Eine im Projekt entwickelte Variante, ein
Versuchsaufbau und ein mathematisches Gegenbeispiel sind verschiedene Beitraege.
Teile der Ergebnisse sind bereits im [oeffentlichen Buchstand v11.1][public]
zugaenglich, etwa die [Summen der Messplanung][vatlas] und die
[Saitenversuche][vsaite]. Bei der gezielten Suche nach Projektnamen, Autor und
Versuchsbezeichnungen liess sich fuer die unten herausgestellten Einzelversuche
keine separate Fachpublikation sicher zuordnen. Das begruendet weder eine
weltweite Erstbeschreibung noch die Behauptung, das Material sei unveroeffentlicht.
Diese Notiz und die Vorschlaege sind unabhaengig von der Freigabe von v12.

## 1. SciML und Messplanung

### Wo wird SciML eingesetzt und mit welchem Erfolg?

Ein Entwurfsteam will in einer Minute wissen, welche Dachlinie weniger
Luftwiderstand verspricht. Fuer die Freigabe des Fahrzeugs muss es wissen,
wie genau der Widerstandsbeiwert stimmt. Fuer diese beiden Entscheidungen
braucht es unterschiedliche Nachweise.

Scientific Machine Learning (SciML) umfasst hier auch gelernte Teilmodelle
und Ersatzmodelle. Neuronale Operatoren (NOs) bilden Funktionen auf
Funktionen ab, etwa einen Wellenverlauf auf die Bewegung eines Schwimmkoerpers.
Die folgenden Ergebnisse stammen aus den verlinkten Quellen. Stand der
Auswertung ist der 15. Dezember 2026.

RMSE bezeichnet die Wurzel des mittleren quadratischen Fehlers.

#### Was wird in der Praxis genutzt?

| Anwender und Aufgabe | Was gelang? | Wo endet der Nachweis? |
| --- | --- | --- |
| [ECMWF, Wettervorhersage mit AIFS][ecifs] | Seit dem 25. Februar 2025 erstellt das Zentrum KI-Prognosen parallel zum physikbasierten IFS. Bei der Einfuehrung meldete es fuer mehrere Guetemasse Verbesserungen bis zu 20 %, darunter bei Zugbahnen tropischer Wirbelstuerme. | Im Betrieb erprobt. Die 20 % gelten fuer einzelne Vergleiche. |
| [ECMWF, FourCastNet von NVIDIA][ecflab] | Anfang 2026 liefen zweimal taeglich experimentelle Prognosen. [FourCastNetv2-small][ecfarch] nutzt sphaerische Fourier-Operatoren (SFNO). | Das Zentrum beschloss, die externen Echtzeitlaeufe mit IFS 50r1 einzustellen. Fuer FourCastNet selbst war der Einfluss der neuen Anfangsdaten weitgehend neutral. Neuere Modelle standen zur Verfuegung. |
| [General Motors, virtueller Windkanal][gmworkflow] | Laut GM schaetzen Designer den Luftwiderstand direkt im Entwurfswerkzeug ab. Im gezeigten Beispiel lag das Ergebnis in weniger als einer Minute vor. GM trainierte mit eigenen Stroemungssimulationen (CFD). | Die Genauigkeit bleibt offen. Ob das Werkzeug den unten untersuchten Operator DoMINO verwendet, geht aus dem Bericht nicht hervor. |
| [OpenSwells, Wellenvorhersage mit SFNO][opwaves] | Nutzer koennen SFNO auswaehlen. Der Betreiber verglich vier Vorhersagelaeufe aus dem Fruehjahr 2024 mit Messungen an 40 Bojen. Der RMSE der signifikanten Wellenhoehe lag bei 0,459 m fuer SFNO v2 und 0,305 m fuer NOAA GFS-Wave. | GFS-Wave blieb die Voreinstellung. Die Stichproben unterscheiden sich (2 357 und 2 771 Paare). Fuer einen fairen Vergleich muessen Bojen und Zeitpunkte uebereinstimmen. |

#### Was zeigen Laborversuche und Felddaten?

**Wellenenergie mit DeepONet.** Die Universitaeten Warwick und Plymouth
prueften die Bewegung eines zweiteiligen Wellenenergiewandlers in neuen
Wellenkanalversuchen. Vier Seegaenge und drei Bewegungsgroessen ergaben
zwoelf Vergleiche. Der auf die jeweilige Spannweite normierte RMSE von
DeepONet lag zwischen 2,9 und 6,3 %. In **sieben von zwoelf** Zeilen
lieferte DeepONet den kleinsten Fehler unter sechs Verfahren. Diese eigene
Auszaehlung aus [Zhang et al., Tabelle 4][wavewec] verwendet die RMSE-Werte
in Metern bzw. Grad vor der Rundung auf Prozent. Im dritten Seegang lag
DeepONet bei allen drei Bewegungsgroessen hinter mindestens einer Alternative.
Fuer die Auslegung entscheidet daher auch, welcher Seegang zu erwarten ist.

**Mikroseismik mit dem Quake Neural Operator (QNO).** Hongyu Sun wertete
zehn Tage Messdaten aus dem kalifornischen Geothermiefeld The Geysers
aus. Bei einer Erkennungsschwelle von 0,6 meldete das Modell 10 167
Ereigniskandidaten. Der Katalog des Northern California Earthquake Data
Center enthielt 874 Ereignisse im selben Zeitraum. Die [Studie][seismic]
zeigt, wie man weitere schwache Signale zur Pruefung finden kann. Die
wahre Ereigniszahl ist unbekannt. Aus der Anzahl der Meldungen allein
folgt keine Trefferquote.

#### Wie gut ersetzen die Modelle aufwendige Simulationen?

| Studie und Zielgroesse | Ergebnis gegen die jeweilige Referenz | Was laesst sich damit entscheiden? |
| --- | --- | --- |
| Stanford, [Nested Fourier Neural Operator fuer geologische CO2-Speicherung][ccstest] | Im Test betrug der mittlere Gassaettigungsfehler 1,8 % und der relative Fehler des Druckanstiegs 0,5 %. Eine Vorhersage dauerte [25 bis 85 ms][ccstime]. Die Autoren berichten je nach Bohrlochzahl eine 400 000- bis 700 000-fache Beschleunigung gegenueber ECLIPSE. | Viele Injektionsvarianten lassen sich im untersuchten Bereich vorsortieren. Die Zahlen vergleichen Modellabfragen mit Simulationen. Ein neuer Standort erfordert eine Validierung mit Messdaten. |
| [Li et al., GINO fuer Fahrzeugumstroemung][ginoahmed] | Am Ahmed-Koerper betrug der Druckfeldfehler 8,31 %. Fuer den Widerstandsbeiwert berichten die Autoren eine 26 000-fache Beschleunigung im Vergleich mit OpenFOAM auf GPUs. | Feldfehler und Rechenzeit gehoeren zu verschiedenen Zielgroessen. Der lokale GINO muss seine Geometrieabhaengigkeit separat zeigen (Abschnitt 4). |
| [GM und NVIDIA, DoMINO fuer SUV-Geometrien][domino] | Die Studie nutzt CFD-Simulationen von 102 Geometrievarianten bei 38,89 m/s und festen Randbedingungen. Der Operator liefert Druck- und Stroemungsfelder zur Kraftschaetzung. | Der Versuch stuetzt die Vorauswahl innerhalb der untersuchten Variantenfamilie. Fuer Seitenwind oder andere Anstroemgeschwindigkeiten braucht es eigene Tests. |
| [RRTMGP-NN 2.0 im ECMWF-Modell][gasopt] | Ein Netz berechnet optische Gaseigenschaften. Die Strahlungstransportgleichungen bleiben erhalten. Die Gasoptik wurde fast dreimal so schnell, das Strahlungsmodul ecRad um Faktor 1,5. | Ein gelernter Teilschritt kann sich lohnen. Fuer den Gewinn der gesamten Wettervorhersage muss man den vollstaendigen Lauf messen. |
| [Mamud et al., physikinformierte Netze (PINNs) fuer Grundwasser][masspinn] | Bei eindimensionaler gesaettigter Stroemung in homogenen und heterogenen Medien wiesen die untersuchten PINNs groessere lokale und globale Massenbilanzfehler auf als die Finite-Volumen-Referenz. | Ist Massenerhaltung ausschlaggebend, muss die Bilanz auch bei kleinem Trainingsfehler direkt geprueft werden. |

#### Wie wuerde man einen Einsatz in ARGESIM beurteilen?

1. **Ziel festlegen.** Fuer die Vorauswahl entscheidet die Rangfolge der
   Varianten. Fuer eine Auslegung zaehlt der Fehler der konkreten Kraft,
   Temperatur oder Flussgroesse in ihrer physikalischen Einheit.
2. **Physik unabhaengig pruefen.** Randwerte, lokale und globale Bilanzen
   und gegebenenfalls Stabilitaet ueber viele Schritte getrennt messen.
   Beim [Waermestab aus Aufgabe 160][sciissue] stimmen die Gesamtbilanz
   und alle Temperaturproben, waehrend beide Randfluesse bei der
   konstruierten Gegenprobe um jeweils 100 % falsch sind.
3. **Einsatzbereich testen.** Ganze Geometrien und Stroemungsregime
   zurueckhalten. Den Wechsel von ruhiger zu stark veraenderlicher
   Stroemung einschliessen. Zaehlen, wie oft das Modell eine unbrauchbare
   Vorhersage akzeptiert und wann der klassische Loeser uebernimmt.
4. **Kosten bei gleichem Fehlerbudget vergleichen.** Bei vielen aehnlichen
   Anfragen koennen sich Datenerzeugung und Training amortisieren. Bei
   wenigen Anfragen, teurer Kontrolle oder haeufigem Rueckfall kann ein
   direkter klassischer Lauf guenstiger sein. Die Gesamtzeit entscheidet.

Das Ergebnis fuer jede Aufgabe sollte angeben, welche Vorhersage man
direkt verwenden kann, welche eine Nachrechnung braucht und wann man
gleich klassisch rechnet.

### Wie viele Messungen braucht eine verlaessliche Entscheidung?

Ein Sensor in der Mitte eines Stabs mit festen Randwerten sieht die Mode
$\sin(2\pi x/L)$ zu keiner Zeit. Ein Sensor bei $L/4$ sieht sie mit Faktor
eins. Eine feinere Zeitintegration kann die Information des zweiten Sensors
nicht ersetzen. Das [Buchbeispiel][fragen] fuehrt zu einem testbaren Kriterium.

Fuer alle noch moeglichen Szenarien mit demselben Messcode bilde je Ziel
das Intervall $[L_j,U_j]$. Der Mittelpunkt minimiert den groessten absoluten
Fehler. Bei einem Budget $b_j$ darf man stoppen, wenn $U_j-L_j\leq 2b_j$
fuer jedes Ziel gilt und die Ereignisklasse eindeutig ist. Bleiben selbst
nach allen erlaubten Messungen zwei unvereinbare Ziele ununterscheidbar,
kann keine deterministische Auswertung den Vertrag fuer beide garantieren.
Das ist auch der Kern des Kreisbeispiels in Abschnitt 4. [Herleitung in III.1][stop]

Im [Transferatlas][atlas] ergeben sich fuer **27 endliche Aufgaben mit
352 Szenarien** folgende Summen der Messungen. Pro Aufgabe gilt die Variante
`Ergaenzt`, soweit vorhanden (C01, C02, C03 und C13), sonst `Basis`.
Die kontinuierliche Brunnenaufgabe C19R wird separat ausgewertet.

| Auswahl der naechsten Messung | Ablesungen | Mehr als das Optimum |
| --- | ---: | ---: |
| Chronologische Reihenfolge | 1 014 | 486 |
| Gelernte Strategie | 538 | 10 |
| Gierige Strategie | 535 | 7 |
| Dynamische Programmierung | 528 | 0 |

Die [dynamische Programmierung][dp] minimiert hier die mittlere Zahl bei
gleichem Gewicht je Szenario, zeitlich zulaessigen Folgekanaelen und der
vorgegebenen Regel fuer verbleibende Sensorsignaturen. Eine Minimierung des
schlechtesten Pfades ist eine andere Aufgabe. Der interessante Befund ist der
kleine Abstand zur einfacheren gierigen Regel. Die Regel fuer Signaturen
bewahrt beim Ueberspringen eines Kanals jede bisher moegliche Unterscheidung,
auch wenn zwei Szenarien spaeter dasselbe zulaessige Stoppblatt teilen
duerften. Die gelernte Auswahl benoetigt
im Archiv drei Ablesungen mehr. Fuer einen neuen Vergleich sollte man ganze
Aufgabenfamilien zurueckhalten und Kosten je Kanal, Fehlfreigaben, offene
Faelle sowie Rechenzeit gemeinsam berichten.

### Ein guter Pruefer kann billiger sein als ein gelerntes Modell

Beim [Saitenversuch aus III.9][saite] beurteilt ein dualer Vektor, wie
stark der Restfehler einer Rechnung die gesuchte Groesse beeinflusst.
Die [432 archivierten Auftraege][entsch] umfassen 81, 161 und 501 Knoten.

| Pruefung | Sofort entschieden | Erforderliche Bandloesungen |
| --- | ---: | ---: |
| Nullvektor | 0 | 420 |
| Gelernter Vektor mit Korrektur | 130 | 106 |
| Analytischer Chebyshev-Ansatz | 171 | 33 |

Die Spalten zaehlen verschiedene Aktionen. Zwischen beiden liegen weitere
Pruef- oder Verfeinerungsschritte. In der [separaten Zeitmessung][zeiten]
auf 26 Auftraegen benoetigte der Hybrid im Median 1,985 ms je Anfrage
und die direkte Bandloesung 0,567 ms. Weniger Bandloesungen allein belegen keinen Zeitgewinn.
Bei 486 Brunnenfaellen lagen die mittleren Aktionskosten der gelernten
Strategie bei 17,6646 und der Intervallstrategie bei 17,3189. Diese Kosten
haben keine Zeiteinheit. Im verschaerften Test blieben 121 von 162 Faellen
mehrdeutig. Fuer eine praktische Entscheidung zaehlt, ob eine weitere
Messung, eine genauere Rechnung oder der klassische Loeser das Problem loest.

### Wie oft musste das klassische Verfahren uebernehmen?

Bei der [Kranregelung C13][c13] diente ein gezielt falsch parametriertes
lineares Ersatzmodell zur Pruefung der Umschaltung. Der beobachtete maximale
Pendelwinkel fiel mit Rueckfall von 2,163 auf 0,210 rad. Dabei entfielen
217 Takte einschliesslich des Umschalttakts auf den klassischen Regler.
Die Schwelle haengt von den Einheiten der Zustaende ab. Der Versuch prueft
die Umschaltung, eine Aussage ueber ein trainiertes Netz laesst er offen.
Bei [C15][saite] mit verdreifachter Austauschrate uebernahm die klassische
Rechnung 2 872 von 2 880 Schritten. Der Hybrid benoetigte 74,49 ms, die
abgesicherte klassische Rechnung 51,83 ms. In beiden Faellen ist der Anteil
der tatsaechlich genutzten Vorschlaege eine eigene Messgroesse.

### Was lernt der Operator?

Der [archivierte M4-Vergleich][m4] fuer zwei gekoppelte Diffusionsfelder
auf einem $13\times13$-Gitter berichtet die folgenden Mittelwerte ueber
zwei Seeds. Die Zahlen beziehen sich nur auf diese Aufgabe und Aufloesung.

| Verfahren | Freie Parameter | Relativer Feldfehler in der L2-Norm |
| --- | ---: | ---: |
| DST-Strang | 0 | 1,276 % |
| `ModalPhysicsOperator` | 3 | 3,198 % |
| `HybridCorrectedSolver` | 19 066 | 0,607 % |
| FNO2d | 29 752 | 20,498 % |

Der [modale Ansatz][modal] verwendet eine feste Sinusbasis und die
Matrixexponentialfunktion fuer jede Mode. Er lernt drei Koeffizienten.
Der Hybrid korrigiert eine physikalische Vorhersage mit einem gelernten
Rest. Im Archiv erzielt er den kleinsten Fehler dieser vier, braucht aber
0,577 ms je Profil gegenueber 0,165 ms fuer DST-Strang. Die duale Pruefung
aus dem Saitenversuch gehoert zu einem eigenen Experiment.

**Naechster Test.** Die Materialkoeffizienten raeumlich variieren, so dass
die Moden koppeln. Ganze Materialfelder fuer den Test zurueckhalten.
Gegen einen klassischen Loeser und eine rein analytische Korrektur auf
demselben Gitter vergleichen. Die Zielgroesse, die Bilanz und die Gesamtzeit
einschliesslich Pruefung, Rueckfall und Trainingsvorlauf getrennt ausweisen.
Die [offenen Fragen in III.12][fragen] motivieren diesen Versuch.

## 2. Ortsdiskretisierung

Die [raumdiskreten Grundverfahren in Band I][raum1], die [Loeser in Band II][raum2]
und der [C19R-Aufbau][c19] greifen auf etablierte Differenzen, finite Volumen,
finite Elemente und Gitter-Boltzmann-Verfahren zurueck. In den geprueften
Passagen findet sich kein belastbarer Prioritaetsbeleg fuer eine eigene
allgemeine Raumdiskretisierung. Drei konkrete Ergebnisse verdienen eine
getrennte Betrachtung.

### Gleiche Stroemung, andere Kraft

Beim [2D3-L1-Zylindervergleich][kraft] wurden dieselben **12 800**
Stroemungszustaende einmal mit einem und einmal mit vier Gausspunkten pro
Randkante ausgewertet. Netz, Zeitpunkte, Randbedingungen und Felder waren
gleich. Der Druckanteil blieb bis auf Rundung gleich. Die Differenz entstand
bei der Integration der viskosen Wandkraft. Die [Quellaenderung in FeatFlow2][feat]
und der [Projektvergleich][i119] erlauben es, die Ursache einzugrenzen.

G1 dient fuer diesen Aufbau zur Regression gegen das Archiv, G4 als gemeinsame
diskrete Vergleichsregel. G4 ist keine exakte Kontinuumsloesung. Fuer einen
neuen Vergleich sollte man erst die Quadratur bei festem Feld und danach das
Netz bei fester Quadratur variieren. Die [dreidimensionale Spiegelprobe][spiegel]
zeigt eine weitere Grenze. Symmetrie kann stimmen, obwohl das Vorzeichen
des Auftriebs gegenueber der Referenz falsch ist.

### Welche Information fehlt an einer FV-LBM-Grenze?

Ein Finite-Volumen-Verfahren (FV) uebergibt Bilanzgroessen. Das
Gitter-Boltzmann-Verfahren (LBM) benoetigt richtungsabhaengige Populationen.
Fuer die drei einlaufenden Richtungen $(1,0),(1,1),(1,-1)$ einer achsenparallelen
D2Q9-Grenze setze $\delta f=(-2a,a,a)$. Die Summe und beide Impulsaenderungen
verschwinden. Das zweite Quermoment aendert sich dagegen um $2a$.
Fuer die Ausgangswerte $(f_0,f_+,f_-)$ und eine Untergrenze $\epsilon$
fuer jede Population bleibt genau der Bereich

$$
\epsilon-\min(f_+,f_-)\le a\le (f_0-\epsilon)/2.
$$

Ein leeres Intervall schliesst eine solche Korrektur aus. Die [Studie zu
Aufgabe 135][lift] beschreibt auch die zwei freien Richtungen fuer D3Q19
und sechs fuer D3Q27 bei entsprechend ausgerichteter ebener Schnittstelle.
Gemeinsame Schranken erfordern eine gemeinsame Wahl der Amplituden.

Eine interessante Variante laesst das Netz nur den freien Anteil vorschlagen.
Eine Projektion achtet auf die zulaessigen Populationen. Der massgebliche
Vergleich umfasst eine klassische Rekonstruktion, eine freie gelernte
Rekonstruktion und eine auf den Nullraum beschraenkte Korrektur.
Vorarbeiten zur [gelernten Schnittstellenkopplung][pawar] und die
[Projektbibliografie][fvlit] gehoeren dabei zum Vergleich. Die
[S7-Rekonstruktion][s7] untersucht die lokale Aufgabe. Fuer die gekoppelte
Rechnung sind ein gemeinsamer, in Raum und Zeit integrierter Fluss, die
Position im Kollisions- und Streamingablauf, Druckbezug, Positivitaet,
Langzeitstabilitaet und der Fehler der Zielgroesse separat zu pruefen.

### Warum das Mischen zweier guter Felder scheitern kann

Fuer zwei divergenzfreie Felder hat die ortsabhaengige Mischung
$u=\gamma u_1+(1-\gamma)u_2$ die Divergenz
$\nabla\gamma\cdot(u_1-u_2)$. Auf dem Einheitsquadrat liefern
$\gamma=x$, $u_1=(1,0)$ und $u_2=(0,0)$ den Wert eins. Die
[Produktregel aus III.9][mix] gibt einen einfachen Test fuer gelernte
lokale Gewichte. Fuer ein FV-Modell bietet sich deshalb an, pro innerer
Flaeche genau einen Fluss zu verwenden und ihn mit entgegengesetztem
Vorzeichen in die beiden Bilanzen einzutragen. Das sichert die gegenseitige
Aufhebung innerer Beitraege. Die lokale Loesungsqualitaet bleibt zu messen.

## 3. Welche Zellflaeche lohnt die Nachrechnung?

**Vorschlag fuer eine neue ARGESIM-Studie.** Ein Modell sagt Korrekturen
innerer Flaechenfluesse voraus. Das Rechenbudget reicht fuer eine einzige
genaue lokale Nachrechnung. Wie sollte man diese Flaeche waehlen, wenn nur
die Temperatur an einem Sensor zaehlt?

[Gelerntes Diskretisieren][barsinai], [zielorientierte Fehlerschaetzung][oden]
und [adaptive Modellwahl][modeladapt] haben Vorlaeufer. Der Vorschlag
kombiniert sie zu einer pruefbaren Entscheidung mit bekanntem Optimum.
Die folgende Rechnung ist eine Herleitung fuer diese Notiz. Sie enthaelt
weder ein trainiertes Modell noch einen Prioritaetsanspruch.

### Exakte Regel unter klaren Voraussetzungen

Sei $K$ eine feste invertierbare diskrete Matrix. Die Bilanzen sind ueber
Kontrollvolumina integriert. Die Spalte $B_e=e_i-e_j$ der Inzidenzmatrix
traegt einen orientierten Fluss in zwei Nachbarzellen ein. Die
Referenzkorrektur $f$ und der Vorschlag $\hat f$ veraendern nur die rechte
Seite. Fuer die lineare Zielgroesse $J(u)=\ell^\top u$ gilt

$$
Ku=b+Bf,\qquad K\hat u=b+B\hat f,\qquad K^\top z=\ell.
$$

Mit $\delta_e=f_e-\hat f_e$ folgt durch Multiplikation mit $z^\top$

$$
J(u)-J(\hat u)=z^\top B\delta=\sum_{e=(i,j)}(z_i-z_j)\delta_e.
$$

Gelten die Grenzen $|\delta_e|\le r_e$, so ist der groesste absolute Fehler
ueber das kartesische Produkt dieser Intervalle

$$
E=\sum_{e=(i,j)} r_e |z_i-z_j|.
$$

Die Dreiecksungleichung gibt die obere Grenze. Die Wahl
$\delta_e=r_e\,\mathrm{sign}(z_i-z_j)$ erreicht sie. Das ist eine Aussage
ueber die erlaubte Menge, ohne statistische Unabhaengigkeit vorauszusetzen.
Bei gleichen Kosten und vollstaendiger Beseitigung genau einer Unsicherheit
senkt die Flaeche mit dem groessten Summanden die Schranke am meisten.
Fuer eine garantierte Restunsicherheit $r'_e$ ersetzt man $r_e$ bei der
Auswahl durch $r_e-r'_e$, sofern alle anderen Grenzen unveraendert bleiben.

### Vier innere Kontrollvolumina, ein Sensor

Ein eindimensionales Waermeleitungsmodell mit Einheitsleitwerten und festen
Randwerten hat $K=\mathrm{tridiag}(-1,2,-1)$ der Groesse vier. Fuer den
Sensor $J=u_2$ loest $z=(3,6,4,2)^\top/5$ die duale Gleichung.
Die Zahlen sind dimensionslos.

| Flaeche | Unsicherheitsradius | Betrag des dualen Sprungs | Beitrag zu E | E nach genauer Nachrechnung |
| --- | ---: | ---: | ---: | ---: |
| 1 zu 2 | 3/4 | 3/5 | 9/20 | 1/2 |
| 2 zu 3 | 1 | 2/5 | 2/5 | 11/20 |
| 3 zu 4 | 1/4 | 2/5 | 1/10 | 17/20 |

Vor der Nachrechnung ist $E=19/20$. Die groesste lokale Unsicherheit liegt
zwischen Zelle 2 und 3. Ihre Beseitigung reicht bei einem Budget von
$13/25=0{,}52$ mit einem Rest von $0{,}55$ nicht aus. Die Flaeche zwischen
1 und 2 bringt den Rest dagegen auf $0{,}50$. Die Auswahl entscheidet hier
darueber, ob eine einzige Nachrechnung das Budget erreicht.

<details>
<summary>Offline-Test mit exakten Bruechen und allen acht Vorzeichenkombinationen</summary>

Der Test berechnet den Sensorfehler unabhaengig vom dualen Ausdruck aus
der Rekursion der primalen tridiagonalen Gleichung. Er benoetigt nur Python.

```python
from fractions import Fraction as F
from itertools import product

z = [F(n, 5) for n in (3, 6, 4, 2)]
p = [0] + z + [0]
assert [2*p[i] - p[i-1] - p[i+1] for i in range(1, 5)] == [0, 1, 0, 0]
r = [F(3, 4), F(1), F(1, 4)]
c = [r[i]*(z[i]-z[i+1]) for i in range(3)]

def worst(skip=None):
    vals = []
    for signs in product((-1, 1), repeat=3):
        a, b, d = [0 if i == skip else s*r[i] for i, s in enumerate(signs)]
        rhs = [a, b-a, d-b, -d]
        assert sum(rhs) == 0
        # Use the tridiagonal recurrence with delta_u[0]=0.
        # The right endpoint delta_u[5]=0 fixes delta_u[1].
        first = sum((4-i)*v for i, v in enumerate(rhs))/5
        second = 2*first - rhs[0]
        vals.append(abs(second))
    return max(vals)

assert list(map(abs, c)) == [F(9, 20), F(2, 5), F(1, 10)]
assert worst() == sum(map(abs, c)) == F(19, 20)
assert [worst(i) for i in range(3)] == [F(1, 2), F(11, 20), F(17, 20)]
assert worst(0) < F(13, 25) < worst(1)
```

</details>

### Was die Regel falsifizieren oder einschraenken kann

- **Gekoppelte Fehler.** Fuer $\delta=L\eta$ und $|\eta_k|\le 1$ ist die
  scharfe Grenze $\|L^\top B^\top z\|_1$. Ein reiner Umlauffluss auf einem
  geschlossenen Zellring hat $BL=0$ und damit gar keinen Einfluss.
  Unabhaengig angesetzte Flaechenintervalle koennen hier beliebig viel
  unnoetige Arbeit ausloesen. Dies ist ein gezielter Negativtest.
- **Unbekannte Grenzen.** Eine vorhergesagte Streuung ist keine garantierte
  Fehlergrenze. Ohne bewiesene Einschliessung bleibt die Auswahl eine
  Heuristik. Dann muessen beobachtete Abdeckung und Fehlentscheidungen
  auch fuer zurueckgehaltene Materialien angegeben werden.
- **Veraenderlicher Operator.** Aendern sich $K$, das Gitter oder weitere
  Fluesse bei der lokalen Korrektur, ist die einfache Rangfolge neu zu
  pruefen. Das Modell erfasst hier ausschliesslich den Korrekturfehler
  gegen eine diskrete Referenz. Raum-, Zeit- und algebraische Loesefehler
  sowie ein nur naeherungsweise berechnetes $z$ brauchen eigene Budgets.

**Versuchsplan.** Mit einem Waermestab beginnen, danach eine zweidimensionale
Diffusionsaufgabe mit wechselnden Materialien verwenden. Die Verfahren auf
denselben Faellen mit gleichem Nachrechenbudget vergleichen. Als Kontrollen
dienen der groesste lokale Radius, der groesste Feldgradient, eine feste
Reihenfolge und die vollstaendige klassische Rechnung. Bei kleinen Gittern
jede zulaessige Einzelaktion durchrechnen. Fuer jede Methode den Anteil
korrekter Entscheidungen, die Zahl der falschen Freigaben, den Bilanzfehler
und die Gesamtzeit einschliesslich dualer Rechnung berichten. Bei
mehrfacher Verwendung von $z$ den Aufwand je Abfrage und den einmaligen
Aufwand angeben. Ein praktischer Vorteil liegt erst vor, wenn bei gleichem
Fehlerbudget und vergleichbarer Zuverlaessigkeit Zeit gespart wird.

## 4. GINO, zwei Kreise mit denselben Sensoren

Ausgangspunkt sind [Befund A5 in Aufgabe 132][a5], die [spaetere
Quellpruefung][a5update] und die [Folgeaufgabe 159][i159]. Die spaetere Pruefung bestaetigte A5
im damaligen Vorschlag `e7f0e3ef11504c8af87488fd7067c3c89f2406cd`.
Das Gesamturteil blieb wegen anderer Befunde negativ. Modell und Versuch
waren zum hier untersuchten Stand bytegleich. Der
[Zylinderversuch mit Wandgeschwindigkeit und Druckdifferenz][cylinder]
bleibt eine eigene Frage. Der [lokale GINO][gino] berechnet am latenten
Rasterpunkt $g$ den Abstand zur naechsten Stichprobe
$d_{\min}(g)=\min_{s\in S}\|g-s\|_2$. Der Parameter `radius` bestimmt
die Graphnachbarschaft. Im [Punktwolkenversuch][cloud] variieren Sensoren,
Abfragen und Amplituden zweier gedaempfter Felder auf einem festen
Einheitsquadrat. Der archivierte relative L2-Fehler 0,64944 beschreibt
diese Aufgabe. [Li et al.][li] verwenden eine vorzeichenbehaftete
Abstandsfunktion (SDF) und eine Punktwolkendarstellung der Geometrie.

### Textvorschlag fuer III.8 nach der Gleichung zum Stichprobenabstand

Vorgesehene Stelle in [Familie 7][iii8] unmittelbar nach `eq:III_8_gino_dist`.

> **Kann das Netz den Gebietsrand sehen?** Wir legen in zwei Kreisscheiben
> mit demselben Mittelpunkt $c=(1/2,1/2)$ dieselben fuenf Sensoren bei
> $c$, $c\pm(1/8,0)$ und $c\pm(0,1/8)$ aus. Alle melden den Quellwert eins.
> Die Radien betragen $1/4$ und $1/2$. Fuer $-\Delta u=1$ mit Randwert null
> ist $u_R(x)=(R^2-\|x-c\|_2^2)/4$, denn $\Delta\|x-c\|_2^2=4$.
> Am Mittelpunkt ergeben sich $1/64$ und $1/16$. Ein deterministischer
> Operator mit identischen Eingaben muss dort einen gemeinsamen Wert
> liefern und verfehlt damit mindestens ein Ziel um wenigstens $3/128$.
> Pruefen Sie am Punkt $(7/8,1/2)$, wie sich der Abstand zur naechsten
> Stichprobe vom vorzeichenbehafteten Randabstand unterscheidet. Was
> bleibt vom Radius uebrig, wenn man von jedem Abstandsfeld seinen eigenen
> Mittelwert abzieht?

### Warum die Schranke scharf ist

Auf dem ganzen gemeinsamen Innengebiet ist $u_{1/2}-u_{1/4}=3/64$.
Fuer einen gemeinsamen Schaetzwert $z$ am Mittelpunkt gilt

$$
\frac{3}{64}\le |z-1/64|+|z-1/16|
\le 2\max_R |z-u_R(c)|.
$$

Der Mittelpunkt der beiden Zielwerte $5/128$ erreicht den maximalen
absoluten Fehler $3/128$. Fuer den kleinsten maximalen **relativen** Fehler
setzt man $64z-1=1-16z$. Dies liefert $z=1/40$ und 60 %.
Die Aussage setzt identische Abfragekoordinaten, Quellwerte, Sensoren,
Vorverarbeitung und feste Modellgewichte voraus. Radius, Randpunkte oder
Gebietskennungen duerfen im Kontrollfall keinen weiteren Eingang bilden.

Die SDF $\phi_R(g)=\|g-c\|_2-R$ hat am genannten Pruefpunkt die Werte
$+1/8$ und $-1/8$. Der Probenabstand betraegt beide Male $1/4$.
Auf demselben Raster gilt $\phi_{1/2}=\phi_{1/4}-1/4$. Zentrierung mit
dem jeweiligen Gebietsmittelwert loescht damit die gesamte Radiusinformation.
Eine gemeinsame Skalierung und eine Kontrolle **nach** der Vorverarbeitung
sind entscheidend.

### Quantitatives Transferkriterium

Die Testmenge umfasst beide aus Training, Validierung und Modellwahl
ausgeschlossenen Radien. Sei $I_R$ das Raster aus den 45 Punkten
$c+(R/4)(i,j)$ mit ganzen $i,j$ und $i^2+j^2<16$. Setze $Q=I_{1/4}$,
$Q_R=Q\cup I_R$ und $U_R=R^2/4$. Zwoelf Randpunkte $W_R$ verwenden die
Achsenrichtungen und alle Vorzeichen und Vertauschungen von $(3/5,4/5)$.
Fuer den Vergleich auf $Q$ muessen auch die uebergebenen Abfragelisten
identisch sein. Den aeusseren Ring und den Rand separat abfragen.

1. Auf $Q$ muss der groesste absolute Fehler ueber beide Gebiete **streng
   kleiner als $3/128$** sein. Das schliesst eine gemeinsame Vorhersage aus.
2. Pro Radius muss der maximale absolute Fehler auf $Q_R$ hoechstens
   $0{,}05 U_R$ betragen.
3. Pro Radius darf der maximale Betrag des vorhergesagten Randwerts auf
   $W_R$ hoechstens $0{,}01 U_R$ betragen.
4. Auf $Q$ darf die vorhergesagte Differenz der Felder um hoechstens
   $0{,}05\cdot 3/64$ vom Sollwert $3/64$ abweichen.

Alle Werte muessen endlich sein. Die erste Grenze folgt aus der Analysis.
Die Prozentwerte sind Vorschlaege, die vor einem spaeteren Vergleich zu
fixieren sind. Die strengere Feldpruefung impliziert hier bereits die
erste Bedingung. Diese bleibt als eigenstaendige Diagnose aussagekraeftig.
Fuer den Leistungsvergleich sollten SDF-GINO und ein geometriekonditioniertes
Raster-FNO dieselben Daten, Geometrieinformationen und Budgets erhalten.
Die zwei Radien pruefen nur diese Kreisfamilie.

<details>
<summary>Offline-Test der Referenz, der vier Kriterien und gezielter Fehlfaelle</summary>

Der Code prueft 90 Fuenfpunktgleichungen, 24 Randwerte und 45 gemeinsame
Differenzen mit rationaler Arithmetik. Die SDF-Rekonstruktion dient als
analytische Positivkontrolle. Die Negativfaelle umfassen einen gemeinsamen
Offset trotz korrekter Differenz und einen isolierten Fehler im Aussenring.

```python
from fractions import Fraction as F
from itertools import product
from math import hypot, isfinite

a, b = F(1, 4), F(1, 2)
radii = (a, b)
c = (F(1, 2),)*2
axes = [(1, 0), (-1, 0), (0, 1), (0, -1)]
directions = axes + [(s*F(i, 5), t*F(j, 5)) for s, t in product((-1, 1), repeat=2)
                     for i, j in ((3, 4), (4, 3))]

def step(p, h, v):
    return tuple(x + h*y for x, y in zip(p, v))

def inside(r):
    return {step(c, r/4, (i, j)) for i, j in product(range(-3, 4), repeat=2)
            if i*i + j*j < 16}

def wall(r):
    return {step(c, r, v) for v in directions}

def rho2(p):
    return sum((x-y)**2 for x, y in zip(p, c))

def u(r, p):
    return (r*r - rho2(p))/4

Q = inside(a)
assert len(Q) == 45 and c in Q and [u(r, c) for r in radii] == [F(1,64), F(1,16)]
assert all(u(b, p)-u(a, p) == F(3,64) for p in Q)
for r in radii:
    assert len(wall(r)) == 12 and all(u(r, p) == 0 for p in wall(r))
    h = r/16
    for p in inside(r):
        nbr = [step(p, h, v) for v in axes]
        assert all(rho2(y) < r*r for y in nbr)
        assert 4*u(r, p) - sum(u(r, y) for y in nbr) == h*h

def passes(predict):
    y = {(r, p): predict(r, p) for r in radii for p in Q | inside(r) | wall(r)}
    if not all(map(isfinite, y.values())):
        return False
    A = max(abs(y[r,p]-u(r,p)) for r in radii for p in Q)
    E = max(abs(y[r,p]-u(r,p))/u(r,c) for r in radii for p in Q | inside(r))
    B = max(abs(y[r,p])/u(r,c) for r in radii for p in wall(r))
    D = max(abs(y[b,p]-y[a,p]-F(3,64))/F(3,64) for p in Q)
    return A < F(3,128) and max(E,D) <= F(1,20) and B <= F(1,100)

def from_sdf(r, p):
    rho = hypot(*(x-y for x, y in zip(p, c)))
    phi = rho-r
    return -phi*(2*rho-phi)/4

assert passes(u) and passes(from_sdf)
assert not passes(lambda r, p: (u(a,p)+u(b,p))/2)
assert not passes(lambda r, p: u(a+b-r,p))
assert not passes(lambda r, p: u(r,p)+F(1,256))
assert not passes(lambda r, p: u(r,p)+F(int(p in wall(r)),1024))
assert not passes(lambda r, p: u(r,p)+F(int(a*a < rho2(p) < b*b),128))
assert not passes(lambda r, p: u(r,p)+(1 if r == b else -1)*u(r,c)*int(p == c)/25)
for bad in (float("nan"), float("inf")):
    assert not passes(lambda r, p: bad if p == c else u(r,p))
```

</details>

<details>
<summary>Gegenprobe am untrainierten Modell und Austausch des letzten Eingangskanals</summary>

Mit Python 3.12.12 und PyTorch 2.8.0 auf CPU stimmten der volle FNO-Eingang
und die Ausgabe fuer beide Radien ueberein. Nach Austausch allein des letzten
Kanals gegen die SDF betrug die groesste Differenz beim folgenden
$9\times9$-Beispiel rund $4{,}72\cdot10^{-5}$. Erwartet waere $3/64$.
Das zeigt Empfindlichkeit gegenueber dem Kanal. Gelernter Transfer bleibt
offen. Die [Folgeaufgabe][i159] dokumentiert auch weitere Raster.
Eine fehlende PyTorch-Umgebung bedeutet, dass dieser Test aussteht.

```python
import torch as t
from argesim_benchmarks.solvers.sciml.operators import GINO

t.manual_seed(2027)
t.set_num_threads(1)
s = .5 + t.tensor([[0,0],[1,0],[-1,0],[0,1],[0,-1]]) / 8
q = .5 + t.tensor([(i,j) for i in range(-3,4) for j in range(-3,4)
                   if i*i+j*j < 16]) / 16
R = t.tensor([[.25],[.5]])
u = (R**2 - ((q-.5)**2).sum(1)) / 4
mid = (q == .5).all(1)
assert u[:,mid].flatten().tolist() == [1/64, 1/16]
assert (u[1]-u[0] == 3/64).all()
m = GINO(1, 1, hidden_channels=12, latent_grid_size=9,
         modes=(4,4), radius=.38).eval()
z = []
hook = m.fno.register_forward_pre_hook(lambda _, a: z.append(a[0].clone()))
with t.inference_mode():
    y = m(s.repeat(2,1,1), t.ones(2,5,1), q.repeat(2,1,1))[...,0]
hook.remove()
g = m.latent_coords[0]
phi = (g-.5).norm(dim=1) - R
d = (g[:,None]-s).norm(dim=2).amin(1)
t.testing.assert_close(z[0][0,-1].flatten(), d, atol=2e-6, rtol=0)
assert t.equal(z[0][0], z[0][1]) and t.equal(y[0], y[1])
assert t.isfinite(y).all() and (y[:,mid]-u[:,mid]).abs().max() >= 3/128
assert (phi[1]-phi[0]+.25).abs().max() < 1e-6
w = (g == t.tensor([7/8, 1/2])).all(1)
assert phi[:,w].flatten().tolist() == [1/8,-1/8] and d[w].item() == 1/4
cent = phi - phi.mean(1,keepdim=True)
assert (cent[0]-cent[1]).abs().max() < 1e-6

assert len(q)==45 and (q[22]==.5).all()
assert u[:,22].tolist()==[1/64,1/16]
assert d[40]==0 and ((g[:,None]-s[1:]).norm(dim=2).amin(1)[40]==.125)
def fno_then_decode(final):
    inputs=z[0].clone()
    inputs[:,-1]=final.reshape(2,9,9)
    assert inputs.stride()==z[0].stride() and t.equal(inputs[:,:-1],z[0][:,:-1])
    w=m.fno(inputs).flatten(2).transpose(1,2)
    return m.decoder(g.expand(2,-1,-1), w, q.repeat(2,1,1))[...,0]
with t.inference_mode():
    check = fno_then_decode(z[0][:,-1])
    assert t.equal(check,y)
    ysdf = fno_then_decode(phi)
    yswap = fno_then_decode(phi.flip(0))
    assert t.equal(ysdf,yswap.flip(0))
    assert t.isfinite(ysdf).all()
    gap=(ysdf[1]-ysdf[0]).abs().max().item()
    assert gap > 0
    print("SDF response", gap)
```

</details>

## 5. QSS-Verfahren und eigene Varianten

Quantized State Systems (QSS) diskretisieren Zustaende und loesen bei
festgelegten Aenderungen Ereignisse aus. Die [Grundidee von Kofman und
Junco][qssbase], die [Uebersicht zur Entwicklung][qsssurvey] und die
[Quellenliste des Projekts][qssrefs] erlauben eine feinere Zuordnung.

| Familie | Stand der Vorarbeiten | Konkreter Anteil im Projekt |
| --- | --- | --- |
| QSS1 bis QSS4 | QSS ist publiziert. Fuer QSS4 gibt es [aelteren CIFASIS-Code][oldq4]. | Referenzimplementierung, Startpolynome, Vergleiche und Gruppierung |
| BQSS, CQSS, LIQSS | Die Familien haben Vorarbeiten, siehe [Methodenverzeichnis][qsslist]. | Lokale Regeln fuer Gleichgewichte, Zyklen, implizite Aktualisierung und Ereignisse |
| mLIQSS | [Di Pietro et al.][mliq] beschreiben gekoppelte Updates. [CIFASIS][oldm3] enthaelt bereits 2023 Paare fuer mLIQSS3. | Experimentelle direkte Paarrechnung dritter Ordnung, Partnerwahl und Horizontsuche |
| eLIQSS und CheQSS | [Bergonzi et al.][che] beschreiben die Ordnungen eins bis drei, online seit Juli 2026. | Umsetzung und Test im gemeinsamen Vergleich. Bei Ordnung eins faellt das Fehlerpolynom zusammen. |
| LIQSS-BDF | [Gemischte Diskretisierung][mixed] ist publiziert. | [Persistenter LIQSS2-Zustand und eigenes BDF1/2-Verfahren][bdf] mit Schnittstelleniteration und Wiederholung abgelehnter Schritte |

### Wo die Implementierung interessant wird

- Der [Python-Paarloeser][pair] bestimmt bei Ordnung drei gemeinsam
  Wert, Steigung und quadratischen Koeffizienten zweier Komponenten in
  einem $6\times6$-System. Der aeltere CIFASIS-Code benutzt
  $2\times2$-Teilmatrizen. Die algebraische Gleichwertigkeit und die
  Auswirkung von Rundung, Partnerwahl und Gleichstaenden sind zu pruefen.
  Die [Partnerwahl][partner] verlangt beidseitige Kopplung und verwendet
  skalierte Zeilen. Bei $D$ faelligen und $R$ beruehrten Zeilen der
  Dimension $N$ benoetigt der dichte Suchteil bei festen Ordnungen mit
  wiederverwendeten Skalierungen $O((D+R)N)$ Arbeit. Das ist keine
  Aufwandsschranke fuer den vollstaendigen Integrator.
- [Gruppen-QSS3/4][group] waehlt fuer die globale Poisson-Kopplung im
  CP2-Aufbau bei einheitlichem Quantum den gemeinsamen Schritt
  $h=(\Delta Q/\max_i|a_{p,i}|)^{1/p}$, wenn das Maximum positiv ist,
  begrenzt durch die Restzeit. Alle 65 025 inneren Zellen des
  $257\times257$-Gitters wechseln gemeinsam. Der [C++-Kern][cpp]
  buendelt damit zeitliche Aktualisierungen. Die raeumliche Schablone
  bleibt erhalten. Der Preis ist die entfallende Asynchronitaet ruhiger
  Zellen.
- Die [Polynompruefung][sturm] nutzt rationale Arithmetik fuer die
  dargestellten Koeffizienten. An $(s-1)^2+\eta$ lassen sich zwei
  einfache Wurzeln, Beruehrung und kein Kontakt unterscheiden. Ob die
  Koeffizienten das physikalische Ereignis treffen, erfordert einen
  zweiten Test. Im [ME08-Beispiel][me08] erreicht die alte
  QSS2-Fortsetzung am geplanten Kontakt nur 0,8474 des Quantums.
  Der konsistente Neustart erreicht eins bis auf Rundung.

### Ein Horizonttest hat zwei getrennte zulaessige Bereiche

[II.8][horizon] weist bereits auf fehlende Monotonie hin. Fuer die
Paarmatrix mit Diagonale $-2$ und beiden Nebeneintraegen $1$, den
Startwert null, die Anregung $(1,-2)^\top$ und die Quanten
$(0{,}1,0{,}756)$ loest mLIQSS1 die Gleichung
$(I-HA)q=H(1,-2)^\top$. Man erhaelt

$$
q(H)=\frac{(H,-H(2+3H))^\top}{1+4H+3H^2}.
$$

Fuer $H\ge0$ ist der Nenner positiv. Beide Anfangsabweichungen halten
das jeweilige Quantum genau dann ein, wenn

$$
3H^2-6H+1\ge0,\qquad 183H^2-256H-189\le0.
$$

Fuer die Restzeit zwei ergeben sich daraus die Intervalle

$$
[0,1-\sqrt{6}/3]\ \cup\
[1+\sqrt{6}/3,(256+\sqrt{203884})/366].
$$

Die [Implementierung][pair] verwirft zunaechst $H=2$. Die erste
Halbierung verwirft $H=1$ und schneidet den zweiten Bereich ab.
Nach 72 Halbierungen ergibt sich etwa 0,1835034191. Der zweite Bereich
reicht von 1,8164965809 bis 1,9331561727. Sein rechter Rand ist rund
10,535-mal so gross wie der gefundene Horizont. Das belegt, dass die
Suche den groessten zulaessigen Horizont verfehlen kann. Die gefundene
Loesung haelt hier das gepruefte Anfangsband ein. Aus dem Verhaeltnis
folgt kein entsprechender Geschwindigkeitsgewinn.

<details>
<summary>Gegenprobe am Python-Paarloeser</summary>

Fuer dieses Beispiel folgt aus dem Quotienten der beiden zurueckgegebenen
Koeffizienten $H=-(q_2/q_1+2)/3$.

```python
from math import isclose, sqrt
from argesim_benchmarks.solvers.advanced_qss import _bounded_coupled_update

A = ((-2., 1.), (1., -2.))
q = _bounded_coupled_update((0., 0.), A, ([1.], [-2.]), (.1, .756), 1, 2.)
assert q is not None
h = -(q[1][0]/q[0][0] + 2)/3
left = 1 - sqrt(6)/3
right = (256 + sqrt(203884))/366
assert isclose(h, left, rel_tol=0, abs_tol=1e-14)
def admissible(t):
    return 3*t*t - 6*t + 1 >= 0 and 183*t*t - 256*t - 189 <= 0

assert list(map(admissible, [.1, 1., 1.9, 2.])) == [True, False, True, False]
print(h, 1 + sqrt(6)/3, right, right/h)
```

</details>

Fuer eine Folgestudie die Nullstellen der Bandbedingungen und die Pole
isolieren, die Teilintervalle pruefen und den Nutzen der spaeteren
Bereiche messen. Hoehere Ordnungen brauchen zusaetzlich die Pruefung
innerer Extrema und der tatsaechlichen Ereignisregel. Mit der
[Arbeit von ElBellili et al.][elbellili] zur Schrittweitenwahl vergleichen.
Der interne Horizont ist keine Garantie fuer die frueheste Nachricht an
einen anderen Prozess.

### Was die 456 Konfigurationen zeigen

Das [Archiv][qcsv] enthaelt acht Modelle mit je 18 QSS-Einstellungen
pro Quantenfaktor, drei Faktoren und drei klassischen Kontrollen je Modell.
Die Datei `extension.csv` im Verzeichnis `kontakt_v919` hat die SHA-256
`56d65b536115049e39c7f1309deb899a07ee49c92f9d9ca75863c97d7c335802`.

| Ergebnis | Anzahl |
| --- | ---: |
| Budget eingehalten | 224 |
| Genauigkeitsbudget verfehlt | 126 |
| Zeitlimit | 81 |
| Ereignisabweichung | 13 |
| Loeserfehler | 12 |
| Gesamt | 456 |

Das sind 49,1 % aller begonnenen und 64,0 % der 350 numerisch bewerteten
Laeufe. Bei C05 bestand keine der 57 Einstellungen, bei C13 bestanden RK4
und RK45. Die [Auswahl mit je einem ausgelassenen Modell][qtable] waehlt
in acht Durchgaengen RK45 und besteht sieben der acht ausgelassenen
Aufgaben. Die Aussage gilt fuer diese Auswahl und dieses Archiv.

<details>
<summary>Offline-Auszaehlung der beiden Archive aus den Abschnitten 1 und 5</summary>

```python
import csv
from collections import Counter
from pathlib import Path

def rows(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

qss = rows("labs/qss_pruefung/results/messung/kontakt_v919/extension.csv")
assert len(qss) == 456 and set(Counter(r["case"] for r in qss).values()) == {57}
assert Counter(r["status"] for r in qss) == {
    "pass": 224, "accuracy_miss": 126, "timeout": 81,
    "event_mismatch": 13, "solver_error": 12}
atlas = {}
for r in rows("labs/transferatlas/results/messung/katalog.csv"):
    if r["variante"] == "Ergaenzt" or r["auftrag"] not in atlas:
        atlas[r["auftrag"]] = r
cols = ["faelle", "summe_chronologisch", "summe_gelernt", "summe_gierig",
        "summe_optimum"]
assert len(atlas) == 27
assert [sum(int(r[k]) for r in atlas.values()) for k in cols] == [
    352, 1014, 538, 535, 528]
```

</details>

## 6. PDES und Lookahead aus Modellwissen

**Die QSS-Ordnung, das Quantum und der lokale Kalender allein garantieren
im Allgemeinen keinen positiven konservativen Lookahead.** Das gilt auch
bei exakt berechneten Nullstellen. Der Kalender beantwortet, wann unter
der aktuellen Annahme der naechste Bandkontakt eintritt. Die parallele
diskrete Ereignissimulation (PDES) braucht eine untere Grenze fuer den
Zeitstempel jeder moeglichen naechsten Nachricht an einen bestimmten
Empfaenger, einschliesslich aller noch zulaessigen Eingangsverlaeufe.
Siehe [Fujimoto][fujimoto], [II.10][pdes] und die [QSS-PDES-Studie][pdeslab].

### Zwei ununterscheidbare Fortsetzungen

Die Reserve reicht bei $\Delta Q=1$ und $d(s)=x(s)-q(s)=s^p$ fuer
$p=1,2,3$ scheinbar bis $s=1$. Eine Nachricht bei $s=1/8$ kann den Fehler
auf $s^p+512\max(0,s-1/8)^p$ aendern. Schon bei $s=1/4$ liegt dieser
Wert in allen drei Faellen ueber eins. Das ist die Gegenprobe im Buch.

**Verschaerfung.** Sei $L>0$ ein beliebiger aus dem unveraenderten lokalen
Zustand abgeleiteter Vorschlag. Setze $\tau=\min(L,1)/4$. Ohne Schranke
fuer eingehende Aenderungen koennen zwei bis $\tau$ identische Verlaeufe
danach entweder wie zuvor oder mit

$$
d_{\mathrm{neu}}(s)=s^p+\tau^{-p}\max(0,s-\tau)^p
$$

weiterlaufen. Bei $\tau$ ist der Fehler kleiner als eins. Bei $2\tau<L$
ist er $(2\tau)^p+1>1$. Stetigkeit erzwingt einen frueheren Kontakt.
Damit scheitert jeder positive universelle Vorschlag fuer diese Klasse
von Fortsetzungen. Schon fuer QSS1 genuegt ein Integrator mit beliebig
grossem Sprung der Eingangsrate. Ein geschlossenes autonomes Teilmodell
oder ein garantiert ruhiger Eingang schraenkt diese Klasse ein.

### Was muss von welcher Ebene kommen?

| Ebene | Benoetigte Information |
| --- | --- |
| Modell und Modellierungssprache | Zulaessige Eingaenge, lokale Gleichungen, Invarianten, physikalische Verzoegerungen, Schaltflaechen, direkte Durchgriffe, Uhren und Resets |
| Uebersetzung und Partitionierung | Strukturelle Abhaengigkeiten je Modus, alle sichtbaren Sendepfade, nachweisbare Schranken je Port und deren Gueltigkeitsdauer |
| QSS-Verfahren | Tatsaechliche Ausgabe- und Resetregel, Restreserve, aktuelle Ableitungsdifferenzen, Zeitpunkt des letzten vollstaendig verarbeiteten Ereignisbeutels |
| PDES-Laufzeit | Bereits zugesicherte Eingangsgrenzen, ausstehende Nachrichten, Zeitstempel samt Mikroschritten, Abschluss gleichzeitiger Ereignisse und Fortschritt auf Zyklen |

Fuer einen reinen Bandkontakt mit $r=\Delta Q-|d(t^+)|>0$ und
$|d^{(p)}|\le B_p$ fuer **alle** zulaessigen Verlaeufe bis $H$ gilt bei
absolut stetiger Ableitung der Ordnung $p-1$ die Taylor-Huelle

$$
E_p(h)=\sum_{k=1}^{p-1}\frac{|d^{(k)}(t^+)|}{k!}h^k
       +\frac{B_p}{p!}h^p.
$$

Fuer jeden Ausgang nimmt man den kleineren Wert aus dem Horizont $H$ und
dem ersten Erreichen von $E_p(h)=r$. Ohne Erreichen gilt der Horizont.
Spruenge und Knicke, die diese Voraussetzungen verletzen, verlangen eigene
Schranken oder einen frueheren Abbruch. Bei QSS2, $r=1/8$, $B_2=1$ und
$H=1$ ergibt sich mit abgeglichener Steigung $1/2$. Bei einer
Steigungsdifferenz vom Betrag eins bleiben $\sqrt{5/4}-1\approx0{,}118$.

Je Kanal gilt das Minimum ueber alle sichtbaren Ausgaenge und sonstigen
Sendeursachen. Ein direkt weitergereichter Eingang oder Koeffizientenwechsel
kann den sicheren Makrovorlauf auf null setzen. Nur garantierte Transportzeit
in **Simulationszeit** darf den fruehesten Empfang weiter verschieben.
Eine ab $t$ bewiesene Sendeschranke $t+h$ darf man nicht noch einmal zum
prognostizierten lokalen Termin addieren. Sicher sind Zeiten **streng vor**
der Grenze. An der Grenze sind gleichzeitige Nachrichten zusammenzufuehren.

### Gegenprobe an einer FV-Zelle

Bei einer skalierten Waermeleitungszeile sei
$\dot x_i=q_L-2q_i+q_R$. Bis zur ersten Ausgabe bleibe bei QSS1
$q_i=0$. Setze die Reserve $r=1/32$ und den abgesicherten Horizont $H=1$.
Der betrachtete Port sendet ausschliesslich den Wert am Bandkontakt.

| Fuer alle Fortsetzungen garantierte Information | Betrag der Rate hoechstens | Sicherer Vorlauf |
| --- | ---: | ---: |
| Beide Nachbarwerte liegen in $[-1,1]$ | 2 | 1/64 |
| Beide quantisierten Nachbarwerte weichen hoechstens 1/8 von $q_i$ ab | 1/4 | 1/8 |
| Zusaetzlich ist ein sofortiger Durchgriff auf den Port moeglich | 1/4 fuer den Bandkontakt | 0 fuer den Port |

Die zweite Annahme vergroessert den garantierten Vorlauf um Faktor acht.
Sie ist eine beispielhafte Zusatzinformation des Modells. Momentan kleine
Nachbardifferenzen reichen dafuer nicht aus. Kennt man nur eine Grenze fuer
die physikalischen Differenzen, gehen auch beide Quantisierungsfehler ein,
etwa $|q_j-q_i|\le |x_j-x_i|+|x_j-q_j|+|x_i-q_i|$.

<details>
<summary>Offline-Test der Fortsetzungen und der vorhandenen Intervallfunktion</summary>

[certified_interval][pdescode] berechnet mit rationalen Zahlen einen sicheren
unteren Wert aus uebergebenen Koeffizienten inklusive Fakultaetsfaktoren.
Die Funktion setzt deren Gueltigkeit voraus. Die [bestehenden Tests][pdestests]
pruefen auch extrem kleine Reserven.

```python
from fractions import Fraction as F
from argesim_benchmarks.qss_pdes_calendar import certified_interval

for p in (1, 2, 3):
    assert F(1,8)**p < 1 < F(1,4)**p + 512*F(1,8)**p
    for L in (F(1), F(1,100), F(1,10**20)):
        tau = min(L, F(1))/4
        after = (2*tau)**p + tau**(-p)*tau**p
        assert tau**p < 1 < after and 2*tau < L

r = F(1,32)
h_box = certified_interval(r, (2,), 1)
h_local = certified_interval(r, (F(1,4),), 1)
assert (h_box, h_local) == (F(1,64), F(1,8))
assert h_local == 8*h_box
assert F(1,4)*h_local == r
assert certified_interval(r, (F(1,4),), F(1,16)) == F(1,16)
assert certified_interval(0, (0,), 1) == 0
assert min(h_local, F(0)) == 0  # direct feedthrough
assert certified_interval(F(1,8), (0, F(1,2)), 1) == F(1,2)
```

</details>

### Dynamischer Lookahead beim Uebergang zur Wirbelbildung

Dynamischer Lookahead ist publiziert. [Zacharewicz, Frydman und Giambiasi
(2006)][sne] leiten ihn aus dem aktuellen DEVS/G-DEVS-Zustand ab, auch
fuer mehrere Zustandsvariablen. [Fujimoto][hla] beschreibt Aenderungen
waehrend der Simulation. [Fernandez, Kofman und Bergero (2017)][pqss]
passen bei parallelem QSS den erlaubten Zeitversatz an und untersuchen
den zusaetzlichen numerischen Fehler. Fuer eine streng konservative
Aussage muessen alle erlaubten Fortsetzungen die zugesagte Zeit einhalten.

Eine laminare Stroemung kann bereits Wirbel enthalten. Auch ein stationaerer
Wirbel kann ein nahezu konstantes Ausgangssignal erzeugen. Entscheidend
ist die Aenderung der tatsaechlich gesendeten Groesse. Beispielsweise
kann ein wandernder Wirbel einen Sensor schnell passieren. Bei einer
diskreten Transportgleichung fuer die Wirbelstaerke sind die lokalen
advektiven und diffusiven Beitraege, die Quellen, Randdaten und die
Abhaengigkeit des Geschwindigkeitsfelds von anderen Gebieten einzuhuellen.
Eine Momentaufnahme des Geschwindigkeitsgradienten oder ein erlernter
Regimeindikator allein sichert diese Beitraege nicht ab.

**Rechenbeispiel fuer eine zeitabhaengige Schranke.** Am Zeitpunkt $t$
sei auf einem abgesicherten Intervall $0\le s\le H$ fuer jeden erlaubten
Verlauf $|\dot d(t+s)|\le M(t)+a(t)s$ mit $M,a\ge0$ und absolut stetigem
$d$ bewiesen. Integration liefert
$E(h)=M(t)h+a(t)h^2/2$. Bei $r>0$ und $M+a>0$ lautet die numerisch
guenstige positive Wurzel

$$
h_*=\frac{2r}{M+\sqrt{M^2+2ar}}.
$$

Fuer $M=a=0$ begrenzen nur der Horizont und andere Ausloeser das
Fenster. Vor einem moeglichen Moduswechsel kann ein Abstand $g>0$ zur
Schaltschwelle und eine sichere Schranke $|\dot g|\le C$, $C>0$, ein
weiteres Zeitlimit $g/C$ liefern, sofern kein Sprung die Schwelle umgeht.
Eine physikalische Transition braucht keine explizite Schaltbedingung.
Ohne solche Bedingung muss die Huelle die moegliche Transition selbst
abdecken oder entsprechend kurz gueltig sein.

| Annahmen bei r = 1/32, M = 1/4 und H = 1 | Sicherer Vorlauf |
| --- | ---: |
| Die Rate bleibt durch 1/4 begrenzt, a = 0 | 1/8 |
| Die Rate darf mit a = 8 zunehmen | 1/16 |
| Dazu kommt ein moeglicher Moduswechsel mit g = 1/32 und C = 2 | 1/64 |
| Ein sofortiger, sichtbarer Sprung ist zulaessig | 0 |

Das sind alternative Informationsstaende vor einer Zusage. Es sind
dimensionslose Rechenbeispiele, keine Messwerte eines Wirbelversuchs.
Der relative Vorlauf darf im Zeitverlauf sinken oder steigen. Die bereits
an den Nachbarn gemeldete absolute Zeitgrenze bleibt verbindlich. Liegt
eine neue Schaetzung darunter, muss man klaeren, ob nur der neue Beweis
schwaecher ist oder ob eine fruehere Voraussetzung verletzt wurde. Eine
tatsaechlich fruehere Sendung waere ein Kausalitaetsfehler.

<details>
<summary>Offline-Test fuer wachsende Rate, Umschaltgrenze und Direktpfad</summary>

Die quadratische Huelle folgt hier aus der Integration einer wachsenden
Ratenschranke. Schon ein QSS1-Ausgang kann diesen Test verwenden.

```python
from fractions import Fraction as F
from argesim_benchmarks.qss_pdes_calendar import certified_interval

r, M, H = F(1,32), F(1,4), F(1)
def safe(a, switch=H):
    return min(switch, certified_interval(r, (M, a/2), H))

assert safe(F(0)) == F(1,8)
assert safe(F(8)) == F(1,16)
assert M*F(1,16) + 4*F(1,16)**2 == r
assert M*F(1,8) + 4*F(1,8)**2 > r
assert safe(F(8), F(1,32)/2) == F(1,64)
assert safe(F(8), F(0)) == 0
```

</details>

### Forschungsfrage fuer den Modelluebersetzer

Welche sicheren Grenzen lassen sich aus einem Modell **vor** der
Solverwahl gewinnen, und welche muss die Laufzeit je Modus nachschaerfen?
Eine moegliche Ausgabe pro Port enthaelt die Ursachen einer Sendung, die
zulaessigen Eingangsintervalle, den Geltungsbereich der Invarianten, den
fruehesten Reset und den Beleg fuer jede Schranke. Ein einziger unbekannter
sofortiger Pfad erzwingt null. Bereits versandte Zusagen muessen auch bei
einem Moduswechsel gueltig bleiben. Ein spaeter erkannter Wechsel kann sie
in einem konservativen Verfahren nicht zuruecknehmen.

Als Versuch dieselben Modelle mit globalen Grenzen, lokalen Invarianten
und eingangsabhaengigen Grenzen rechnen. C19R und CP1/C bieten lokale
Abhaengigkeiten. Bei CP2 koppelt die elliptische Poisson-Loesung das Feld
global. Raeumliche Naehe allein liefert dort keine positive Laufzeit
eines Einflusses. Gegen den seriellen Ereignisablauf pruefen, jede zu
fruehe Sendung als Gegenbeispiel speichern und Vorlaufverteilung,
Nullnachrichten, Wartezeit, Rechenaufwand der Schranken und Gesamtzeit
messen. Ein positiver Einzelabstand garantiert weder Fortschritt auf einem
Zyklus noch einen Zeitgewinn. Zyklen ohne Makrofortschritt und schrumpfende
Reserven getrennt testen.

[Compileranalyse fuer Lookahead][compiler] ist eine weitere Vorarbeit.
Fuer die Kombination aus modellseitig belegten lokalen Schranken,
QSS-Ausgaberegeln und einem stroemungsabhaengigen, streng konservativen
Vorlauf pro Kanal fand sich in der gezielten Suche kein eindeutiger
direkter Beleg. Die Prioritaet bleibt offen. Ein gelerntes Modell koennte
die Reihenfolge der Pruefungen vorschlagen.
Eine konservative Zusage erfordert weiter einen gueltigen Beleg.

## 7. Was sich als eigenstaendige Arbeit lohnt

1. **PDES aus Modellwissen.** Fuer jeden Ausgang eine nachpruefbare
   Zeitgrenze aus Abhaengigkeiten, Modus und erreichbaren Eingangswerten
   erzeugen. Das staerkste Ergebnis waere ein Beweis mit klarer
   Gueltigkeitsgrenze und ein Vergleich der Kosten auf lokal und global
   gekoppelten Aufgaben. Das Vier-Stufen-Beispiel in Abschnitt 6 ist ein
   Rechentest, keine Validierung eines Stroemungsmodells.
2. **Messung oder Nachrechnung.** Die Messplanung und das
   Vier-Zellen-Beispiel stellen dieselbe praktische Frage nach dem Wert
   einer zusaetzlichen Information. Auf kleinen Problemen ist eine exakte
   Vergleichsloesung moeglich. Eine Studie sollte auch dokumentieren,
   wann eine analytische Regel die gelernte Auswahl schlaegt.
3. **Zwei kurze reproduzierbare Gegenbeispiele.** Die zwei Kreise trennen
   fehlende Information von Lernfehlern. Die mLIQSS-Intervalle trennen
   Zulaessigkeit von maximaler Schrittweite. Beide Beispiele eignen sich
   unmittelbar fuer Lehre und Regressionstests.
4. **Raumdiskretisierung und Kopplung.** Fuer einen eigenstaendigen
   Verfahrensbeitrag braucht es eine praezise neue Rekonstruktion oder
   Flussregel, einen Vergleich mit den naechstliegenden Vorarbeiten und
   einen gekoppelten Test zu Erhaltung, Genauigkeit, Stabilitaet und Kosten.

Fuer jede moegliche Veroeffentlichung sollten die bereits oeffentlichen
Projektstaende, die genaue Differenz zur Fachliteratur und die verwendeten
Datenstaende festgehalten werden. Weitere Trainingslaeufe, Aenderungen am
Buch und Versuche am gekoppelten Loeser sind in dieser Notiz nicht erfolgt.

[sciissue]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/160
[ecifs]: https://www.ecmwf.int/en/about/media-centre/news/2025/ecmwfs-ai-forecasts-become-operational
[ecfarch]: https://www.ecmwf.int/en/forecasts/datasets/machine-learning-model-data
[ecflab]: https://www.ecmwf.int/en/about/media-centre/aifs-blog/2026/farewell-external-ai-models
[gmworkflow]: https://news.gm.com/home.detail.html/Pages/topic/us/en/2026/apr/0416-designers-AI-creative-vision.html
[domino]: https://saemobilus.sae.org/papers/automotive-aerodynamics-surrogate-modeling-using-nvidia-physicsnemo-mid-sized-suv-gm-dataset-2026-01-0600
[opwaves]: https://www.openswells.com/research
[wavewec]: https://tethys-engineering.pnnl.gov/sites/default/files/publications/Zhang_etal_2023.pdf#page=9
[ginoahmed]: https://proceedings.neurips.cc/paper_files/paper/2023/file/70518ea42831f02afc3a2828993935ad-Paper-Conference.pdf#page=8
[seismic]: https://www.nature.com/articles/s41467-026-73965-6
[ccstest]: https://sccs.stanford.edu/sites/g/files/sbiybj17761/files/media/file/d2ee04204e_0.pdf#page=4
[ccstime]: https://sccs.stanford.edu/sites/g/files/sbiybj17761/files/media/file/d2ee04204e_0.pdf#page=5
[gasopt]: https://gmd.copernicus.org/articles/16/3241/2023/
[masspinn]: https://www.nature.com/articles/s41598-024-65472-9
[public]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/0e6fd31390a11f1cec5d519376a1e2ebb2803ac6/docs/ARGESIM_Buchstand.json
[vatlas]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/0e6fd31390a11f1cec5d519376a1e2ebb2803ac6/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L427-L475
[vsaite]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/0e6fd31390a11f1cec5d519376a1e2ebb2803ac6/book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex#L281-L285
[fragen]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex#L233-L246
[stop]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L217-L246
[atlas]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/labs/transferatlas/results/messung/katalog.csv
[dp]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch23_methodik_vergleichsstudien.tex#L475-L504
[saite]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex#L473-L481
[entsch]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/labs/physik_residual/experiments/entscheidung/messung/ergebnisse.json
[zeiten]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/labs/physik_residual/experiments/entscheidung/messung/laufzeiten.json
[c13]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch33_mpc_kranregelung_c13.tex#L145-L170
[m4]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch30_neural_operators.tex#L1163-L1195
[modal]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch30_neural_operators.tex#L888-L896
[raum1]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band1/ch10_pde_mol_auswahl.tex#L176-L265
[raum2]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band2/ch21_pde_lbm_solver.tex#L42-L110
[c19]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex#L81-L115
[kraft]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L758-L772
[feat]: https://github.com/tudo-math-ls3/FeatFlow2/commit/3cbcc2e66296a4196e48ff4fb1c7164004ec5bd5
[i119]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/119
[spiegel]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L825-L846
[lift]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/docs/studies/135-fv-lbm-contract/LIFTING_AND_OPTIMAL_RECONSTRUCTION.md#L36-L54
[pawar]: https://arxiv.org/abs/2008.04490
[fvlit]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/docs/studies/135-fv-lbm-contract/LITERATURE.md
[s7]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/docs/studies/135-fv-lbm-contract/S7_CORRECTION.md#L1-L14
[mix]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex#L321-L337
[barsinai]: https://pmc.ncbi.nlm.nih.gov/articles/PMC6681734/
[oden]: https://www.sciencedirect.com/science/article/pii/S0898122100003175
[modeladapt]: https://epubs.siam.org/doi/10.1137/050632488
[a5]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/132#issuecomment-7717814609
[a5update]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/132#issuecomment-7719172109
[i159]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/159
[cylinder]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/132#issuecomment-7718325298
[gino]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/argesim_benchmarks/solvers/sciml/operators.py#L931-L948
[cloud]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/argesim_benchmarks/experiments/sciml_operator_study.py#L506-L565
[li]: https://arxiv.org/abs/2309.00583
[iii8]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch30_neural_operators.tex#L838-L848
[qssbase]: https://www.fceia.unr.edu.ar/~kofman/files/qss.pdf
[qsssurvey]: https://doi.org/10.1177/00375497241230985
[qssrefs]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/QSS_STATE_OF_THE_ART.md#L128-L143
[oldq4]: https://github.com/CIFASIS/qss-solver/blob/410d288efc5ad2d10e9eb0da79b3550882236a67/src/engine/qss/methods/qss4.c#L61-L131
[qsslist]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/QSS_STATE_OF_THE_ART.md#L10-L55
[mliq]: https://doi.org/10.1177/0037549718766689
[oldm3]: https://github.com/CIFASIS/qss-solver/blob/59073eb018095a3b5b6c81cc7948fa08e4a04181/src/engine/qss/methods/mliqss3.c#L247-L313
[che]: https://link.springer.com/article/10.1007/s40314-026-03858-3
[mixed]: https://doi.org/10.1016/j.cam.2020.112911
[bdf]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band2/ch18_liqss_stiff_qss.tex#L154-L160
[pair]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/argesim_benchmarks/solvers/advanced_qss.py#L746-L848
[partner]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/argesim_benchmarks/solvers/advanced_qss.py#L851-L987
[group]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band2/ch17_qss_hoeherer_ordnung.tex#L399-L416
[cpp]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/argesim_benchmarks/kernels/gruppen_qss34.cpp#L505-L526
[sturm]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/argesim_benchmarks/solvers/_polynomial.py#L136-L170
[me08]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band2/ch17_qss_hoeherer_ordnung.tex#L331-L359
[horizon]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band2/ch18_liqss_stiff_qss.tex#L101-L119
[elbellili]: https://doi.org/10.1177/00375497251351941
[qcsv]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/labs/qss_pruefung/results/messung/kontakt_v919/extension.csv
[qtable]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex#L143-L174
[fujimoto]: https://informs-sim.org/wsc01papers/018.PDF#page=4
[pdes]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/book/canonical/band2/ch20_pdes_synchronisation.tex#L53-L88
[pdeslab]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/docs/lehrbuch/QSS_PDES_Studie.md#L61-L119
[pdescode]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/argesim_benchmarks/qss_pdes_calendar.py#L153-L196
[pdestests]: https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/85cf1d3aaa46f7fa318cf74d5202d52e379e77dc/tests/test_qss_pdes_calendar.py#L127-L166
[sne]: https://www.sne-journal.org/fileadmin/user_upload_sne/SNE_Issues_OA/SNE_16_2/sne.16.2.pdf#page=17
[hla]: https://sigsim.acm.org/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-21-HLATimeManagement.pdf#page=16
[pqss]: https://doi.org/10.1016/j.jpdc.2017.02.011
[compiler]: https://staff.cs.manchester.ac.uk/~rizos/papers/pads01/
