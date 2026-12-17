## M18–M19: Spannung und geschichtete Viskosität

M18 prüft den symmetrischen Newtonschen Spannungstensor
τ = μ(∇u + ∇uᵀ) mit zwei getrennten polynomialen Herstelllösungen,
einschließlich variabler μ und exakter Aufspaltung von Normal- und
Schubanteilen. Starrkörperrotation liefert keinen viskosen Beitrag.

M19 verwendet das entsprechende Flächenviskositätsmodul im bewährten
stationären/transienten Schichtmodell. Bei gleich langen Halbzellen
addieren sich die beiden Scherwiderstände; dadurch folgt das harmonische
Mittel 2 μ₁ μ₂/(μ₁+μ₂), nicht der arithmetische Mittelwert. Das unveränderte
Python-Referenzmodell und die analytische Fix-Interface-Lösung bleiben
unabhängige Vergleichsmaßstäbe. Arithmetische Mittelung nur an der
Schichtgrenze ist der falsche Referenzlauf. Numerische Dämpfung
des impliziten Euler-Verfahrens bleibt getrennt von viskoser Dissipation.
Das ist kein bewegter Zweiphasen- oder Wandkontakt-Fall.
