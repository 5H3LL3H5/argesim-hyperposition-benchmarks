# M24 – Kapillarzeit nicht erreicht

Statischer freier Tropfen R=0,20 m, ρw=998,2 kg/m³, ρg=1,204 kg/m³,
σ=0,0728 N/m. Zielzeit τ = sqrt(ρw R³/σ) = 10,4734096 s. Kein
Fremdtransport, kein Nachsetzen des analytischen Sollwerts. Drucksprung
aus kontrollierten Wasser- und Luftbereichen, radiales zweites Moment
als dokumentierter Formindikator, größte parasitäre Flächengeschwindigkeit.

| Schritte vorgesehen | Abbruch beim Versuch | Befund |
|---:|---:|---|
| 128 | 1 | GCL-Rest 7,945e-15 > 7,105e-15 bei max. Ausfluss 8,45e-5; kein CFL-Ausflusslimit |
| 256 | 28 | nach 27 vollen Schritten keine belegte lokale Grenzflächenkrümmung |
| 512 | 87 | nach 86 Schritten keine belegte lokale Grenzflächenkrümmung |
| 1024 | 109 | nach 108 Schritten keine belegte lokale Grenzflächenkrümmung |

Die längste belegte physikalische Laufzeit beträgt 86/512 τ ≈ 1,76 s; eine
kleinere Schrittweite genügt nicht als Reparatur. Im Lauf mit 512
Sollschritten betrug der Drucksprung nach dem 80. Schritt 0,741466 Pa
(Soll 0,728 Pa), maximale gemessene relative Änderung des Formmoments
8,20e-5 und maximale parasitäre Geschwindigkeit 2,229e-4 m/s. Diese Werte
sind Zwischenwerte, kein Abschluss über τ. Massenerhaltung allein
belegt weder statische Stabilität noch richtige Krümmung.

Nächste Voraussetzung: scharfen, konservativen Transport mit
topologiegebundener Krümmungsversorgung am tatsächlichen Feld qualifizieren.
Druck-/GCL-Konsistenz muss bei gröberem Zeitschritt weiterhin separat
eingehalten werden. Keine exakte 2/R-Ersatzkrümmung, keine größere pauschale
Unterdrückung realer Grenzflächen und keine Wiederholung identischer Läufe.
