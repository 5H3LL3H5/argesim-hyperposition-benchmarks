# M72/M73: Seitenzeit als Szenariointervall für den Simulationsabgleich

Nur der nullbasierte Cornell-M71-Ausschnitt 1020–1176, separat je
Seitenansicht, ist hier zulässig. Das Kadenzmodell ordnet diesem Fenster
120 erkennbare Schritte zu. Die Min-/Max-Werte sind die Extremwerte
der Parametervariationen des unabhängigen Seitenbefunds, nicht eine
statistische Fehlerschranke und keine verifizierte absolute Kamerazeit.

- B-I: **133–179 ms** für das ganze Fenster, Arbeitshypothese rund 150 ms.
- B-II: **148–192 ms**, Arbeitshypothese rund 160 ms; 150 und 167 ms
  sind zusätzliche Szenarien, nicht die Grenzen.
- Physikalischer Nullpunkt näherungsweise aus dem Kontaktband, nicht
  identisch mit der ersten sichtbaren Bildänderung. Draufsichten und
  andere Exportfenster sind ausdrücklich nicht freigegeben.

`python3 m73_interval.py B-II 1020 1176` gibt die Fensterdauer aus.
`python3 m73_interval.py B-II 1175 1176 --reference impact` gibt einen
konservativen Zeitkorridor relativ zum Kontakt aus. Im Vergleich erst
vorab definierte Metriken und Szenarien festlegen, dann Simulation
gegen Band und Szenarien auswerten. Kein nachträgliches Auffinden
eines bequem passenden Zeitmaßstabs. Auch bei Treffer im Band ist
der absolute Kameratakt nicht nachgewiesen.

Der bestehende Pfad für die absolute Zeitvalidierung bleibt bei
M72 HOLD unverändert gesperrt. Kein M83-PASS und keine Filmabnahme
aus diesem Modus. Reproduktion: `python3 -m unittest -v`.
