# Richtungs- und Herkunftsquittung gegen ein Flüssigkeitsmoment prüfen

Für vorgegebene, disjunkte Quader werden unabhängig voneinander
der alte Flüssigkeitsanteil, sein auslassnormales erstes Moment
und die Flüssigkeit im Abfahrtsstreifen integriert. Nach der
Scherabbildung müssen die Quittungen diese Abfahrtsvolumina exakt
wiedergeben, in der analytischen Momentschranke liegen und ihre
Herkunft behalten. Pro Querstreifen ist die Normierung auf dessen
Querschnitt separat. Links- und Rechtsauslässe verwenden denselben
Abstand vom jeweiligen Auslass, nicht denselben globalen x-Wert.

Gegenprobe: Die Intervalle [11/8,13/8] und
[1,9/8] ∪ [15/8,2] in derselben Zelle haben beide Volumen 1/4
und Schwerpunkt 3/2. Beim positiven Hub 1/8 liefert die
erste Geometrie trotzdem 0 und die zweite exakt 1/8 als Ausfluss.
Die Momentschranke akzeptiert beide. Ein Moment ist damit eine
prüfbare Einschränkung und kein Ersatz für die Geometrie.

Vier Tests (`python3 -m unittest -v test_check_shear_moment.py`):
identische Momente mit verschiedenem Export, gegenläufiger
Transport von Fragmenten der Dicke 2⁻⁴², 128 Streifenprüfungen in
64 Phasengeometrien und Ablehnung einer falschen Normierung.
Explizite Boxen und vorgegebener Scherhub, keine Rekonstruktion aus
MAC-Nettoflüssen oder Geometrieaussage über die reale N32-Zelle.
Keine Veränderung der M27-Freigabe.
