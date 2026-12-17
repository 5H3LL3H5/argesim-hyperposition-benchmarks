## Zellwechsel und Kräfte: isolierter Herstellfall

Die Kugel überquert Zellgrenzen. Die unveränderte Sweep-Quadratur bestimmt
ihre alten und neuen Fluidvolumina; aus der festen Dichte ergibt sich die
Masse ohne nachträgliche Korrektur. Ein analytisch vorgegebenes bilineares
Druckfeld wird in einem getrennten Kontrollpfad auf einem ortsfesten
Gitter abgetastet und trilinear an die Kugeloberfläche interpoliert.
Die Referenzkraft folgt aus dem Volumenintegral des Druckgradienten.
An gezielten Wechseln des Abtaststencils wird zusätzlich der Grenzwert
links/rechts verglichen. Nearest-Neighbour als Negativprobe liefert
einen künstlichen Kraftsprung.

Das analytische Druckfeld ist auch in den geometrisch vom Körper
überdeckten Zellen verfügbar. Der Test qualifiziert deshalb weder eine
reale Druckextrapolation aus reinem Fluidgitter noch einen frei bewegten
oder gekoppelten Körper. Er prüft zwei getrennte numerische Ursachen
für künstliche Zellwechselartefakte.
