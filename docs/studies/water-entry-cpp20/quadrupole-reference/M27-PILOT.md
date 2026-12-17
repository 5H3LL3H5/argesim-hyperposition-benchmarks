# M27: erster dynamischer Referenzversuch (HOLD)

24³, 640 Sollschritte (eine inviskose Rayleigh–Lamb-Periode von
23,27541871253 s), Δt = 0,0363678417383281 s. Initial ruhender Tropfen
mit ε = 0,02 und Hauptachsen R(1+ε), R/√(1+ε), R/√(1+ε). Die
kontinuierliche Geometrie ist volumengleich zur Kugel; die Zellen werden
über vertikale Abschnittslängen und eine q=24-Unterquadratur initialisiert.
Die diskrete Quadratur ist davon getrennt zu beurteilen.

Primärlauf akzeptiert 147 Schritte (5,346072736 s). Versuch 148 stoppt
fail-closed an Gas-naher Zelle (15,5,15), Index 8775, Wasserfüllgrad
9,99390e−15: keine eindeutig aufgelöste geometrische Spendernormale.
Der lokale Volumendefekt beträgt 1,47452e−16 bei Grenze 7,10543e−15;
der Stopp stammt nicht von der Druckprojektion. Kein Clipping, keine
geänderte Schwelle; der Stopp ist als Negativbefund archiviert.

Das normierte diskrete Quadrupolmoment hat die erste lineare
Nullstellenschätzung bei 4,93591 s statt T/4 = 5,81885 s. RMS zur
Kleinsignal-Kosinuskurve über 148 ausgewertete Stützstellen inklusive t=0:
0,11196; maximale Abweichung 0,31307. Das ist eine Teiltrajektorie und
belegt weder eine Periodendauer noch Dämpfung oder Konvergenz. Die
statischen Tropfenschwellen im wiederverwendeten Pilotprogramm sind
für diese bewegte Probe keine Abnahmekriterien.

Reproduktion: Quelldatei neben den übrigen M24-Audit-Quellen kompilieren
und `trial27 24 640` in einem neuen Ergebnisverzeichnis ausführen.
Die bereits bei M24 separat geprüfte 26-Nachbar-Normale ist nur
als getrennte Sensitivitätsprobe (`trial27 24 640 corner`) zulässig.
Auch eine vollständige Zusatzprobe allein ergibt keinen PASS.
