> ASCII-Lesefassung. Das unveraenderte UTF-8-Original liegt in `original_reviews_utf8.zip`. Die Lesefassung ersetzt keine Originalevidenz; Unicode-Zeichen sind ausgeschrieben.

# ARGESIM Tiefenreview Anhang C: Beweise, Vertraege und Archivmatrix

**Reviewdatum:** 7. Dezember 2026. **Arbeitsart:** lesende fachliche Pruefung; keine Aenderung am Repository.

**main:** `8957cd9029ee66ba9d1eb9c313633b455290eff0` * **rev/v12-visual-didactics:** `626456e6f2127167b7db0e244ca22726bf40cd48`.

**Schweregrade:** P1 = vor einer fachlichen Freigabe vorrangig zu korrigierende falsche Funktions- oder Garantieaussage; P2 = relevanter sachlicher, mathematischer, implementierungsbezogener oder reproduktionsbezogener Fehler; P3 = begrenzte Praezisierung, Sprache oder Darstellung. Wiederholungsstellen sind keine zusaetzlichen unabhaengigen Fehler.

**Fixierte Primaerquelle:** [main](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appC_beweise_vertraege.tex) * [v12](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/626456e6f2127167b7db0e244ca22726bf40cd48/book/canonical/appendices/appC_beweise_vertraege.tex). Sofern nicht gesondert bezeichnet, gelten die Befunde fuer beide untersuchten Staende.

## Ergebnis und Umfang

Der vollstaendige kanonische Anhang C ist in beiden Revisionen bytegleich. Alle 466 Zeilen wurden gelesen. Die 456 Status-/Score-Zellen und die acht zugehoerigen Tabellenzusammenfassungen stimmen mit [labs/qss_pruefung/results/messung/kontakt_v919/extension.csv](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/labs/qss_pruefung/results/messung/kontakt_v919/extension.csv) ueberein. In den eigenstaendig nachgerechneten Beweisen zu Nullstellen, DAE-Fortsetzung, Spur, Intervall-Horner und Gronwall wurde kein neuer wesentlicher mathematischer Fehler gefunden. Zwei sprachliche Korrekturen und mehrere praezisierende didaktische Empfehlungen bleiben.

Das ist eine Aussage ueber die dokumentierten Beweise und die Uebertragung vorhandener Daten. Die 456 historischen Simulationen wurden nicht erneut ausgefuehrt. Die C++-Kerne wurden in dieser Anhangsphase nicht erneut kompiliert; die entsprechende Ausfuehrungspruefung steht bereits im Band-II-Bericht. Die dort festgestellten Implementierungs- und Benchmarkgrenzen werden durch die korrekte Darstellung eines mathematischen Vertrags nicht aufgehoben.

## C-01 * P3 * Zwei Begriffe im Beweistext korrigieren

**Fundstelle auf main und v12:** [book/canonical/appendices/appC_beweise_vertraege.tex](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/8957cd9029ee66ba9d1eb9c313633b455290eff0/book/canonical/appendices/appC_beweise_vertraege.tex), Z. 311 und 381--384.

In Z. 311 steht "Lebesque-Mass". Richtig ist **Lebesgue-Mass**. In Z. 381 kuendigt der Text eine "Integralgleichung" an; die anschliessenden Ausdruecke sind Ungleichungen, nachdem Dreiecks- und Lipschitzabschaetzung angewendet wurden. Richtig ist **Integralungleichung**. Die mathematischen Aussagen und das folgende Resultat bleiben unveraendert.

## Vollstaendig gepruefte positive Kontrollen

| Abschnitt / Zeilen auf beiden Heads | Eigenstaendige Kontrolle | Ergebnis / Voraussetzung |
|---|---|---|
| Archivmatrix, 14--269 | Alle 456 Kombinationen aus Benchmark, Verfahren und Quantisierung mit der CSV verbunden; Statusabbildung `pass->B`, `accuracy_miss->G`, `timeout->T`, `event_mismatch->E`, `solver_error->F`; angegebene Scores auf drei signifikante Stellen verglichen | 456/456 passend. Zeitueberschreitungen wurden nicht in numerische Fehler oder Erfolge umgedeutet. Alle acht Zusammenfassungen passen; 224/456 bestanden. |
| Nullstellensatz, 278--288 | Vorzeichenintervalle implizieren die Voraussetzungen des Zwischenwertsatzes; die Ableitungsschranke liefert Monotonie und mittels Mittelwertsatz den Lagefehler | `epsilon/m = 10^-4 / 0,2 s = 5*10^-4 s = 0,5 ms`. Existenz und Eindeutigkeit werden zutreffend getrennt. |
| DAE-Ast, 294--301 | Totale Ableitung von `g(t,x,z)=0`; direktes Einsetzen in das Entweichbeispiel | Fuer `z=1/(1-t)` gilt `g=0` und `g_z=1`, obwohl `z` divergiert. Die ausdruecklich verlangte zusaetzliche globale Fortsetzungsbedingung ist notwendig und sinnvoll. |
| Faltenparametrisierung, 301 | Ableitung `dz/dx=1/(2z)` gegenueber glatter Kurve `(s^(2),s)` | Die Unterscheidung zwischen Graph ueber `x`, geometrischer Kurve und zeitlich orientierter DAE-Loesung ist richtig. Die Gleichung `z^(2)=x` allein entscheidet keine Erreichbarkeit in physikalischer Zeit. |
| Lineare Stabilitaet, 303--306 | Rekursion der Differenz zweier numerischer Bahnen | Bei `z=-3`: expliziter Euler `R=-2`, impliziter Euler `R=1/4`, exakter Faktor `e^-3~=0,049787`. Richtige Aussage fuer das angegebene lineare Testproblem. |
| Sobolev-/Spursatz, 308--350 | Mittelwertdarstellung, Cauchy--Schwarz, Dichtheit, absolute Stetigkeit, Nullfortsetzung und Mollifikation vollstaendig nachvollzogen | Die angegebene, nicht optimale Spurnormschranke ist gueltig. Die Eindeutigkeit des stetigen Vertreters und `H^(1)_(0)=ker gamma_(0)` sind korrekt begruendet. |
| Intervall-Horner, 357--360 | Rationale Rechnung mit `p=s^(2)-s+3/16` | Hornerhuelle auf `[0,1]`: `[-13/16,3/16]`; `p(1/8)=5/64`, `p(3/8)=-3/64`; Ableitungshuelle `[-3/4,-1/4]`. Beide behaupteten Nullstellen koennen wie angegeben isoliert werden. |
| Gronwall, 365--395 | Fehlerdifferentialgleichung, Integration, integrierender Faktor, Einsetzen und Grenzfall `L=0` | Die Formel `e^(Lt)e_(0) + d(e^(Lt)-1)/L` und der Grenzfall `e_(0)+dt` folgen. Beide Bahnen werden ausdruecklich in der Lipschitzmenge vorausgesetzt. |
| Gronwall-Gegenbeispiel, 367 | `p=0`, `x=1+t^(2)`, `f(x)=2sqrtmax(x-1,0)` einsetzen | `x'=2t=f(x)` fuer `t>=0`; auf `[-1,1]` ist `f=0`. Das Beispiel zeigt richtig, warum eine scharf abgeschlossene Roehre allein kein Austrittsverbot beweist. |
| Reset-Erweiterung, 376 | Fehlerfortpflanzung einer Stoerung zum Zeitpunkt `t_j` | Der Zusatz `e^(L(t-t_j))Delta_j` gilt unter der genannten stetigen exakten Bahn. Dass fuer Spruenge beider Bahnen Reset-Lipschitzkonstante und Resetdefekt hinzukommen, wird korrekt ergaenzt. |
| RK4-Vertrag, 404 | Lokaler Taylorrest auf der negativen reellen Achse und kontraktive Fehlerakkumulation fuer genau `y'=-2y` | Der reine Diskretisierungsanteil `100*0,02^5/120 = 2,666...*10^-9` stimmt. Der konservative Rundungsterm veraendert die angegebene Groessenordnung nicht. Keine allgemeine RK4-Zertifizierung fuer beliebige RHS. |
| Stabilitaetstabelle, 437--466 | Angegebene Euler-/RK4-/Trapezfunktionen; Ordnungen; A-/L-Stabilitaetsabgrenzung; BDF5-Sektor; BS-Blindstelle im jeweiligen Kapitelkontext geprueft | Kein neuer bestaetigter Rechenfehler. Einordnungen sind Tabellenzusammenfassungen und benoetigen die Voraussetzungen der Hauptkapitel. |

### Warum der Spursatz hier besonders gut funktioniert

Der Text fuehrt zuerst die Schwierigkeit von Punktwerten auf Aequivalenzklassen in `L^(2)` ein und zeigt dann, welche zusaetzliche Regularitaet die Randwerte ermoeglicht. Der Beweis kontrolliert sogar die ganze Supremumsnorm. Daraus folgt die gleichmaessige Konvergenz glatter Approximationen. Die anschliessend verwendete Darstellung `u(x)=c+integral_(0)^(x)u'(s)ds` liefert die staerkere absolute Stetigkeit; diese wird nicht lediglich aus Stetigkeit behauptet. Auch die Rueckrichtung fuer `H^(1)_(0)` ist ausgefuehrt: verschwundene Randterme erlauben die Nullfortsetzung, die Stauchung schafft Abstand zum Rand, anschliessend wird mollifiziert. Das ist mathematisch tragfaehig.

Die Dreiecksfunktion in Z. 350 ist eine passende positive Kontrolle: Der Knick zerstoert die klassische Differenzierbarkeit an einem Punkt, aber nicht die schwache Ableitung in `L^(2)`; die Randspur verschwindet. Die Vergleichsfunktion `x/L` hat endliche `H^(1)`-Norm, aber keine verschwindende Spur. Dieser Unterschied ist klar und korrekt erklaert.

## Didaktische Empfehlungen ohne zusaetzlichen Fehlerbefund

1. **Gronwall-Satz entlasten, Z. 367.** Der Satz enthaelt Voraussetzungen, ein Gegenbeispiel und eine Bootstrap-Diskussion in einer sehr langen TeX-Zeile. Die Voraussetzungen in vier kurze Punkte aufteilen: Regularitaet von `p`, Anfangsfehler/Defekt, gemeinsame Lipschitzmenge und Inklusion beider Bahnen. Das Gegenbeispiel anschliessend in eine eigene Bemerkung setzen. Der Inhalt ist richtig; die gegenwaertige Satzstruktur erschwert das Erkennen der eigentlichen Voraussetzungen.
2. **Tabellenueberschrift qualifizieren, Z. 442--446.** "Zentrale Verfahren" ist genauer als "alle kanonischen Verfahren": Eine kompakte Ueberblickstabelle kann Spezialmethoden, Raumdiskretisierungen und alle Implementierungsvarianten nicht vollstaendig abbilden.
3. **Symplektizitaet in der Tabellenlegende verankern, Z. 460.** Ein kurzer Verweis auf Hamiltonstruktur, regulaere holonome Bindungen und den Zwangsloeservertrag verhindert, dass die Zeile als Aussage ueber beliebige gedaempfte/angeregte Kraefte gelesen wird. Die ausfuehrlichere Problematik des allgemeinen RATTLE-Abschnitts ist bereits in Band II dokumentiert; hier wird sie nicht nochmals als neuer unabhaengiger Fehler gezaehlt.
4. **C++-Ausschnitt als Ausschnitt kenntlich lassen, Z. 407--429.** Die Funktionen benoetigen die umgebenden Definitionen von `AllocGuard`, Zaehlern und Includes. Der Verweis auf die vollstaendige Quelldatei ist vorhanden. Es waere irrefuehrend, aus diesem Kontextausschnitt einen eigenstaendig kompilierbaren vollstaendigen Beispiel-Translation-Unit zu machen, ohne diese Definitionen mitzuliefern.

## Reproduzierbare Evidenz und Grenzen

`audit_sources.py --repo <checkout> --output <externes-verzeichnis>` liefert die 456 Einzelvergleiche, acht Zusammenfassungen, Quellenhashes und den verwendeten Commit. Die tatsaechlichen Laeufe fuer beide Heads stehen in `main/source_audit.json` und `v12/source_audit.json`. Beide Laeufe endeten mit Exitcode 0; `matrix456.pass` ist wahr und `mismatches` leer.

Die Beweise wurden algebraisch geprueft. Die Archivwerte wurden nachgerechnet bzw. uebertragen, aber nicht durch 456 neue Simulationslaeufe erzeugt. Eine zusaetzliche formale Beweisassistentenpruefung, neue vollstaendige Solvervalidierung und vollstaendige PDF-Neuerstellung gehoerten nicht zu dieser Teilpruefung. Die visuelle Figuren-/Satzpruefung wird im separaten Hauptbericht gefuehrt.
