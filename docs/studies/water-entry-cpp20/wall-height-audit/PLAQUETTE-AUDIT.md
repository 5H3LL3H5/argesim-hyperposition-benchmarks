# Druckunabhängige Kontrolle am eingefrorenen PRE7

Für den **gleichen** Kraftunterschied wie in FROZEN-FORCE-PROBE.md
ist der orientierte Sprung an einer Fläche q = σ Δκ Δα. In
einer geschlossenen Gitterschleife summieren sich alle
Druckdifferenzen zu null. Der projizierte Rest r erfüllt daher
Σ r/β = (dt/h) Σ q (mit Orientierung und Flächenmobilität β).
Die Summe ungewichteter Geschwindigkeiten wäre bei zwei Dichten
kein gültiger Test. Cauchy–Schwarz liefert für die gewichtete
Restnorm ein Minimum (dt/h) |Σ q| / sqrt(Σ 1/β).
Schranken überlappender Schleifen werden nicht addiert.

- Bei der Störung der 53 starken Flächen: 89 elementare Schleifen
  berühren diese Flächen. Das größte einzelne Minimum beträgt
  6,951e−6, an der yz-Schleife bei (30,16,0). Der bereits berechnete
  globale gewichtete Projektionsrest 1,995e−5 liegt darüber.
- Bei der getrennten **vorgegebenen** Störung der 58 schwächeren
  Flächen: 25 von 90 Schleifen haben eine von null verschobene
  Summe; größtes Minimum 3,508e−11, bei (30,15,0), xy. Der globale
  Projektionsrest 4,468e−11 liegt ebenfalls darüber.

Verglichen werden zwei klar definierte Differenzfelder. Alle
jeweils unbeteiligten Kanten haben in dieser Differenz per
Konstruktion Δκ=0. Das sagt nicht, dass die physikalischen
Krümmungen oder Kräfte dort bekannt sind. Unbeschränkte Beiträge
auf einer physikalischen Schleife ergeben kein Urteil. Vier Tests
prüfen die Mobilitätsgewichtung, exakte Quadratschranke, Intervalle
und Schleifentopologie. Kein Solver- oder Film-PASS. Kein Neustart.

`python3 -m unittest -v test_plaquette_audit.py`.
Den zweiten Eingabepfad stellt `prepare_force_probe.py` aus beiden
SHA-geprüften Originaldateien her. Danach:
`python3 plaquette_audit.py CHECKPOINT faces.txt`.
