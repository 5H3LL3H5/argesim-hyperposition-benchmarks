# Kürzerer Wandstencil mit Mehrfachfront-Gegenprobe

Bei fehlender äußerer Tangentialhöhe wird eine quadratische
Vervollständigung aus den drei inneren Spalten separat untersucht.
Im naiven Versuch konnte eine zusätzlich eingesetzte zweite Front
in der äußeren Spalte unsichtbar werden. Deshalb verlangt die
abgesicherte Variante vor der Vervollständigung explizit, dass alle
erfassten äußeren Volumenanteile endlich und monoton sind, keine
Richtungsumkehr zeigen und kein gemischtes Plateau bilden. Die
äußere zweite Front wird nun in jeder Wandorientierung abgelehnt.
Das schützt den tatsächlich abgetasteten Bereich; allgemeine
Unterzelltopologie und nicht abgetastete Fronten sind nicht bewiesen.

64³, q48: Bodenlücken 6+1 → 0; im Inneren bleiben 13+5 unqualifizierte
Zellen (68°/120°). Maximalfehler bleiben 0,3344/0,2325 bei κ=8.
`sh check.sh`, UBSan und wiederholtes `sh probe.sh 48` bestätigt.
Kein vollständiger Druck- oder Transportlauf, kein M32/M33-PASS.
