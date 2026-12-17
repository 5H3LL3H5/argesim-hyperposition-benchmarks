# Geschlossene Kugel: Druck-, Schub- und Impulsbilanz

Eigenständige C++20-Kontrolle im Billardkugel-Labor. Es werden ausschließlich
synthetisch vorgegebene, glatte Spannungen auf einer vollständig benetzten,
festen analytischen Kugel integriert. Das ist **kein** Cornell-Messdatenabgleich,
kein bewegter LBM-/FV-Körper, keine Treppenrand- oder Teilbenetzungskorrektur
und kein gekoppelter Wasseraufprallsolver.

## Vertrag

Die Normale `n = (x-c)/R` zeigt nach außen aus dem Körper. Mit der
Cauchy-Spannung `sigma = -p I + tau` lautet die vom Fluid auf den Körper
ausgeübte Flächentraktion `t = sigma n`. Druck und viskoser Anteil bleiben
getrennt auswertbar. Kraft und Drehmoment um den Mittelpunkt sind
`F = integral(t dA)` und `M_c = integral((x-c) cross t dA)`.
Für den vorgegebenen Zeitschritt mit eingefrorener Spannung erhält der Körper
je Flächenelement den Impuls `t dA dt`; auf der Fluidseite wird dieselbe
Spannung mit ihrer entgegengesetzten Grenzflächennormalen ausgewertet.
Drehimpulse werden auf beiden Seiten um **denselben** frei gewählten
Ursprung `o` bilanziert. Der Wechsel zum Ursprung liefert
`M_o = M_c + (c-o) cross F`. Das prüft Grenzflächen-Vorzeichen und
Impulsbuchhaltung; es belegt keine Erhaltung in einem realen Fluid-Update.

Parametrisierung: `mu = cos(theta)`, `phi in [0,2pi)`,
`dA = R^2 dmu dphi`. Gleichgewichtete Mittelpunkte in beiden Koordinaten
vermeiden Polpunkte. Summation ist kompensiert; Laufzeit linear in der
Stützstellenzahl, keine Speicherung aller Stützstellen. Gemessene Ordnung
bezieht sich auf die glatten Testfelder, nicht auf beliebige Stressfelder.

## Analytische Kontrollen

- Konstanter Druck und konstanter isotroper Spannungsanteil: je keine
  Gesamtkraft und kein Drehmoment. Eine additive Druckkonstante ändert
  auch die hydrostatische Kraft nicht.
- Linearer Druck `p = p0 + g dot (x-c)`: nach dem Gaußsatz
  `F = -(4 pi R^3 / 3) g`; Druckdrehmoment um den Mittelpunkt ist
  punktweise null. Eine ggf. von null verschiedene Drehmomentbilanz um
  den anderen Ursprung kommt allein von der Hebelarmverschiebung.
- Konstanter symmetrischer, nicht-isotroper Spannungstensor:
  analytisch null Kraft und null Drehmoment. Die diskrete Kugelquadratur
  besitzt einen exakt berechenbaren O(n_mu^-2)-Fehler beim Drehmoment;
  die Drehmomentkomponenten des Fehlers sind
  `(R*area/(2*n_mu^2)) (tau_yz, -tau_xz, 0)`.
- Glatte viskose Wirbelkontrolle: `r=x-c`,
  `u = a |r|^2 (omega cross r)`, konstante dynamische Viskosität `eta`.
  Der symmetrische Spannungsgradient liefert
  `tau = 2 eta a [(omega cross r) outer r + r outer (omega cross r)]`.
  Auf der Kugel folgt `tau n = 2 eta a R (omega cross r)`, also
  `F_tau = 0` und `M_c = (16 pi / 3) eta a R^5 omega`.
  Das ist ein hergestelltes kinematisches Prüffeld, keine Lösung der
  no-slip Bewegung eines starren Körpers in Wasser.
- Gemischtes Feld: getrennte Summanden, Verschiebung des gemeinsamen
  Ursprungs, Gegenimpuls/Gegendrehimpuls, `dt=0`, nichtendliche Probe
  und entarteter Radius.

## Nachweis

`./run.sh` (g++ 14.2.0, C++20, -O2 und strenge Warnungen) und
`./run.sh --sanitize` (AddressSanitizer und UndefinedBehaviorSanitizer)
befanden alle Kontrollen für bestanden. LeakSanitizer ist in der Cloud-
Testumgebung ausdrücklich deaktiviert, nachdem er unter ptrace nicht
starten konnte. Der Test hinterlässt kein gebautes Programm im Ordner.

Bei 128 x 256 Stützstellen betrug der Kraftfehler **2,369e-5 N**
(relativ **5,834e-5**) und der viskose Drehmomentfehler **9,637e-7 N m**
(relativ **2,621e-5**). Auf jeder Verfeinerungsstufe war die beobachtete
Ordnung jeweils 2,0; im Test wurden zusammen genau null Grenzflächen-
Impulsrest und -Drehimpulsrest gemessen. Ausgaben: `optimized.txt`,
`sanitizer.txt`. Der Ausgangspunkt sind 8 x 16 Stützstellen; alle
Werte und Präzision stehen im Protokoll.
