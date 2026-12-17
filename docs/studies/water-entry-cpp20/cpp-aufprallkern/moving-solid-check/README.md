# Bewegte Kugel: geometrische Volumen- und Flussbilanz

Eigenständiges C++20-Prüfmodul für Stufen 10–12. Eine vorgegebene Kugel wird
in einem geschlossenen, dreidimensionalen kartesischen Gebiet entlang x
übersetzt. Zellanteile ändern sich tatsächlich und kontinuierlich; eine
Zelle kann neu Flüssigkeitsvolumen bekommen oder ganz vom Festkörper
eingenommen werden. Keine Zellzentrum-Binärmaske.

**Gültigkeitsgrenze:** analytische Kugel, vorgeschriebene gerade
x-Translation und numerische Querquadratur; kein bewegter LBM-/FV-Solver,
keine physikalisch gelöste Wasserströmung, keine VOF-Wasseroberfläche,
keine Kraft aus dem Fluid und kein Cornell-Messdatenabgleich. Das Modul
gibt kein Modell für Freischalten/Initialisieren von populationslosen
LBM-Zellen oder gekoppelte Druckprojektion vor.

## 10 · Zellgeometrie und Eigentum

Für ein festes (y,z) liefert die Kugel die exakte x-Sehne
`[cx - sqrt(R²-(y-cy)²-(z-cz)²), cx + sqrt(...)]` oder die leere Menge.
Das Festkörpervolumen wird durch Überlappung dieser Sehne mit dem
x-Zellintervall berechnet. Die (y,z)-Fläche jeder Zelle wird mit gleichen
Mittelpunktsgewichten integriert. Dementsprechend sind die x-Überlappungen
exakt, die dreidimensionalen Volumina aber quadraturabhängig:

    V_f^0 = h³ - V_s^0
    V_f^1 = h³ - V_s^1

`V_s^0` und `V_s^1` werden jeweils aus der Kugelgeometrie an der
alten bzw. neuen Position ermittelt, **nicht** aus einem
Massenupdate oder Flussbilanzrest. Erst danach wird die Bilanz geprüft.
Der geometrische Intervallschnitt setzt einen leeren Schnitt auf Länge
null; das ist keine Begrenzung oder Korrektur eines berechneten
Zellzustands. Ausgewertete Zellwerte außerhalb [0,h³] werden abgelehnt,
nicht geclippt.

Jede x-Fläche hat genau einen globalen Index (i,j,k) und einen
Flusswert in positiver x-Richtung. Die Zellen links und rechts verwenden
denselben Wert mit entgegengesetztem Vorzeichen. y- und z-Flüsse sind
hier null. Gebietsgrenzen bleiben geschlossen; eine aus dem Gebiet
tretende Kugel ist kein zulässiger Testfall.

## 11 · Geometrischer Erhaltungssatz (GCL)

Mit vorzeichenbehafteter Verschiebung d und der alten
Festkörperindikatorfunktion I₀ gilt für eine Fläche bei x_f:

    Q_s(x_f) = integral_transverse integral_[x_f-d,x_f] I₀(x,y,z) dx dy dz
    V_s^1 - V_s^0 = Q_s,left - Q_s,right

Die Gleichung folgt aus `I₁(x) = I₀(x-d)` und Verschiebung der
Integrationsgrenzen. Die Flächenwerte entstehen aus **separaten**
Schnitten der Start-Sehne mit den gesweepten x-Intervallen; es wird
kein Fluss aus den geforderten Zellrestwerten rückgerechnet. Das gleiche
Querquadraturmaß wird für Geometrie und Sweep benötigt. Bei positiver
Translation ist Q_s nichtnegativ, bei negativer nichtpositiv.

Für die synthetische Kontrolle wird unterstellt, dass sich Festkörper-
und Fluidvolumenfluss an jeder x-Fläche aufheben (`Q_f = -Q_s`).
Damit muss pro Zelle gelten:

    V_f^1 - V_f^0 + Q_f,right - Q_f,left = 0

Das ist ein hergestellter Flussvertrag für Geometrie, **keine** Aussage
über einen realen Fluid-Volumenstrom oder die Druckkräfte. Insbesondere
wird keine Geschwindigkeit in den engen, teilgefüllten Zellen
rekonstruiert.

## 12 · Massentransport, Impulsbuchhaltung und Fehlerkontrollen

Bei konstanter Dichte rho und konstantem Test-Träger u* werden
`rho Q_f` und `rho Q_f u*` über dieselben inneren Flächen mit
entgegengesetztem Vorzeichen verbucht. Die dadurch aus alter Geometrie
und Fluss vorhersagbaren Werte werden gegen `rho V_f^1` und
`rho V_f^1 u*` geprüft. Der transportierte Impuls ist hier lediglich
eine definierte Testgröße; er ist weder eine Grenzflächenkraft noch
ein mechanischer Rückstoß auf die Kugel. Die getrennte Kugeltraktions-
Kontrolle im Schwesterordner bleibt unabhängig.

Unter anderem scheitern fehlende und doppelte Flächeneigner,
falsches Vorzeichen, erfundener Paarfluss, Wandfluss, fehlender
Flächenimpuls, negative Flüssigkeitsvolumina und eine künstliche
Volumenkorrektur mit **genau entgegengesetztem** Fehler in einer zweiten
Zelle. Letztere lässt die globale Summe unverändert, verstößt aber
lokal gegen den geometrischen Erhaltungssatz. Es gibt weder
Ausgleichszellen noch Massenkorrektur, Renormierung oder Clipping.

## Exakter Testaufbau und Nachweis

- Gebiet: untere Ecke (-1,25; -1; -1) m, Raster 10 × 8 × 8,
  h = 0,25 m. Startkugel: c = (-0,26; 0,07; -0,11) m, R = 0,48 m.
- Verschiebungen +0,62 m, −0,46 m und +0,075 m. Je Querzelle
  2², 4², 8², 16² und 32² Mittelpunkte. Synthetische
  Parameter: rho = 998 kg/m³, u* = (0,25; −0,07; 0,4) m/s.
- Unabhängige analytische Kontrolle: Kugelvolumen `4 pi R³/3`,
  Volumen zwischen zwei x-Ebenen mit Stammfunktion
  `pi(R²z - z³/3)` auf `z in [-R,R]` für jede zusammengefasste
  x-Zellschicht (beide Posen) und jede x-Flächensweep-Schicht. Zusätzlich
  liegen bei einer kleinen Kugel auf einem Gitterknoten exakt acht
  Eigentümer vor, deren Volumen je 1/8 des Kugelvolumens sein muss.
- Stationarität, Umordnung um genau eine x-Zelle, Einlesen in
  umgekehrter Flächenreihenfolge und zusammengesetzte Teilschritte
  für beide Richtungen bestanden.
- Bei 32² Querpunkten: 131/114/80 veränderte Zellen, davon
  122/111/80 mit veränderter Teilbelegung. In Reihenfolge der drei
  Verschiebungen 6/6/1 zuvor vollständig feste Zellen neu freigelegt,
  7/6/1 neu vollständig bedeckt. Maximaler Geometriefehler gegen
  die analytische Vergleichsgröße 6,374e-5 m³ bei 32². Die
  Quadraturfehler fallen nicht monoton; keine formale Ordnung
  oder exakte Einzelzellengeometrie wird behauptet.
- Über die 15 Kombinationen maximal 1,388e-17 m³ lokaler GCL-Rest,
  1,422e-14 kg lokaler Massenrest, 7,247e-15 kg m/s lokaler
  Testimpulsrest und globaler Fluidvolumenrest unter 5e-17 m³.

Reproduktion: `./run.sh` (g++ 14.2.0, C++20, -O2 und strenge
Warnungen) und `./run.sh --sanitize` (ASan und UBSan; LeakSanitizer
in der ptrace-Cloud deaktiviert). Beide Läufe bestanden; die
ausführbaren Dateien entstehen nur im temporären Verzeichnis.
Rohprotokolle: `optimized.txt`, `sanitizer.txt`.
