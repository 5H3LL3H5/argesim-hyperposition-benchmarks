# M24 – Vorabprotokoll der unabhängigen Prüfung

Ausgangsstand d708bcf3e4fa47201d6075e61c2f54343f0deddd, 17.12.2026.
Die Grenzwerte unten sind vorgeschlagene interne Prüfschranken für diesen Einzeltropfen.
Eine fachliche Projektfreigabe bleibt dem bestehenden Lauf vorbehalten.
Jeder Verstoß ergibt HOLD. Keine automatische Änderung am Register.

* Vorbedingung: 16³-Hin- und Rücktransport in sechs Richtungen, lokaler GCL- und
  Ausflussfehler getrennt eingespeist, beide Phasen geprüft. M22 muss Zweifronten ablehnen.
* Rekonstruktion des Altfehlers nur bis zum ersten GCL-Verstoß bzw. bis zum ersten
  dokumentierten Ausfall der Höhenabdeckung. Den Zustand vor dem Abbruch sichern.
  Kein Fortsetzen eines abgewiesenen Schritts. Die anderen Altprotokolle bleiben Referenzen.
* Neuer Versuch mit begrenzten geometrischen PLIC-Flüssen, keine nachträgliche
  Füllgradkorrektur. Die erste Projektion bleibt unverändert. Nur bei nicht hinreichender
  lokaler Volumenbilanz ist eine zweite Projektion des verbleibenden Geschwindigkeitsfelds
  mit Addition der Druckkorrektur zulässig. Keine Toleranzerhöhung.
* Originalparameter und Mittelpunkt von M24. R=0,20 m, sigma=0,0728 N/m,
  rho_W=998,2 und rho_L=1,204 kg/m³. Horizont tau=sqrt(rho_W R³/sigma).
  Getrennte Variation N=24/32 bei 256 Schritten sowie 128/256 bei N=24.
  Eigene Funktion für zusätzliche 512 Schritte, falls erforderlich.
* Ein Lauf muss alle Schritte einschließlich der letzten Zustandsprüfung bestehen.
  Drucksprung wie M24 in den beiden inneren/äußeren Messbereichen an jedem Projektionsschritt.
  Maximaler relativer Fehler zum Laplace-Sollwert 5 %. Dieser Wert ist ausschließlich ein
  Vergleich nach der Projektion. Maximum der relativen Drift des zweiten radialen
  Moments 0,001. Maximale absolute MAC-Geschwindigkeitskomponente 0,05 R/tau.
  Maximale relative Drift je Phasenmasse 1e-12 gegenüber dem jeweiligen diskreten
  Anfangswert. Getrennte Summen für Wasser und Luft. Alle Werte endlich, Füllgrad in
  [0,1], Ausstrom <=1 und GCL <=32 eps. Alle Sprünge über 1e-14 erfordern
  gültige Krümmung. Keine zweite Front im verwendeten Höhenfenster, kein Rückgriff auf
  analytische Krümmung. Auflösungstrends sind erst nach identischen Endzeiten zulässig.
* Die Schichtprobe prüft nur Transport und lokale Bilanzen. M23/M24 haben keine
  vollständige Impulsadvektion oder Viskosität. Keine Aufprall- oder Versuchsfreigabe.
