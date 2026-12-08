> ASCII-Lesefassung. Das unveraenderte UTF-8-Original liegt in `original_reviews_utf8.zip`. Die Lesefassung ersetzt keine Originalevidenz; Unicode-Zeichen sind ausgeschrieben.

# ARGESIM Anhang A -- Tiefenreview: Notation, Glossar und mathematische Voraussetzungen

**Reviewdatum:** 7. Dezember 2026. **Arbeitsart:** lesende fachliche Pruefung; keine Aenderung am Repository.

**main:** `8957cd9029ee66ba9d1eb9c313633b455290eff0` * **rev/v12-visual-didactics:** `626456e6f2127167b7db0e244ca22726bf40cd48`.

**Schweregrade:** P1 = vor einer fachlichen Freigabe vorrangig zu korrigierende falsche Funktions- oder Garantieaussage; P2 = relevanter sachlicher, mathematischer, implementierungsbezogener oder reproduktionsbezogener Fehler; P3 = begrenzte Praezisierung, Sprache oder Darstellung. Wiederholungsstellen sind keine zusaetzlichen unabhaengigen Fehler.

**Fixierte Primaerquelle:** [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex) * [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appA_notation_glossar.tex). Sofern nicht gesondert bezeichnet, gelten die Befunde fuer beide untersuchten Staende.

## Urteil

Anhang A bietet eine nuetzliche gemeinsame Notation. Die bandabhaengigen Symboltabellen, die Trennung von Zustaenden und Parametern sowie die ausdruecklich modellabhaengigen Kovarianzeinheiten sind sinnvoll. Vor einer fachlichen Freigabe muessen jedoch mehrere Glossareintraege enger gefasst werden. Besonders relevant sind **FSAL, Neural Operators, konforme Vorhersage, RATTLE und Superdense-Zeit**. Hier koennen kurze, scheinbar allgemeine Definitionen falsche Implementierungsvertraege vermitteln.

Der vollstaendige Anhang mit 269 Quellzeilen und die vier eingebundenen Notationsdateien wurden gelesen. Ihre Inhalte sind auf den zwei geprueften Staenden identisch. Die nachfolgenden Befunde gelten deshalb fuer beide Staende. Das ist eine inhaltliche und mathematische Pruefung; ein vollstaendiger neuer Buchsatz wurde dafuer nicht erstellt. [Anhang A, Z. 1--269](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L1-L269)

## A-01 * P2 * FSAL-Bedingungen brauchen eine erste Stufe am Startpunkt

Der Eintrag nennt nur $c_s=1$ und $a_{sj}=b_j$. Das reicht fuer ein allgemeines RK-Tableau nicht. Das implizite Euler-Verfahren mit $A=b=c=1$ erfuellt genau diese beiden Bedingungen. Seine erste Stufe des naechsten Schritts liegt aber am naechsten Endpunkt und kann nicht durch die alte Endsteigung ersetzt werden. Das ist ein direktes mathematisches Gegenbeispiel zur unbeschraenkten Formulierung. [Anhang A, Z. 163](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L163)

Fuer die im Buch verwendeten expliziten FSAL-Paare muss zusaetzlich die erste Stufe am Eingang liegen: $c_1=0$ und $a_{1j}=0$. Bei unveraendertem Vektorfeld und identischem Uebergabezustand gilt dann $k_s^{(n)}=f(t_{n+1},y_{n+1})=k_1^{(n+1)}$. Nach Reset, Moduswechsel oder einer Aenderung der RHS-Parameter ist der Puffer neu zu bestimmen. Eine abgelehnte Probe verschiebt den Eingang nicht; ihre Endsteigung darf aber nicht zur naechsten Anfangssteigung werden. Die Gegenprobe ist in `root_abe/mathchecks.json` dokumentiert.

**Ersatzvorschlag:** "FSAL bezeichnet bei den hier verwendeten expliziten RK-Paaren die Wiederverwendung der letzten Stufe eines akzeptierten Schritts als erste Stufe des naechsten. Dafuer liegen erste und letzte Stufe an den jeweiligen Schrittendpunkten, und letzte Tableauzeile und Ausgabengewichte stimmen ueberein. Resets und RHS-Aenderungen invalidieren die gespeicherte Steigung."

## A-02 * P2 * Konforme Vorhersage: Kalibrierung und Test muessen gemeinsam betrachtet werden

Der Glossarsatz verlangt lediglich austauschbare Kalibrierdaten und behauptet pauschal einen Bruch der Austauschbarkeit unter OOD. Entscheidend ist die gemeinsame Austauschbarkeit der relevanten Kalibrier- und neuen Testbeispiele beziehungsweise Scores, bei regelgerecht getrenntem Training und Modellauswahl. Eine Verschiebung gegenueber dem Training zerstoert die Garantie nicht allein dann, wenn Kalibrierung und Einsatz weiterhin aus derselben geeigneten Verteilung stammen. Umgekehrt genuegt interne Austauschbarkeit der Kalibrierdaten nicht, wenn der neue Testfall systematisch anders verteilt ist. [Anhang A, Z. 186](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L186)

Eine verletzte Voraussetzung beseitigt die allgemeine Garantie; daraus folgt nicht logisch, dass die empirische Abdeckung in jedem Versuch tatsaechlich unter das Ziel faellt. Ebenso ist die endliche Testquote keine deterministische Untergrenze des Satzes. Die Primaerdarstellung unterscheidet marginale Abdeckung, die Zufaelligkeit des Kalibriersatzes und gemessene Testabdeckung ausdruecklich: [Angelopoulos/Bates, Abschnitte 1 und 3 sowie Anhang C](https://arxiv.org/html/2107.07511v6).

**Ersatzvorschlag:** "Konforme Vorhersage kalibriert Vorhersagemengen ueber Rangstatistiken unabhaengiger Kalibrierdaten. Unter den Austauschbarkeits- und Trennungsannahmen des verwendeten Verfahrens gilt eine marginale Abdeckung fuer neue Testbeispiele. Eine Verteilungsverschiebung zwischen Kalibrierung und Einsatz kann diese Garantie aufheben; die empirische Abdeckung ist zusaetzlich zu messen." Der eigenstaendige Review von Anhang D erlaeutert, weshalb dessen konkreter `ParameterHoldoutSplit` nicht allein aufgrund seines Namens als nicht austauschbar gelten darf.

## A-03 * P2 * Neural Operators ueber Funktionenraeume und Diskretisierungen definieren

"Integraloperatoren statt fester Pixelkerne" beschreibt eine wichtige Konstruktionslinie, bildet aber keine hinreichend allgemeine Definition des gesamten im Buch behandelten Feldes. Vor allem darf die Abgrenzung nicht so gelesen werden, dass ein NO keine lokalen Faltungszweige haben duerfte: Der eigene LocalNO-Prototyp besitzt gerade einen solchen Zweig. [Anhang A, Z. 188](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L188)

Die klare Einstiegsfrage lautet: Welche Funktion wird eingegeben, welche Funktion ausgegeben, welche physikalischen Parameter und Randbedingungen gehoeren zum Eingangsraum? Danach folgt die Frage, wie dieselbe Parametrisierung auf unterschiedlichen Diskretisierungen ausgewertet wird. Die gemeinsame Parametrisierung allein garantiert weder einen kleinen Gittertransferfehler noch korrekte Randbedingungen. Die [JMLR-Primaerarbeit von Kovachki et al.](https://www.jmlr.org/papers/v24/21-1524.html) beschreibt Funktionenraumabbildungen und geteilte Parameter ueber Diskretisierungen; die Band-III-Pruefung untersucht die zusaetzliche Diskretisierungs- und Implementierungsproblematik.

**Ersatzvorschlag:** "Ein Neural Operator ist ein parametrisiertes lernendes Modell fuer eine Abbildung zwischen Funktionenraeumen. Seine numerische Realisierung soll dieselben gelernten Parameter auf geeigneten Diskretisierungen der Ein- und Ausgabefunktionen verwenden koennen. Integral-, Spektral-, Graph- und lokale Bausteine sind moegliche Realisierungen; ihre Transfergenauigkeit und physikalischen Eigenschaften sind gesondert zu pruefen."

## A-04 * P2 * RATTLE-Eigenschaften an den mechanischen Vertrag binden

Der Eintrag bezeichnet RATTLE ohne Einschraenkung als zeitsymmetrisch, symplektisch und von zweiter Ordnung fuer mechanische Systeme mit holonomen Bindungen. Fuer das im Buch benutzte konservative separierbare Hamilton-System mit regulaeren Bindungen, konsistentem Start und ausreichend genau geloesten Zwangsgleichungen ist das die richtige Richtung. Fuer beliebige geschwindigkeitsabhaengige Daempfung oder zustandsabhaengige Schrittwahl folgt daraus jedoch keine solche Gesamteigenschaft. [Anhang A, Z. 170](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L170)

Die Band-I-/III-Reviews weisen die konkrete Verbindung zum gedaempften C07-Stiftpendel und die Unterscheidung zwischen Bindungserfuellung und Bahnfehler nach. In das Glossar gehoeren diese Voraussetzungen knapp hinein. "Exakte Projektion" sollte nicht als exakte Position oder Geschwindigkeit der kontinuierlichen Loesung erklaert werden.

## A-05 * P3 * Symplektizitaet und Langzeit-Energieaussage getrennt erklaeren

Die Definition vermischt die Erhaltung der symplektischen Zweiform mit einer Langzeitaussage der Rueckwaertsfehleranalyse. Analytizitaet und ein geeignet beschraenktes Gebiet sind Bedingungen solcher Langzeitresultate, nicht Teil der Definition eines symplektischen Schrittabbilders. Der Leser sollte zuerst die geometrische Eigenschaft erhalten und erst danach den bedingten Nutzen fuer die Energie. [Anhang A, Z. 173](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L173)

Auch eine modifizierte Hamilton-Funktion wird im allgemeinen Rueckwaertsfehlerargument nur bis zu einem kontrollierten, sehr kleinen Rest erhalten. Die vorsichtige Aussage ueber die physikalische Energie im letzten Halbsatz ist bereits hilfreich. Ein genauerer zweiter Satz lautet: "Unter zusaetzlichen Regularitaets-, Beschraenktheits- und Schrittweitenbedingungen erklaert die Rueckwaertsfehleranalyse eine nahezu erhaltene modifizierte Energie ueber lange endliche Zeiten." [Hairer, *Challenges in Geometric Numerical Integration*, Abschnitte 1--2](https://www.unige.ch/~hairer/preprints/hairer-pisa.pdf).

## A-06 * P2 * Ein raeumlicher Limiter allein macht kein vollstaendiges Verfahren TVD

Der Eintrag schreibt dem Limiter unmittelbar die Nichterhoehung der Gesamtvariation zu. Die Eigenschaft betrifft die vollstaendige Diskretisierung mit ihren Fluessen, Randbedingungen, Zeitintegrator und zulaessiger Schrittweite. Ein Minmod-Baustein erlaubt diese Aussage unter geeigneten Bedingungen; ein beliebiger anschliessender Zeitintegrator uebernimmt sie nicht automatisch. [Anhang A, Z. 174](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L174)

Das ist im Gesamtwerk relevant, weil Band I die Methodenwahl mit TVD verbindet und das Minmod-Listing in Band III durch einen festen kleinen Nennerzusatz selbst einen Gegenfall erzeugt. Die Korrektur sollte daher Glossar, Auswahlgrafik und konkrete Implementierung gemeinsam erreichen. **Vorschlag:** "TVD-Limiter werden eingesetzt, um unter den Bedingungen des vollstaendigen Verfahrens die Gesamtvariation nicht zu erhoehen; dazu gehoeren geeignete Zeitintegration und CFL-Grenzen."

## A-07 * P2 * HyperTime ordnet Zeitpaare, nicht saemtliche gleichzeitig eintreffenden Aktionen

Eine lexikografische Ordnung von $(t,k)$ unterscheidet Ereignisse mit verschiedenen Mikrostufen. Zwei Aktionen mit demselben Paar bleiben jedoch gleichzeitig. Sie benoetigen entweder eine definierte zusaetzliche Prioritaetsregel oder die im Parallel-DEVS-Formalismus beschriebene gemeinsame Bag-/Konfluenzbehandlung. Eine lexikografische Zeitdarstellung beweist ausserdem weder Deadlockfreiheit noch endlichen Makrofortschritt. [Anhang A, Z. 180](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L180)

**Ersatzvorschlag:** "Superdense-Zeit trennt Makrozeit und logische Mikrostufe und ordnet die Paare lexikografisch. Gleichzeitige Ereignisse mit identischem Paar werden nach dem ausdruecklich festgelegten Koordinations- oder Prioritaetsvertrag verarbeitet." Der Begriff Lookahead sollte daneben zwischen einer nichtnegativen unteren Grenze und der fuer bestimmte Fortschrittsargumente benoetigten strikt positiven Grenze unterscheiden. [Anhang A, Z. 181](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L181)

## A-08 * P2 * Die Symboltabelle darf keine bereits bewiesene Fehlerabsicherung unterstellen

Die Erlaeuterung "Fehlergesicherte Surrogat-Rueckkopplung" fasst OOD-Kennzahl, Mischgewicht, Konformquantil und Residuum zusammen. Ein Score, eine weiche Mischung und ein statistisches Intervall bilden fuer sich kein deterministisches Fehlerzertifikat. [Anhang A, Z. 132](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L132)

Der zugehoerige Band-III-Befund B3A-01 zeigt konkret, dass die beschriebene Zertifikatspruefung nicht zum ausgefuehrten `HybridCorrectedSolver` gehoert. Fuer die Symboltabelle ist "Surrogatueberwachung, UQ und hybride Rueckkopplung" korrekt. "Fehlergesichert" darf erst verwendet werden, wenn Fehlerziel, Norm, Schranke, Gueltigkeitsbereich und Verhalten bei fehlendem Zertifikat ausdruecklich erfuellt sind.

## A-09 * P2/P3 * DES, DEVS, IEEE 754 und ULP richtig auseinanderhalten

Die gemeinsame Zeile "DES / DEVS" vermischt Simulationsansatz und Spezifikationsformalismus. Zwei getrennte Eintraege sind noetig: **DES -- Discrete-Event Simulation**; **DEVS -- Discrete Event System Specification**. [Anhang A, Z. 215](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L215)

IEEE 754 umfasst binaere und dezimale Gleitkommaarithmetik. Eine korrekte kurze Zeile lautet "Standard fuer Gleitkommaarithmetik; hier ueberwiegend binary64". Das ist durch den [offiziellen IEEE-Standardumfang](https://standards.ieee.org/ieee/754/6210/) unmittelbar belegt. [Anhang A, Z. 222](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L222)

ULP ist kein ueberall gleicher "kleinster Gleitkomma-Abstand". Es bezeichnet den lokalen Stellenwert beziehungsweise Abstand auf der Skala eines konkreten Werts; an Binadengrenzen ist auch die Richtung des Nachbarn zu beachten. Die unabhaengigen Python-Kontrollen liefern `ulp(1)=2.220446049250313e-16`, `ulp(1e8)=1.4901161193847656e-8`, `ulp(0)=4.9406564584124654e-324`. Gerade fuer die Ereigniszeitargumentation im Buch ist dieser Unterschied wesentlich. [Anhang A, Z. 240](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L240)

## A-10 * P3 * Kleinere Notations- und Sprachkorrekturen

| Fundstelle | Befund | Konkrete Verbesserung |
|---|---|---|
| [Anhang A, Z. 43](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L43) | Dezimalkomma wird auch fuer saemtliche Abbildungen zugesagt; mehrere Achsen verwenden Punkte. | Entweder Formatierung vereinheitlichen oder die Konvention auf den Fliesstext begrenzen und Code-/Bildausnahmen nennen. |
| [Anhang A, Z. 165](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L165) | Jede Konditionszahl wird dimensionslos genannt. | "Relative Konditionszahl" schreiben; absolute Konditionsmasse koennen Einheiten tragen. |
| [Anhang A, Z. 190](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L190) | POD-"energetische Kontrolle" kann als Dynamikfehlergarantie gelesen werden. | Auf abgeschnittene Snapshot-Singularwerte in der definierten Norm beschraenken; ROM-Trajektorie und Stabilitaet separat pruefen. |
| [Anhang A, Z. 161](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L161) | Gleiche ESDIRK-Diagonale suggeriert immer nur eine LU-Zerlegung. | Wiederverwendung bei unveraendertem bzw. eingefrorenem Jacobian und unveraenderter Schrittweite nennen. Gleicher Diagonalkoeffizient allein friert den Jacobian nicht ein. |
| [Anhang A, Z. 155](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L155) | CFL<=1 steht als generelle explizite Nachbarnbedingung. | Als Bedingung des konkret gemeinten Stencils und Zeitschritts kennzeichnen; mehrstufige Verfahren erweitern den numerischen Abhaengigkeitsbereich. |

## Vollstaendigkeit und positive Ergebnisse

Die Basisnotation, mathematischen Symbole, Band-II-Ergaenzungen, Band-III-Ergaenzungen, das Glossar und das Abkuerzungsverzeichnis wurden vollstaendig gelesen; die folgenden positiven Feststellungen sind bewusst enger als eine allgemeine Freigabe.

| Bereich | Ergebnis |
|---|---|
| Gemischte Zustandseinheiten und Jacobian | Die dimensionsabhaengigen Eintraege sind beruecksichtigt; ein Jacobian muss nicht global die Einheit 1/s besitzen. [Anhang A, Z. 62](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L62) |
| Maschinenpraezision | $2^{-52}$ ist als Abstand bei 1 fuer binary64 richtig; nicht stillschweigend mit der Rundungseinheit $2^{-53}$ gleichsetzen. [Anhang A, Z. 79](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L79) |
| Strenger Break-even | $\max\{1,\lfloor T_{amort}/(t_{step}-t_{ovh})\rfloor+1\}$ fuer positive marginale Einsparung behandelt den Gleichheitsfall korrekt. [Anhang A, Z. 127](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L127) |
| Kovarianzen | Modellabhaengige Kovarianzeinheiten sind ausdruecklich vorgesehen. [Anhang A, Z. 135](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L135) |
| Offset-free MPC | Der Eintrag nennt Durchfuehrbarkeit, Stabilitaet, Detektierbarkeit und konsistentes Stoermodell; diese Vorsicht ist vorbildlich und sollte in die Musterloesung III.11.4 uebernommen werden. [Anhang A, Z. 189](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appA_notation_glossar.tex#L189) |
| Bandabhaengige Einbindung | Die Schalter und vier Notationsdateien sind auf beiden Staenden gleich; keine durch diese Pruefung belegte neue Einbindungsabweichung. |

## Empfohlene Ueberarbeitung

Zuerst A-01 bis A-08 zusammen mit den betroffenen Kapitelstellen korrigieren. Anschliessend Abkuerzungen und lokale Einheiten bereinigen. Fuer die Lesbarkeit genuegt je Glossarbegriff eine Definition und ein kurzer Satz zu den entscheidenden Voraussetzungen. Lange Methodennamenlisten sind weniger hilfreich als ein eindeutiger mathematischer Vertrag. Die vorgeschlagenen Ersatztexte sind Reviewvorschlaege; die Repositorydateien wurden nicht geaendert.

## Nachweise

`root_abe/source_manifest.json` dokumentiert Hashgleichheit; `mathchecks.json` enthaelt das FSAL-Gegenbeispiel und ULP-Werte. Die unabhaengigen Rechen- und Implementierungskontrollen in den drei Band-Reviews bleiben die Detailnachweise fuer RATTLE, Ereignisse, TVD, NO und Hybrid-UQ. Externe Quellen wurden am 7. Dezember 2026 geprueft. Die Befunde unterscheiden Definitionsfehler, fehlende Voraussetzungen und redaktionelle Praezisierung; diese Kategorien duerfen bei der Ueberarbeitung nicht pauschal als gleich schwere Rechenfehler behandelt werden.
