# Verstaendliche Ingenieurmathematik fuer ARGESIM

## Gewuenschte Lehrhaltung

Der vom Nutzer benannte Bezug ist Lothar Papulas *Mathematik fuer Ingenieure
und Naturwissenschaftler*. Die Verlagsdarstellung und das Vorwort nennen
anschauliche technische Anwendungen, erklaerende Abbildungen, Aufgaben nach
Abschnitten und ausfuehrlich kommentierte Loesungen mit Zwischenschritten.
Diese Merkmale bestimmen die gewuenschte Erklaertiefe; die Formulierungen
und Beispiele fuer ARGESIM werden eigenstaendig entwickelt.
[Papula, Band 1, 16. Auflage, 2024](https://link.springer.com/book/10.1007/978-3-658-45802-7).

Die folgenden Regeln sind der konkrete Redaktionsstandard fuer dieses Buch.
Sie gelten fuer Einleitungen, Haupttext, Mathematik, Programme, Beispiele,
Uebungen, Loesungen, Anhaenge und Bildunterschriften. Ein Thema erhaelt so viel
Raum, wie seine Voraussetzungen und seine tragenden Gedankenschritte brauchen.
Die Zahl der Seiten oder Absaetze ist kein eigenstaendiges Kuerzungsziel.

## Eine zusammenhaengende Lehreinheit

1. **Technische Frage.** Zuerst wird erklaert, welches System betrachtet wird,
   welche Groesse gesucht ist und weshalb die Frage praktisch relevant ist.
   Ein bereits eingefuehrtes Modell wird nach Moeglichkeit weiterverwendet.
2. **Bild und Groessen.** Eine Skizze macht Geometrie, Verlauf, Bilanzraum oder
   Ereignisfolge sichtbar. Symbole, Indizes, Koordinaten und Einheiten werden
   vor der ersten Rechnung eingefuehrt. Ein Bild beantwortet eine bestimmte
   Frage und braucht einen entsprechenden Verweis im Text.
3. **Modellannahmen.** Anfangs- und Randdaten, Regularitaet, Parameterbereiche
   und Vereinfachungen werden am Modell erlaeutert. Mathematische Annahmen
   werden mit ihrer Bedeutung fuer das technische Problem verbunden.
4. **Herleitung.** Jede tragende Umformung erhaelt eine Begruendung. Bei einem
   neuen Verfahren werden Zwischengroessen ausgeschrieben. Bekannte Algebra
   darf spaeter zusammengefasst werden, nachdem der Lernweg eingefuehrt ist.
5. **Vollstaendiges Zahlenbeispiel.** Der Leser sieht Eingaben, Einheiten,
   Zwischenergebnisse, Rundung und Ergebnis. Die Rechnung endet mit einer
   Interpretation: Groessenordnung, Vorzeichen, Grenzfall und Aussagegrenze.
6. **Algorithmus und Programm.** Erst jetzt wird die Rechnung systematisiert.
   Ein- und Ausgaben, gespeicherter Zustand, Schleifen, Abbruch, Fehlerfaelle
   und Kosten erhalten einen nachvollziehbaren Vertrag. Pseudocode erklaert
   die Methode; Python/C++ erlaeutert die konkrete ausfuehrbare Umsetzung.
7. **Kontrolle und Grenzen.** Ein kleiner Vergleich oder ein gezieltes
   Gegenbeispiel zeigt, unter welchen Voraussetzungen die Aussage traegt.
   Ergebnis, Referenzwert, obere Schranke, Toleranz und Messwert werden
   sprachlich und mathematisch auseinandergehalten.
8. **Uebung und Vertiefung.** Zunaechst wird der bekannte Rechenweg an einer
   Variante angewandt. Eine Vertiefung veraendert gezielt eine Voraussetzung
   oder verbindet mehrere bereits erklaerte Bausteine. Die Musterloesung
   enthaelt Begruendung und Kontrollwerte, einschliesslich relevanter Einheiten.

Diese Reihenfolge ist eine Orientierung fuer den Gedankengang. Sie verlangt
keine acht gleichfoermigen Kaesten und keine fingierte Unterrichtsszene.
Zusammenhaengende Prosa soll die mathematischen Schritte miteinander verbinden.

## Sprache und fachliche Reichweite

Ein Absatz entwickelt einen Gedanken. Sein erster Satz benennt den Gegenstand;
die folgenden Saetze erklaeren Ursache, Rechnung oder Konsequenz. Uebergaenge
machen sichtbar, warum die naechste Groesse oder Methode gebraucht wird.
Fachbegriffe bleiben praezise. Eine neue Abkuerzung erhaelt bei ihrer Einfuehrung
eine ausgeschriebene Bezeichnung und eine konkrete Bedeutung im Beispiel.

Worte wie "garantiert", "immer", "exakt", "stabil", "konvergent" oder
"validiert" benoetigen einen klaren Bezug und die passenden Voraussetzungen.
Eine obere Fehlerschranke ist kein gemessener Fehler. Ein Iterationsbudget
beweist keine Divergenz. Ein Eingangsmonitor ist kein Fehlerzertifikat.
Eine numerische Referenz prueft eine andere Aussage als ein physikalisches
Experiment. Die benoetigte Praezisierung gehoert an die betreffende Aussage.

Ein Fachtext darf ausfuehrlich sein. Wiederholungen werden dort eingesetzt,
wo eine neue Anwendung eine bekannte Idee erneut einordnet. Sachlich gleiche
Definitionen erhalten eine gemeinsame Fassung und passende Querverweise.
Ein notwendiger Zwischenschritt wird nicht durch "offensichtlich" oder
"man sieht sofort" ersetzt.

## Programme als erklaerte Mathematik

Ein Listing wird vor seiner ersten Zeile vorbereitet: mathematische Aufgabe,
Eingaben, Rueckgabe und Fehlerfaelle sind bereits bekannt. Danach werden
die zentralen Variablen und Schritte auf die Herleitung zurueckgefuehrt.
Der Leser muss erkennen koennen, ob es sich um Lehrpseudocode, einen kleinen
ausfuehrbaren Helfer oder die produktive Solver-API handelt.

Werden Endlichkeit, Dimension, Zeitschrittfortschritt oder ein Budget im Text
versprochen, prueft der dazugehoerige ausfuehrbare Code genau diesen Vertrag.
Bei begrenzten Optimierungslaeufen werden ein berechneter Kandidat und eine
nachgewiesene Konvergenz unterschieden. Testfaelle haben eine unabhaengige
mathematische Erwartung und pruefen den Fehlerfall ebenso wie einen passenden
gueltigen Fall.

## Durchgehender Einstieg in Neural Operators

Der Einstieg fuehrt zunaechst von einer Funktion zu einer anderen Funktion.
Am Waermeleitungsmodell kann ein Anfangsprofil bei festgelegtem Gebiet,
Diffusionskoeffizienten, Randbedingungen und Ausgabezeit einem spaeteren
Profil zugeordnet werden. Zwei Sinusmoden machen die unterschiedliche
Daempfung sichtbar und erlauben eine Handrechnung.

Erst danach folgen Abtastung, Vektor der Stuetzwerte, Transformation,
gelernte Gewichte und Rekonstruktion. Operator, Diskretisierung und konkrete
Netzauswertung erhalten unterschiedliche Bezeichnungen. Geteilte Parameter
auf verschiedenen Gittern sind keine automatische Garantie identischer
diskreter Ergebnisse oder einer beliebigen Randbedingung. Die lokale
Implementierung wird gesondert gegen diese Aussagen geprueft.

Diese begriffliche Grundlage folgt der Einordnung von Operatornetzen als
Abbildungen zwischen Funktionenraeumen; fuer FNO wird die Parametrisierung
im Fourierraum als eigener Konstruktionsschritt eingefuehrt.
[Kovachki et al., JMLR 24(89), 2023](https://jmlr.org/papers/v24/21-1524.html);
[Li et al., Fourier Neural Operator, arXiv:2010.08895](https://arxiv.org/abs/2010.08895).
Lehrkonstruktion, publizierte Methode, lokaler Prototyp und tatsaechlich
vermessene Variante bleiben in jeder Architekturkarte erkennbar.

## Abbildungen und Bildunterschriften

Jede Abbildung wird in der endgueltigen Satzbreite beurteilt. Benennungen,
Achsen, Einheiten, Legende und massgebliche Parameter muessen lesbar bleiben.
Dichte Darstellungen duerfen in mehrere Abbildungen aufgeteilt werden.
Der freie Platz wird fuer Orientierung und Erklaerung genutzt.

Eine Caption benennt den dargestellten Fall und die beabsichtigte Aussage.
Bei Ergebnisbildern nennt sie die relevante Vergleichsgroesse und die Grenze
der Interpretation. Eine schematische Zeichnung wird als solche erkennbar;
Zahlenbilder bleiben an Generator, Daten und Auswertung gebunden. Geaenderte
Figuren erhalten zugleich passende Textverweise und Registereintraege.

## Forschungsgrundlage und praktische Folgerung

Renkl und Atkinson beschreiben den schrittweisen Uebergang von ausgearbeiteten
Beispielen zu eigenstaendigem Problemloesen. Fuer unser Buch folgt daraus die
Redaktionsentscheidung: vollstaendige Beispielrechnung, dann angeleitete
Variante, anschliessend selbststaendige Uebung. Umfang und Hilfen richten sich
nach dem bereits eingefuehrten Wissen.
[Renkl und Atkinson, Educational Psychologist 38(1), 2003](https://www.tandfonline.com/doi/abs/10.1207/S15326985EP3801_3).

Chi und Mitautoren untersuchten Selbsterklaerungen beim Lernen an
Mechanikbeispielen. Erfolgreichere Lernende verknuepften Rechenschritte
haeufiger mit Prinzipien und Anwendungsbedingungen. Die Untersuchung
begruendet keine universelle Garantie fuer ein bestimmtes Buchlayout.
Unsere praktische Folgerung ist, bei entscheidenden Schritten auch das
"Warum" und die benoetigte Voraussetzung zu erklaeren.
[Chi et al., Cognitive Science 13, 1989, Originalarbeit](https://education.asu.edu/sites/g/files/litvpz656/files/lcl/chibassoklewisreimannglaser_0.pdf).

Fachrecherche dokumentiert pro strittiger Aussage die Originalquelle,
Fassung, genaue Aussage, Voraussetzungen, verwendete Vereinfachung und den
Bezug zum lokalen Code. Ein Abstract kann ein Thema einordnen; ein konkret
beanspruchter Satz benoetigt seinen genauen Wortlaut und seine Hypothesen.
Fehlender Zugriff oder eine offene Herleitung bleiben sichtbar.

## Lesetest vor Abschluss einer Lehreinheit

Der unabhaengige Leser muss aus dem Abschnitt erklaeren koennen:

- Welche Groesse gesucht ist und was das Modell voraussetzt.
- Wofuer jedes neue Symbol und jeder wesentliche Rechenschritt steht.
- Wie das Zahlenbeispiel einschliesslich der Zwischenergebnisse entsteht.
- Welche Gleichung der Pseudocode beziehungsweise die Codezeile umsetzt.
- Was das Ergebnis belegt und welche Aussage es noch nicht erlaubt.
- Wie die anschliessende Uebung mit dem eingefuehrten Wissen geloest wird.

Fehlende Antworten fuehren zu einer gezielten Ergaenzung. Eine formal
vollstaendige Checkliste allein belegt noch keine verstaendliche Erklaerung.
