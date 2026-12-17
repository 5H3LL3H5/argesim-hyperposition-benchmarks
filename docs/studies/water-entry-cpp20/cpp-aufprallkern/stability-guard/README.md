## M30 – Gebündelte Präflugsperre für gekoppelte Schritte

Das Minimum kombiniert konservative Grenzen für gemeinsame lokale
Ausstromraten, kapillare Kurzwellendynamik und explizite viskose
Diffusion auf orthogonalen Zellen. Die Schrankenkonventionen und
ihr Sicherheitsfaktor stehen im Code. Separat geprüft knapp
unter/über jeder einzelnen Schranke und eine fallende Schranke
bei Gitterverfeinerung. Kleine CFL bedeutet nicht überschneidungsfreie
Geometrie: ein unqualifizierter Transport bleibt gesperrt.

Der Vergleich ist ein Schrittweiten-Präflug, keine Garantie
nichtlinearer Stabilität oder bereits erfolgter Produktionslauf.
`max_out_rate_s_inv` stammt vom lokalen Flussledger, nicht vom
größten einzelnen Gesichts-CFL. Für ein konkretes Aufprallbackend
müssen die berechneten Flächen, Stoffwerte und Restart-Grenzen noch
tatsächlich an diesen Präflug gebunden werden.
