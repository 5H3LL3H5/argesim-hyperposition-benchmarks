# Billardkugel beim Wassereintritt: Experiment, LBM und Vergleichsfilm

**Stand:** Die Versuchsgrenzen und Parameter sind dokumentiert, Skalen
nachgerechnet, numerische Kontrollfälle gerechnet und die Quellen geprüft.
Es gibt noch **keine gekoppelte Aufprallsimulation** und keinen Real-Sim-Film.


> **Definition of Done (verbindlich):** Für beide Benetzungsfälle müssen aus
> gerechneten 3D-Feldern und dem Originalexperiment synchronisierte
> Vergleichsfilme vorliegen. Abgenommen wird anhand der nachstehenden
> quantitativen und qualitativen Prüfungen. Ein Solvertest, eine Vorschau oder
> ein visuell plausibler Film allein zählt nicht. **Status: NICHT ERFÜLLT.**
> Die vorhandenen C++-Kontrollläufe enthalten keinen vollständigen Aufprall.

## 1. Was im Original untersucht wird

### Befund aus den beiden lokalen Cornell-Videodateien
Die dekodierte Titelkarte bei etwa **00:06 Wiedergabezeit** nennt ca.
**1,7 m/s** für die Billardkugel. Bei etwa **00:36–00:39** zeigen vier
synchronisierte Ansichten links den hydrophilen und rechts den hydrophoben
Fall. Oben Draufsicht, unten Seitenansicht. Links schliesst das Wasser
um die Kugel, rechts bleibt ein tiefer Luftkanal zur Kugel bestehen; bei
00:39 der MPEG-2-Wiedergabe ist der Hals sichtbar enger. Die genannten
Zeitmarken sind **Abspielzeit der Montage**, keine Millisekunden seit
Aufprall.

| | Lokales Video (Cornell) | Publikation B (2009, Abb. 1) |
|---|---|---|
| Benetzung | links hydrophil, rechts hydrophob | 68° / 120° (Nominalwerte, Versuchsangaben ±10°) |
| Auftreffbedingung | Titelkarte ca. 1,7 m/s | U = 1,72 ± 0,10 m/s; für I/II kein Drall |
| Kugel | Titelkarte Billardkugel | D = 57,2 mm, ρ_s = 1740 kg/m³; daraus 170,5 g |
| Zeitbasis | synchrone Ansichten; veröffentlichte Wiedergabefrequenz ist nicht die Aufnahmefrequenz | Methode B: 800 Bilder/s; Abb. 1 zeigt zwei Bildstände im Abstand von 97,5 ms, nicht die Zeit des Abrisses |
| Beobachtung | links kein grosser Luftkanal; rechts deutliche Luftkavität | 68°: kein grosser Luftkanal; 120°: Spritzkrone und grosser Luftkanal |

Die gerundete Geschwindigkeit und der beobachtete Aufbau passen
stark zu B; die Identität einzelner Rohaufnahmen oder Run-IDs ist nicht
nachgewiesen. Die Begleitnotiz von 2008 nennt dagegen Fr_D = 5,15 und
60°/120°. Für D = 57,2 mm entsprächen 1,7 m/s ungefähr Fr_D = 2,27.
Der Unterschied lässt sich nicht durch Rundung erklären. Der frühere
Wert 3,86 m/s war eine bedingte Rückrechnung aus Fr_D = 5,15 und ist
**keine** Eingabe für die gesehene Sequenz. Für die Rechnung verwenden
wir B: 1,72 m/s, 57,2 mm und 68°/120°. Eventuelle exakte Bildzuordnung,
Füllhöhe und Kalibrierung bleiben offen. Annex C ist ein eigener
Drallversuch. Beckenmaße und Abschussapparatur aus C nicht unbesehen B
zuschlagen.

Quellen: [Videobegleittext A](https://arxiv.org/pdf/0810.1888),
[Originalvideo](https://www.youtube.com/watch?v=mXaltOAVWL8),
[Cornell-Medienarchiv](https://hdl.handle.net/1813/11479),
[Paper B, MIT](https://dspace.mit.edu/entities/publication/fdbceccf-2635-4983-9175-da6f1bed5768),
[Aufbau der verwandten JFM-Versuche, §2](https://web.mit.edu/ahtechet/www/papers/TechetJFM2009a_uncorrectedproof.pdf#page=6).

## 2. Strömungsdynamik

Trägheit drückt die Oberfläche ein. Schwerkraft und Oberflächenspannung
wirken der Verformung entgegen. Die Benetzung bestimmt mit, ob das Wasser
an der Kugel hochläuft und hinter ihr wieder schließt oder ob Luft hinter ihr
bleibt. Ein Kontaktwinkel allein sagt weder bei beliebigem Auftrefftempo
eine Höhle voraus noch legt er deren Abrisszeit fest. Duez et al.
verwenden im Schwellenmodell den **fortschreitenden statischen** Winkel
und die Kapillargeschwindigkeit σ/μ. Ihr Schwellenwert ist ein
experimenteller/modelbasierter Vergleich, keine universelle Schaltregel
für die numerische Ereignisdetektion. [Duez et al., Abb. 2](https://www.nature.com/articles/nphys545)

Für jede Phase i ∈ {Wasser,Luft} gelten im inkompressiblen Modell:

    ∇·u_i = 0
    ρ_i(∂_t u_i + (u_i·∇)u_i) = ∇·T_i + ρ_i g,
    T_i = −p_i I + μ_i(∇u_i + ∇u_iᵀ).

Die Grenzfläche wird mit der normalen Fluidgeschwindigkeit transportiert.
Der Normalspannungssprung folgt aus σ κ, mit konsistenter Konvention:
am kugelförmigen ruhenden Tropfen p_in − p_out = 2σ/R. An der Kugel
gilt im Kontinuumsmodell u = V + Ω × (x−X); im numerischen Kontaktlinienmodell
muss der mikroskopische Schlupf bzw. eine Grenzflächen-Regularisierung
ausdrücklich dokumentiert werden. Für den Starrkörper (n_s nach außen):

    Ẋ = V;  m V̇ = m g + ∫ T_i n_s dA + F_γ
    I Ω̇ = ∫ (x−X) × (T_i n_s) dA + M_γ  (homogene Kugel, I isotrop).

Die Flächenintegrale gelten stückweise in beiden Phasen. Schneidet die
freie Oberfläche die Kugel, berücksichtigt F_γ den Kapillarbeitrag
an der Dreiphasen-Kontaktlinie und M_γ sein Moment bezüglich des
Kugelzentrums. In einer diffusen Methode kann dieser Beitrag in der
integrierten Grenzflächen-/Wandspannung bereits enthalten sein.
**Dann F_γ und M_γ nicht noch einmal addieren.** Auftrieb steckt
bereits in der Druckkraft. Referenz für die separate Kapillarkraft:
[Dalbe et al., Phys. Rev. E 83, 051403](https://link.aps.org/accepted/10.1103/PhysRevE.83.051403).

Einheiten D, U, D/U und ρ_w U² ergeben Re_D = UD/ν_w,
We_D = ρ_w U²D/σ und Fr_D = U/√(gD). Damit stehen vor viskoser,
kapillarer und gravitativer Wirkung die Faktoren 1/Re, 1/We und 1/Fr².
Für B liefert die tatsächlich ausgeführte Nachrechnung:

| Größe | Wert |
|---|---:|
| Masse und Trägheitsmoment | 170,5 g; 5,58×10⁻⁵ kg m² |
| D/U | 33,26 ms |
| Re_D / We_D / Fr_D (eigene Rechnung) | 97.992 / 2.320 / 2,297; B nennt gerundet Fr = 2,27 |
| Bond-Zahl mit Dichtedifferenz | 439,4 |
| Dichteverhältnis Wasser/Luft | rund 829:1 |
| Gewicht / Netto-Auftrieb Wasser gegenüber Luft (voll eingetaucht) | 1,672 N / 0,958 N |
| Laplace-Test: kugelförmiger Wassertropfen mit Durchmesser D | 5,09 Pa |
| Hydrostatik-Test über D (Wasser) | rund 560 Pa |
| Ideale äquivalente Fallhöhe U²/(2g), Luftwiderstand null | 150,8 mm, **keine gemessene Startposition** |

Für diese Skalen unterstellt: Wasser bei rund 20 °C (ρ=998,2 kg/m³,
ν=1,004×10⁻⁶ m²/s), Luft (ρ≈1,204 kg/m³, μ≈1,81×10⁻⁵ Pa s),
σ≈0,0728 N/m. Keine rückdatierten Messwerte. Grundlagen:
[IAPWS Wasser](https://iapws.org/technical-guidance/release/LiquidWater),
[IAPWS Oberflächenspannung](https://iapws.org/public/documents/CH-L9/Surf-H2O-2014.pdf)
(Tab. 1: 72,74 mN/m für reines Wasser bei 20 °C),
[NIST Gasviskositäten](https://www.nist.gov/publications/viscosity-gases).
Die Luftdichte ist der Idealgaswert für trockene Luft bei etwa 1 atm/20 °C.

## 3. Start oberhalb des Beckens und Ereignisse

Geometrie: feste Behälterseiten und Boden, ruhiges hydrostatisches Wasser,
offener Luftraum **über den Beckenrand hinaus**. Für den ganzen Anflug die
Kugel mit der tatsächlichen Startlage und der gemessenen Startgeschwindigkeit
im Luftgebiet initialisieren; die Luftgrenze oberhalb der Startposition
muss offen genug sein, um keinen künstlichen Luftpolsterdruck zu erzeugen.
Bei massiver Kugel darf ein vorangestellter analytischer Freiflug nur als
Näherung benutzt werden und ist getrennt zu kennzeichnen. Für den reinen
Aufprallvergleich setzen wir die Kugel in der Luft knapp über die Oberfläche
mit gemessenem U und Drall. Bei kleinem Anfangsabstand s kann U_start anhand
U_start² ≈ U_impact²−2gs geschätzt werden, anschließend gemessene/simulierte
Auftreffwerte vergleichen. Das ist keine vorgestellte Fallhöhe des Realfilms.

| Ereignis | Erkennung | Was der Solver ändert / nicht ändert |
|---|---|---|
| Freiflug | Kugel und Wassergrenzfläche getrennt | Gravitation und ggf. aufgelöste Luftkraft; kein Wasserwiderstand aus einer Formel zuschalten. |
| Erster Kontakt | Erster Schnitt zwischen rekonstruierter Phasengrenze (z. B. α_w=0,5) und Kugel; Zeit zwischen zwei Schritten einklammern, Zwischenwert und Unsicherheit festhalten | Markiert t=0. Kein künstlicher Stoß, kein Reset von V, keine sofortige Kraftzuschaltung. Der Solver berechnet dieselben Kräfte vor und nach Kontakt; Benetzung folgt der Kontaktlinien-Randbedingung. |
| Kugel überdeckt/entdeckt Fluidzellen | Geometrisches Wand-Update je Teilschritt | Kugel per gekrümmter bewegter Wand koppeln; neue Fluidzellen konsistent rekonstruieren, verdrängte Masse und Impuls bilanzieren. Gleiche Wirkung und Gegenwirkung in Fluid und Körper. Kugelmasse nicht anhand besetzter Gitterzellen aktualisieren. |
| Spritzkrone | Oberflächenkontur oberhalb des ungestörten Pegels; Radius/Höhe in beiden Ansichten | Entsteht aus dem berechneten Feld, keine zusätzlichen Partikel einblenden. Prüfen, ob die Krone auf beiden feineren Netzen aufgelöst ist. |
| Oberflächenverschluss (*surface seal*) | Der **obere Hohlraum** verliert an der Spritzkrone die Verbindung zum offenen Luftraum. | Eigenes Ereignis. Der Luftkanal unter Wasser kann weiterhin zusammenhängend sein, wachsen und sich krümmen. |
| Tiefenabschnürung (*deep seal*, pinch-off) | Ein Hals unter der ungestörten Wasserlinie schliesst; der obere Gasraum trennt sich vom unteren, kugelnahen Gasraum. | Eigenes Ereignis, nicht identisch mit Kronenverschluss. Nur ausgeben, wenn räumlich und zeitlich aufgelöst. Netz-, Schwellenwert- und Zeitschritt-Sensitivität prüfen. |
| Spätere Kollision mit Beckenboden | Geometrischer Kugel-Wand-Abstand | Für diesen Film vor möglicher Kollision beenden; sonst eigener Kontakt-/Rückprallvertrag, nicht Teil der Wasserbenetzung. |

Wichtig für Video und Messung: dieselbe physikalische Zeit in vier Panels,
t=0 am ersten Kontakt, getrennte Kamerakalibrierung über Maßstab und
Wasserlinie. Die Zuordnung der montierten Frames zur Aufnahmezeit ist
noch offen. Die 800 fps der Laborkameras nicht mit 29,97 fps der
MPEG-2-Wiedergabe gleichsetzen.

## 4. LBM-Parametrisierung

Für den technischen Kontrollfall D3Q19: kollidieren, nach c_q streamen,
makroskopische Dichte und Impuls als Momente rekonstruieren. D3Q19 ist das
dreidimensionale Gittermodell; die Kameraansichten sind 2D-Projektionen
derselben 3D-Zeitlösung („4D“ = 3D + Zeit).

Für den Aufprall ist ein **druckkonsistentes Zweiphasen-LBM mit gekoppelter
bewegter Kugel** nötig. Kandidat: MRT-Kollision, eine für den starken
Dichtesprung überprüfte Grenzflächenmethode, explizite Kapillarkraft und
Benetzung an gekrümmter Wand. Einfach nur zwei Dichten in dieselbe
ideale LBM-Gleichung eintragen erzeugt einen künstlichen Drucksprung.
Ein Einphasen-Free-Surface-Pilot kann die grobe Form prüfen, nicht
eingeschlossene Luftpolster oder den Abriss quantitativ validieren.
[Hochdichteverhältnis-LBM, methodischer Referenzversuch](https://doi.org/10.1103/PhysRevE.108.065305).

**Orientierungsrechnung für einen Standard-Einphasen-Scheroperator,
nicht Laufparameter für das Saito-Zweiphasenmodell.** Es gilt mit N Zellen über D und Bezug ρ_w:

    Δx = D/N; Δt = U_LB·Δx/U
    ν_i,LB = ν_i·Δt/Δx²; τ_i = 1/2 + 3ν_i,LB
    g_LB = g·Δt²/Δx; σ_LB = σ·Δt²/(ρ_w·Δx³).

U_LB=0,04 ergibt Mach≈0,069 bezogen auf die Gitter-Schallgeschwindigkeit.
Lokale Geschwindigkeitsspitzen und modellabhängige Diffusions- und
Kapillargrenzen **zusätzlich** prüfen; das ist keine globale Stabilitätsfreigabe.
Die τ-Werte begründen eine Prüfung, nicht die Auswahl eines unvalidierten
Hochdichte-LBM oder die stille Erhöhung der physikalischen Viskosität.
 
**Saito separat skalieren.** Saito et al. verwenden **D3Q27**, nicht
D3Q19. Bei deren druckgleichem Zwei-EOS-Ansatz gilt im ebenen
Gleichgewicht ρ_w c²_s,w = ρ_a c²_s,a (vgl. §II.A, Gl. 12–13).
Wählt man beispielhaft c_s,a = 1/√3 wie in deren Referenzfall,
ergibt sich bei ρ_w/ρ_a≈829 c_s,w≈0.02005. Damit wäre U_LB=0,04
in der Wasserphase **Ma≈1.99**, also nicht mehr niedrig
kompressibel. Ein rein illustratives Ma_w≤0,1 am Auftreffpunkt
würde U_LB≤0.00201 und bei N=128 Δt≤0.52 µs bedeuten:
rund 191.955 Schritte pro 100 ms, noch ohne lokale
Geschwindigkeitsspitzen und weitere Stabilitätsgrenzen. Das ist
keine Wahl finaler Betriebsparameter.
[Primärquelle, §II.A / §IV](https://arxiv.org/pdf/2309.07801#page=4).


| N über D | Δx (mm) | Δt (µs) | τ Wasser | τ Luft | Schritte bis ≥100 ms |
|---:|---:|---:|---:|---:|---:|
| 32 | 1,7875 | 41,57 | 0,5000392 | 0,5005868 | 2.406 |
| 64 | 0,89375 | 20,78 | 0,5000784 | 0,5011735 | 4.812 |
| 128 | 0,446875 | 10,39 | 0,5001567 | 0,5023470 | 9.623 |

N=32 als Integrationsprobe, N=64 und 128 als geplante Refinements in einer
physikalisch gleichen Zone um Kugel und freie Oberfläche. Der volle Tank
bleibt als Domäne erhalten; lokale Verfeinerung nur mit nachgewiesen
konservativem Fluss und geeigneter Kopplung an grobe Zellen. Ein uniformer
6D-Würfel bräuchte bei N=128 allein für zwei D3Q19-f64-Populationspuffer
128 GiB, noch ohne zweite Phase, Hilfsfelder und Tank. Das ist kein
fertiger Fit für die gegenwärtige CPU-Cloud.

## 5. Tatsächlich gerechnet: isolierte Schermode, nicht Aufprall

Periodischer D3Q19-BGK-Test bei der Wasser-Scherrelaxationszeit von N=64,
Fluid bleibt einphasig, geringe Amplitude und keine Wand. Start:

    u_x(y,0) = ε sin(ky); v = w = 0.
    ∂_t u_x = ν∂_yy u_x ⇒ A(t)/A(0) = exp(−νk²t).

12.000 Schritte ausgeführt. Endamplitude LBM 0,940111 und analytisch
0,952805: 0,012694 absolute Abweichung (rund 1,33 % relativ).
Maximaler relativer Massendrift an den Abtastpunkten 1,33×10⁻¹²;
keine negativen Populationen an diesen Punkten. Der Test erfüllt sein
Schnelltest-Kriterium von 0,015 absolut, ist **keine** Gitterkonvergenz
und kein Beleg für Benetzung, Luftkanal oder Kugelbahn.

**Abbildung (separates Studienmaterial):** Berechnete LBM-Parameter und tatsächlich gerechnete Schermode.

## 6. Validierung und Filmabnahme

1. Hydrostatik, Laplace-Druck, Benetzungswinkel an ruhender und gekrümmter
   Wand, untergetauchter Auftrieb, wandernde Grenzzellen und gleiche
   Wirkung/Gegenwirkung prüfen.
2. Fall B bei beiden Winkeln rechnen, identische Geometrie, Anfangsdaten,
   Netz- und Zeitserien. Originalframes nur mit belegter Zeitzuordnung
   quantitativ mit dem Solver vergleichen.
3. Kurven: Eindringtiefe und Kugeltempo, Kronenhöhe/-radius, Luftkanaltiefe,
   ggf. Abrisszeit; Messunsicherheit und Abhängigkeit von Netz/Zeitschritt
   ausweisen. Keine Validierung allein am optischen Eindruck.
4. Links Original, rechts Simulation. Oben Draufsicht, unten Seitenansicht.
   Eine Sequenz je Benetzung, keine erfundenen Zwischenzustände. Cornell-Referenzen liegen lokal vor. Originalframe-Zeitbasis und
   Weiterverwendungsrechte vor dem Zusammenschnitt prüfen.
5. Der gekoppelte Solver ist derzeit nicht verfügbar. OpenFOAM-VOF mit
   bewegtem Overset-Gitter wäre ein separater Gegencheck, kein LBM-Ergebnis.
   [Dokumentierter Sphere-Entry-Smoketest](https://wiki.openfoam.com/Settling_Sphere_Contact_Angle_by_Michael_Alletto):
OpenFOAM v2312, 5 m/s, statische Eingabewinkel 30°/150° in seiner
Phasenkonvention. Der Tutorialbefund meldet Volumen-/Bahnabweichung;
nicht als validierten Solver oder als Parameter von B übernehmen.
[Overset-Dokumentation](https://doc.openfoam.com/2312/tools/processing/numerics/overset/).

**Abbildung (separates Studienmaterial):** Film-Layout, noch ohne Mess- oder Simulationsbilder.

## Reproduktion des gelieferten Kontrollexperiments

```sh
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 python3 nachrechnen.py
python3 vergleich.py --layout Vergleichsfilm-Layout.png
```

Der Filmexport erwartet je Fall vier CSV-Listen (`t_ms,file`); Beispiel
liegt bei. Pfade relativ zur jeweiligen CSV. Beide Fälle teilen eine
gleichmäßige physikalische Zeitachse. Der Export verweigert fehlende
Zeitabdeckung oder unzulässigen Zeitversatz. Er wurde mit Testbildern
erfolgreich ausgeführt und dekodiert; diese Bilder sind nicht im ZIP.


## Anhang: vollständig gelesener JFM-Vorabzug (31 Seiten)

Truscott & Techet, *Water entry of spinning spheres*, DOI
[10.1017/S0022112008005533](https://doi.org/10.1017/S0022112008005533).
Dieser Datensatz C ist **nicht** das lokale Videopaar und nicht der
Benetzungsversuch B. Er ist ein eigener Validierungsfall für Drall,
Kugeltrajektorie und Ereignis-Timing.

- **Apparatur (§2, S. 6–8):** Standardkugel 57,2 mm, 170 g; 1,50 × 0,90
  × 1,50 m klare, stahlverstärkte Acrylwanne. Der Austrag liegt in dem
  beschriebenen Aufbau 1,40 m oberhalb des Wasserspiegels; keine gemessene
  Fallhöhe aus Ruhe. Die obere Kamera ist wegen des Aufbaus schräg versetzt.
  Für den beschriebenen 1000-fps-Aufnahmemodus nennen die Autoren 234 µs
  Belichtungszeit. Das ist keine nachgewiesene Zeitbasis von A.
- **Konkreter Spin-Kontrollfall (§3.1, Abb. 3):** U₀≈5,45 m/s,
  Fr_D≈7,3, Ω₀≈199 rad/s, S₀≈1,1. Das erste dargestellte Bild liegt bei
  1 ms, die folgenden im Abstand von 10 ms. Der Oberflächenverschluss
  liegt zwischen Bild g und h (61–71 ms), die Tiefenabschnürung
  zwischen j und k (91–101 ms). Zeitintervalle sind aus der
  publizierten Bildfolge abgeleitet, keine Schätzung für A/B.
- **Skalierung (§3.4, Abb. 13):** Die Autoren berichten für 118 Versuche
  einen Mittelwert t_deep·√(g/R) = 1,726 ± 0,0688
  (Standardabweichung). Bei R=28,6 mm entspricht das einer Zeitskala von
  rund 93 ± 4 ms. Nützlicher empirischer Check für C, aber kein
  hartes Soll für andere Benetzung, abweichende Geometrie oder Fälle ohne
  Luftkanal. Eindringtiefe beim Abriss hängt außerdem deutlich vom
  Dichteverhältnis Kugel/Wasser ab.
- **Messvergleich (§3.5):** Direkte Zielgrößen zuerst: Kugelmittelpunkt,
  Drehwinkel, sichtbare Grenzfläche und Ereignisintervalle. Die publizierten
  Auftriebs-/Widerstandsbeiwerte sind aus geglätteten Bahnkurven und
  einem Zusatzmassenmodell abgeleitet, keine direkten Kraftmessungen.
  Für Vergleich der Beiwerte dieselbe Bezugsfläche, Anfangsgeschwindigkeit
  und Definition der Kraftanteile verwenden; keine zusätzliche
  Modellkraft unbesehen zum direkt integrierten Spannungsfeld addieren.


## Lokale Referenzdateien und Prüfsummen

Unveränderte Originale aus dem verlinkten Cornell-Medienarchiv. Keine Drittaufnahmen im ZIP.

- Truscott_Aristoff_GFM2008.mpg, 41.566.784 Bytes, SHA-256
  3a0d2da1b5b90a815ebd1b85590b1cf49127f47ceff634517c77d67a92d1b4fa
- Truscott_Aristoff_GFM2008.m2v, 233.566.815 Bytes, SHA-256
  bd5daab0f217f74a907360f99729559d751424ac937958cff198e0a3e44807e2

## 7. Implementierungsvertrag für die beiden Aufprallläufe

**Koordinaten.** Z nach oben, Wasserpegel z=0. Kugelradius R=D/2.
Nur der Benetzungsparameter wechselt zwischen B-I (68°) und B-II (120°).
D=57,2 mm, U₀=1,72 m/s abwärts, Ω₀=0 und Kugelmasse 170,5 g (abgeleitet)
bleiben gleich. Der Tank bleibt oben offen. Wandabstand, Wassertiefe und
Kameraperspektive werden nicht aus einer anderen Veröffentlichung
übernommen. Bei unbekannten Tankmaßen Randabstand-Sensitivität prüfen. Identischer
Kugeltyp bedeutet nicht identische Mikro-Rauheit: B nennt k/D≈0,8×10⁻⁵
für die gereinigte und 1,96×10⁻⁵ für die beschichtete Kugel. Nur den
Kontaktwinkel zu ändern ist unser kontrolliertes Modell, kein Nachweis
dass er der einzig veränderte physische Parameter war.

**Initialisierung.** Hydrostatik mit konsistentem Drucksprung an einer
ebenen Grenzfläche (Krümmung null). Für den nahen Anflug Kugelunterkante
mit positivem Abstand zur Wasseroberfläche setzen, anfangs in Luft.
Für einen Abstand s=0,25D ergibt Freiflug als Initialschätzung
U_start=√(U₀²−2gs)≈1,64 m/s. Das ist ein gewählter Rechenstart, keine
Aufnahmeangabe. Vor dem Vergleich den tatsächlich berechneten
Kugelgeschwindigkeitsbetrag bei erstem Kontakt messen und dokumentieren.
Keine nachträgliche Zeitverzerrung, keine sprunghafte Kraft beim Kontakt.

**Zweiphasen-LBM.** Sinnvoller Kandidat: D3Q19-MRT für Impuls, gekoppelt
an eine konservative Phasenvariable α oder φ mit eigenem Transport.
Ein möglicher diffuser Ansatz ist ∂ₜφ+∇·(φu)=∇·(M∇μ_φ) mit
μ_φ=ψ′(φ)−κ∇²φ. κ und die Potentialskala legen Grenzflächendicke und σ fest;
M regelt die Grenzflächenrelaxation und ist kein willkürlicher
Flüssigkeitsmischwert. Bei inkompressibler volumen-gemittelter Geschwindigkeit
und unterschiedlichen Dichten den vom Phasenfeld erzeugten diffusen
Massenfluss konsistent auch im Massen- und Impulstransport mitführen;
an undurchlässigen Wänden kein normaler Mobilitätsfluss. Dies ist von
quasi-inkompressiblen massengemittelten Varianten zu unterscheiden.
[Abels, Garcke & Grün](https://arxiv.org/abs/1104.1336).
Dazu eine druckkonsistente Gleichgewichtskonstruktion
und ein phasenkonsistentes Impulsmodell für den Dichtesprung. Nicht
einfach BGK mit Anfangsdichten 1 und 1/829 kombinieren.
An der Kugelwand muss die Methode den Kontaktwinkel **durch die
Flüssigkeit** reproduzieren (erst statischer Tropfentest), mit gemessenem
oder separat als Modellparameter ausgewiesenem dynamischem Kontaktwinkel.
Ohne Messung der Hysterese zunächst statische 68°/120° und
±10°-Sensitivität, nicht nachträglich auf den gewünschten Film tunen.
Vergleichende MRT-/Interface-Parameter und Grenzflächendicke in Zellen
und als Bruchteil von D separat dokumentieren.

**Kopplung.** Pro Subschritt Kugelgeometrie und Wandgeschwindigkeit
rekonstruieren, Populationen kollidieren/streamen, Impulsübertrag auf
der sphärischen Wand auswerten, Starrkörperzustand mit derselben
Schrittzeit fortschreiben. Fluid-Kraft und Gegenkraft müssen in der
globalen Impulsbilanz dieselben Beiträge mit entgegengesetztem Vorzeichen
liefern. Beim Wechsel Solid→Fluid rekonstruierte Populationen und
verdrängte Wasser-/Gasmasse bilanzieren. Gravitation und offener Rand
sind externe Beiträge und werden separat geführt. Einen bewegten
no-slip-Rand erst in einem einfacheren Fall prüfen; dieser Check
legitimiert noch kein Eintauchresultat.

**Feldspeicherung.** Je Snapshot Zeit in SI, Kugelmittelpunkt und
Geschwindigkeit, Spin, Kräfte, Phasenfeld, Solid-Maske und Referenzmasken.
Rohfelder gerastert oder blockweise mit stabilen SI-Transformationsdaten,
Zusatz-CSV für Ereigniskandidaten. Enges Ausgabeintervall in der
Kontaktphase; im groben Film kann ein Ereignis zwischen Frames unsichtbar
bleiben. Archive enthalten Quellpin, Parameter, Hashes und alle
Numerikeinstellungen.

### Ereignisdetektor (ausgeführt auf Prüffeldern)

1. Erstkontakt: signierten Abstand zwischen Kugel und rekonstruiertem
   Phasenübergang exportieren. Bei Vorzeichenwechsel Zeit zwischen zwei
   Zuständen einklammern, linearer Schätzwert nur unter dieser Annahme.
2. Gasfeld α_w < 0,5 außerhalb der Kugel; per 6-Nachbar-Konnektivität
   markieren. Drei getrennte, dokumentierte Proben treffen Umgebungsluft,
   oberen Hohlraum und kugelnahen unteren Hohlraum. Proben müssen beim
   Verfolgen der Kugel geometrisch neu konstruiert werden; feste
   Prüffeldmasken sind keine Solver-Rekonstruktion.
3. Oberflächenverschluss: Die ehemals belegte Verbindung des oberen
   Hohlraums zur Umgebung geht verloren. Tiefenabschnürung: Die
   Verbindung zwischen oberer und unterer Region geht verloren, wenn
   beide Gasbereiche noch als aufgelöste Komponenten vorhanden sind.
   Bei fehlenden Gasproben nicht automatisch „Abriss“ melden.
4. Eine Trennung über mindestens zwei gespeicherte Zustände bestätigen.
   Bei realen Feldern die Kandidaten zusätzlich räumlich prüfen: Oberfläche
   bzw. Krone für den oberen Verschluss, Hals unter Wasser für die
   Tiefenabschnürung. Zeitintervall und Bestätigungszeit separat speichern, nicht auf den
   späteren Bestätigungszeitpunkt datieren. Schwellenwertwechsel
   α=0,45/0,50/0,55 und feinere Ausgabe/netze zur Sensitivitätsprüfung.
   Die kleinste Querschnittsfläche des gemeinsamen Komponentenlabels
   dient als Diagnose; sie wird nicht als exakte Halsgeometrie ausgegeben.

`ereignisse/ereignisse.py` und `test_ereignisse.py` enthalten die
Implementierung und **neun ausgeführte Regressionen**: Tiefenabschnürung bei weiter offener
Oberseite, zwei getrennte
Verschlüsse, hydrophiles Szenario ohne Hohlraum, Ein-Frame-Artefakt,
Gasverschwindung, schwellenwertabhängige Ein-Zell-Brücke, Querschnittsfläche,
Zeitstempel und ungültiges Phasenfeld. Das sind synthetische Prüffelder,
keine berechneten Aufprallfelder. Die reale Verfolgung über Netze und
automatische Maskenerzeugung erfordern noch die Solver-Daten.

## 8. Tatsächlicher Realfilm-Befund

Lokale MPEG-2-Version (720×480) verifiziert. In der gemeinsam
eingeblendeten Seitensequenz liegt der erkennbare Kontakt ungefähr
bei **35,10–35,44 s Abspielzeit**; die kleine Projektion lässt dort
keine feinere Behauptung zu. Ab etwa 36,04 s ist rechts der Luftkanal
mit Krone sichtbar. Links taucht die Kugel ab, ohne einen vergleichbar
großen Luftkanal. Rechts ist in Frame 1175 (39,206 s) noch ein tiefer Hals
erkennbar und in Frame 1176 (39,239 s) in der Projektion getrennt.
Das ist ein bildlicher Hinweis auf **Tiefenabschnürung**. Den
Oberflächenverschluss kann die Seitenprojektion allein nicht sicher
nachweisen; keine Zeit dafür erfinden. Containerzeiten aus
Frameindex×1001/30000, **nicht** Original-Aufnahmezeiten oder
physikalische Millisekunden. Keinen 800-fps-Faktor ohne Zuordnung der
Schnitt- und Wiederholungsframes verwenden. Siehe CSV.
Neben Quelle und Frameindex künftig Bildmaßstab und Messunsicherheit
direkt für den Real-Sim-Vergleich archivieren.

## 9. Zweite tatsächlich gerechnete LBM-Qualifikation

Separater D3Q19-Couette-Test mit ruhender Unterwand und bewegter Oberwand,
periodisch in den beiden tangentialen Richtungen. Geschwindigkeiten
zweier Komponenten und umgekehrte Antriebsrichtung gerechnet, gegen
transiente Diffusionsreihen und Wandschub geprüft. Das ist der einfache
Starrwand-Vorläufer, **nicht** Benetzung oder Kugel.

Bei `ν t/H²=0,05` fiel der normierte Profil-RMS-Fehler von
7,108×10⁻⁴ auf 1,774×10⁻⁴ (16 → 32 Wandabstandszellen). Der normierte
Wandschubfehler sank von 2,262×10⁻³ auf 5,638×10⁻⁴.
Maximaler relativer Massendrift in vier Läufen: 1,393×10⁻¹².
Das belegt den Impulsaustausch **an der planaren Wand** für diese
Bedingungen; bewegte Kugel, benetzte Kontaktlinie und Dichtesprung
sind noch nicht qualifiziert. Solver, Rohdaten, unabhängiger Prüfer
und Plot liegen im inneren Couette-ZIP.

## 10. Solverentscheidung: Saito et al. (2023)

Der veröffentlichte [Color-Gradient-MRT-Ansatz mit zentralen Momenten](https://doi.org/10.1103/PhysRevE.108.065305)
ist als **zweiter Modellkandidat** festgehalten und ist kein Modus des
oben beschriebenen Phasenfeld-Ansatzes. Er würde den bisherigen
einphasigen BGK nicht einfach ersetzen: Komponentenbesetzung,
Kollision, Grenzflächenspannung, Recoloring (Trennung der Phasen)
und der Randkontakt müssen als zusammenhängender Algorithmus
qualifiziert werden. Keine Vermischung von Recoloring und
Cahn–Hilliard-Mobilität ohne eigene Herleitung.

Im [APS-Zusatzmaterial](https://journals.aps.org/pre/supplemental/10.1103/PhysRevE.108.065305)
liegen **zwei symbolische Julia-Skripte** (Gleichgewichtsmomente und
Transformationen), nicht der vollständige Aufprallsolver. Das Paper
berichtet eine begrenzte dynamische Genauigkeit bei Dichteverhältnis
1000. Unser Wasser/Luft-Verhältnis liegt bei ca. 829:1, dazu Re≈98.000
und eine bewegte gekrümmte, benetzbare Wand. Daher zunächst
symbolische Konsistenztests, Laplace- und Advektionsprobe bei
Dichteverhältnissen 10, 100 und 829, danach bewegter Festkörper und
Kontaktwinkel. Beide Zielrechnungen sind **nicht gestartet** und
dürfen erst nach diesen Nachweisen für einen Real-Sim-Film verwendet werden.

## 11. Verbindliche Reihenfolge und Realfilm-Abnahme für jede Stufe

**1. Konservative Navier–Stokes-Referenz.** Dreidimensionale, inkompressible
Zweiphasen-Finite-Volumen-Rechnung (Wasser/Luft, VOF-Freifläche,
Schwerkraft und Oberflächenspannung) mit kraftgekoppelter Kugel.
Ein geeigneter Kandidat ist 6‑DOF mit bewegtem Overset-Gitter.
Für die Wassermassen- und Impulsbilanz einen solchen Solver nicht schon
aufgrund der VOF-Formulierung als konservativ freigeben: Die
Overset-Interpolation muss separat geprüft werden.

Für jede Zelle wird die Phasenmenge über die orientierten Flächenflüsse
aktualisiert. Über innere Flächen muss derselbe Fluss mit entgegengesetztem
Vorzeichen in beiden Nachbarzellen zählen. Wasserbilanz und Zeitintegrale
summieren; die Änderung des Fluid+Kugel-Impulses gegen Schwerkraft,
Wandreaktionen und offene Randflüsse prüfen. Offene Ränder bilanzieren
konvektiven Impuls, Druck und viskose Traktion; auf bewegten
Kontrollvolumina relativen Fluss u−w_mesh und geometrische Erhaltung
mit konstantem Testfeld prüfen. Für gekoppelte Phasen und
Impuls müssen die transportierten Phasenmassen zu den Impulsflüssen
passen. Abweichungen sind zu dokumentieren und müssen unter
Raum-/Zeitverfeinerung beherrscht sein; weder Quellterm noch
Overset-Austausch unsichtbar wegkalibrieren.

Vor einem Film: beruhigtes zweiphasiges Becken, Laplace- und
Kontaktwinkelprobe, Auftrieb, echte frei bewegte Kugel.
Dann identische Läufe bei 68°/120°, je Fall mehrere Netz- und
Zeitstufen mind. um Kontaktlinie, Kugel und Krone. Kontakt,
Oberflächenverschluss und Tiefenabschnürung protokollieren.
**Ereignisse sind Beobachtungen, keine manuell ausgelösten Stöße
oder Topologiewechsel.** Den adaptiven Zeitschritt am Kontakt
und an Grenzflächenbewegung/CFL limitieren; Ereigniszeiten
zwischen gespeicherten Zuständen einklammern.

**2. LBM-Abgleich.** Gleiche Kugel, Benetzung, Eingangsgrößen,
Ausgabezeiten, Messdefinitionen. Color-Gradient/MRT zunächst
bei den separaten Stabilitäts- und Kapillarkontrollen prüfen.
Navier–Stokes und LBM danach jeweils gegen dieselbe Realaufnahme,
nicht nur gegeneinander. Kein Sieg durch ein schöneres Bild bei
größerer Abweichung von der beobachteten Kugelbahn.

**3. Eigenständiges NO.** Auf ganzen numerischen Läufen trainieren,
getrennte Läufe zum Testen. Mindestens eine unbekannte
Geschwindigkeits-/Benetzungskombination in der Nähe des
Hohlraumübergangs aus dem Training heraushalten. Zunächst
Messkurven und Ereignisse, dann erst vollständige Felder. Film
synchron aus den vorhergesagten Feldern rendern. Die Realvideos
bleiben unabhängige Evidenz und werden nicht als Training
und Test zugleich verwendet.

**4. Kombinationen.** Zuerst NO für Netzpriorisierung oder
Prüf-Warnung, nicht für das erzwungene Eintreten eines Ereignisses.
Klassische Adaptivität ist die Vergleichsbasis; im Hybrid nur
Solver-Felder rendern und bei Unsicherheit auf Solver-Entscheid
zurückfallen. Laufzeitgewinn nur bei gleicher Realfilm-Genauigkeit,
gleichem physischen Zeitfenster und ausgewiesener Rechenumgebung werten.

### Pro Methode und pro Benetzung ist ein Real-Sim-Paar Pflicht

- Ein geteiltes Video mit synchr. Draufsicht und Seitenansicht:
  gleiche Orientierung, Projektion/Perspektive und kalibrierte
  Wasserlinie, kein optisches Nachziehen der Simulation an die Kugelbahn.
- t=0 = erster Kontakt als einziges Zeit-Alignment. Ohne verifizierte
  Kamera-Zeitbasis keine Aussage zu Millisekunden. Dann nur
  dimensionslose Geometrie (z/D, r/D, Kronenform), Ereignisreihenfolge
  und Topologie vergleichen; ein absoluter Zeitvergleich bleibt offen.
- Mindestens: Kugelmittelpunkt und Eintauchtiefe, Kronenradius/-höhe,
  Luftkanal ja/nein, Hohlraumtiefe, Oberflächenverschluss und
  Tiefenabschnürung (falls beobachtbar). Für jedes Merkmal Datei,
  Bildindex bzw. physikalische Zeit, Messunsicherheit und Abweichung
  aufführen. B-I soll den großen Luftkanal **nicht** reproduzieren,
  B-II soll ihn reproduzieren, Abweichungen sind Befunde.
- Getrennt ausweisen: **numerisch geprüft**, **qualitativ mit Realfilm
  verglichen**, **quantitativ gegen Experiment validiert**. Fehlen
  Rohbilder, Kalibrierung oder Rechte, keine Publikation einer
  angeblich vollständigen Filmvalidierung. Rohfootage nicht im ZIP
  weitergeben; zur Reproduktion die vorhandenen Originaldateien nutzen.

### Tatsächlich ausgeführte konservative Vorprüfungen

1. **Hydrostatischer Ereignistest.** Für Tiefe h der Kugelunterkante
   ist der eingetauchte Kappenanteil mit x = clip(h,0,D)
   durch V_w = π x²(R−x/3) gegeben. Der zusätzliche Auftrieb über
   reiner Luft beträgt (ρ_w−ρ_a)g V_w. Gewicht minus Luftauftrieb
   wirkt abwärts; die mechanische Energie mit integriertem
   Auftriebspotential bleibt in dieser Referenz konstant.
   Erster Kontakt bei h=0, vollständiges Untertauchen bei h=D.
   Das ODE-Ergebnis stimmt hier mit unabhängiger Energiequadratur
   überein (relative Energiedrift ca. 2,18×10⁻¹¹). Das Modell gibt
   30,97 ms bis h=D aus; **das ist ausdrücklich keine Vorhersage
   für das Video**: Ohne Wasserträgheit, Widerstand und deformierbare
   Oberfläche beschleunigt die Kugel sogar bis 1,94 m/s.
2. **Konservativer Finite-Volumen-Phasentransport.** In einem
   periodischen 3D-Volumen wird ein Rechteckkörper bei vorgegebener
   konstanter Geschwindigkeit transportiert. Auf den drei Gittern
   bleibt das Phasenvolumen exakt erhalten; die diffuse Form weicht
   dennoch von der exakten Translation ab (mittlerer L¹-Fehler
   0,02686 → 0,01909 → 0,01354). Deshalb muss ein Aufprallsolver
   konservativ **und** an der Grenzfläche hinreichend scharf sein.
   Dies ist ein Transporttest, noch keine gekoppelte
   Navier–Stokes- oder Aufprallrechnung.

**Abbildung (separates Studienmaterial):** Berechnete konservative Kontrollfälle.

3. **Zweiphasiger Navier–Stokes-Schichttest mit exakter Lösung.**
   Die inkompressiblen Gleichungen reduzieren sich für
   druckgetriebene stationäre Parallelströmung auf
   d/dz(μ du/dz) = −G. Die ruhende, ebene Grenzfläche trennt
   Wasser und Luft mit den Stoffwerten von Fall B; Geschwindigkeit
   und tangentiale Spannung sind dort stetig. Ein gemeinsamer
   Flächenfluss koppelt die Phasen (harmonischer viskoser
   Leitwert für die betrachteten Zellen).
   Der relative L²-Profilfehler im ausgeführten Finite-Volumen-Test
   beträgt 2,6121 %, 0,6504 % und 0,1624 % bei 16, 32 und 64
   Zellen. Die Impulsbilanz schließt schrittweise bis <2×10⁻¹⁹
   in den Recheneinheiten. Der falsche arithmetische Leitwert
   schließt ebenfalls die globale Bilanz, liefert aber auf dem
   feinsten Gitter 3,9584 % Profilfehler. Genau deshalb ist eine
   Bilanzprüfung keine physikalische Validierung.
   Die Grenzfläche steht in diesem Test fest; kein Spritzer,
   keine bewegte Kugel und keine Benetzung sind berechnet.
   Code, unabhängige Referenzlösung und CSV:
   `konservativ/schichtstroemung/`.

4. **Geometrische VOF-Gegenprobe.** Beim periodischen Transport
   eines ebenen Phasensprungs wird der tatsächliche geometrische
   Sweep ausgewertet, nicht der diffusere Donor-Cell-Fluss von
   Test 2. Bei CFL 3/16 und 256 Schritten in beiden Transportrichtungen
   stimmt der Phasenanteil zellweise mit der analytischen
   Referenz überein; das Flüssigkeitsvolumen bleibt exakt erhalten.
   Die Schwellenpassage α≥0,5 tritt wie analytisch erwartet
   in Schritt 30 auf. Das prüft ein diskretes Ereignis auf
   einem transportierten Feld, nicht den Aufprall.
   Siehe `konservativ/schichtstroemung/transport_vof.py`.

## 12. Vorläufige Filmzeit aus den echten Anflugframes

Die Containerfrequenz 29,97 fps ist die Montagegeschwindigkeit.
Die im Aufsatz genannten 800 Kamera-fps entsprächen 1,25 ms
pro **Originalbild**, nicht automatisch pro kodiertem Bild.

Aus der hydrophoben Seitenspur wurden vor dem Kontakt 35 Silhouetten
(n=1020…1054) abgetastet. Oberhalb der Wasserlinie wurde die tiefste
sichtbare dunkle Kugelkante pro Frame extrahiert; die Oberkante ist
anfangs durch den Bildausschnitt verdeckt. Die breite Silhouette
erreicht rund 35 Quellpixel. Wiederholte ganzzahlige Kantenlagen
allein beweisen keine Bildwiederholung. Ein Fit nutzt mit Richtung
nach unten die Formel

    y_px(n) = y* + (D_px/D)·[U_K (n−n_K)·δt + g ((n−n_K)·δt)²/2].

Mit D_px=35, U_K=1,72 m/s, Kontaktindex n_K=1054 und
Frames 1033…1051: **1,020 ms effektive Modellzeit pro kodiertem
Frame**, RMS 0,44 Pixel gegenüber 1,20 Pixel mit starr angesetzter
800-fps-Eins-zu-eins-Zuordnung (nur Lage frei). Sensitivität über
72 Kombinationen aus Fenster, Maßstab, Auftreffgeschwindigkeit
und Kontaktindex: **0,901–1,337 ms pro kodiertem Frame**.
Dieser Bereich ist keine statistische Konfidenzgrenze. Das
Verfahren setzt die im Aufsatz gemessene Geschwindigkeit als Anker
ein; es kann sie nicht unabhängig bestätigen und belegt weder
Kameratakt noch kontinuierlichen Zeitfaktor nach dem Schnitt.
Es prüft, ob die veröffentlichten Frames zu einer plausiblen Zeitbasis
passen. Tiefenabschnürung noch nicht in physikalische Millisekunden
umrechnen. Rohbildfolge/Fotometadaten oder unabhängige optische
Kalibrierung haben Vorrang.

Reproduzieren:
```sh
cd konservativ
OPENBLAS_NUM_THREADS=1 python3 kontrollfaelle.py
python3 zeitbasis.py
cd schichtstroemung
python3 layered_ns.py
python3 transport_vof.py
```

**Ausführungsgrenze:** Der produktive freie 3D-Aufprall wurde nicht
gestartet. Die Cloud hat keinen installierten geeigneten Solver;
die unprivilegierte Bereitstellung des passenden OpenFOAM-Runtimes
scheiterte an Paket-/Mirror‑Timeouts. Die Python-Fixtures sind keine
Ersatzfreigabe. Erst der verifizierte Zweiphasen-/Starrkörperlauf
und der Seiten-/Draufsicht-Vergleich gegen den Realfilm können die
Referenzstufe abschließen.


## 13. Quellenabgleich und Abweichungsregister

| Quelle / Prüfstelle | In der Studie bestätigt | Grenze oder Korrektur |
|---|---|---|
| Cornell-MPEG‑1 und MPEG‑2, Titelkarte um 00:06, synchrone Montage um 00:36–00:39 | 1,7 m/s direkt in beiden Dateien; hydrophil links, hydrophob rechts; Drauf-/Seitenansicht | Playback-Zeit und Titelkarte begründen keine Rohbild-Identität mit Abb. 1. |
| Truscott–Aristoff–Techet 2008, arXiv:0810.1888, erster Videofall | Text nennt Fr=5,15 und 60°/120° | Widerspruch zur lokalen Titelkarte bei üblichem Billardkugel-D. Nicht mit dem lokalen Film zu einem einzigen Satz von SI-Eingaben verschmelzen. |
| Truscott–Techet, *Phys. Fluids* 21, 121703, S. 121703‑1/2, Abb. 1 | D, Dichte, 800 Kamera-fps, U₀, Benetzungen, Vergleich ohne Drall sowie Befund Krone/Luftkanal | Fallzuordnung aus **Abb. 1 und ihrer Legende**; der Fließtext vertauscht I/II an einer Stelle. Die 97,5 ms sind der Bildabstand, keine gemessene Abschnürzeit. |
| Dasselbe Paper, Abb. 2–4 | Halb beschichtete Kugel bildet ohne Rotation Keil und seitliche Auslenkung; andere Erklärung als dauerhafte spinbedingte Querkraft | Kein Magnus-Nachweis allein aus Form/Bahn. Die Autoren diskutieren frühe Asymmetrie und spätere Spin-Kräfte getrennt. |
| Truscott–Techet, *JFM* 625, 135–165, §2–3.5 / Abb. 3 und 13 | Getrennter Drall-Fall C, leicht schräge Draufsicht, zwei Verschlussereignisse, dimensionslose Abschätzung | Kamerageometrie, Wassertiefe und Zeitangaben nicht zwischen B und C übertragen. Die Kräfte im Paper wurden modellgestützt aus der Bahn bestimmt. |
| Duez et al., *Nature Physics* 3, 180–183, Abb. 2 | Schwelle abhängig von fortschreitendem statischem Kontaktwinkel und Kapillargeschwindigkeit | Keine exakte Abriss-/Aufprallvorhersage für B. VOF/LBM soll das Ereignis aus dem Feld ergeben lassen. |
| Saito et al., *Phys. Rev. E* 108, 065305, Abstract und Zusatzmaterial | D3Q27, zentrale Momente, symbolische Skripte und begrenzte dynamische Genauigkeit bei Dichteverhältnis 1000 | Kein fertiger oder für Fall B qualifizierter Wasseraufprallsolver. Einphasen-Mach und Luft-Mach sind nicht die Wasser-Machzahl dieses Modells. |
| IAPWS, Wasser-/Oberflächenspannungs-Referenzen | Größenordnung der eingesetzten Eigenschaften bei 20 °C | Rundungswerte für die Rechnung; tatsächliche Versuchstemperatur und Wasserqualität unbekannt. |
| OpenFOAM/Alletto: Settling Sphere Contact Angle | Vergleichbarer 6‑DOF/VOF/Overset-Smoketest mit Benetzung | Nicht Fall B, keine konservative Abnahme allein durch Wahl von VOF. Eigene Bilanz- und Gitterprüfung bleibt erforderlich. |

**Folgekorrektur im Code:** Der bisherige Detektor beobachtete für den
Oberflächenverschluss die falsche Verbindung (unterer Hohlraum ↔
Atmosphäre). Ein Abriss in der Tiefe bei offener Oberfläche konnte so
beide Ereignisse melden. Korrigiert auf **oberer Hohlraum ↔ Atmosphäre**
vs. **oberer ↔ unterer Hohlraum**, mit zusätzlicher Negativprobe.
Die notwendige räumliche Bestätigung ist für echte Solver-Felder noch
offen. Terminologie-Referenz: [Aristoff & Bush, JFM, S. 8–9 im PDF](https://thales.mit.edu/bush/wp-content/uploads/2012/09/aristoff-splash.pdf#page=8).

**Status nach dem Quellenabgleich:** Quellenwerte und Annahmen getrennt.
Die konservativen Kontrollrechnungen, die Ereignisdetektortests und der
qualitative Realfilm-Befund liegen vor. Kein veröffentlichungsreifer
Real–Sim-Vergleich, keine gekoppelten Zielrechnungen und keine
Millisekunden-Validierung ohne verifizierbare Kamera-Zeitzuordnung.

## 14. Systematischer Ausbau: Modell, Solver, Kopplung, Auswertung

**Die Physik ändert sich zuerst.** CP2 beschreibt ein einphasiges Fluid mit
einer fest liegenden Randlinie, an der die Deckelgeschwindigkeit
vorgegeben ist. Beim Wassereintritt kennen wir die Anfangslage und
Auftreffgeschwindigkeit der Kugel, aber weder ihre weitere Bahn noch die
Form der Wasseroberfläche. Beide sind Unbekannte. In einem bereits
qualifizierten Zweiphasen‑Solver mit frei bewegtem Festkörper wäre das
ein neuer Satz Fallparameter, Randbedingungen und Auswertungen. Beim
bestehenden Buchkern fehlen dafür die nötigen Fähigkeiten; mehr
Gitterpunkte oder ein anderer Zeitintegrator reichen nicht.

Geprüfter Buchstand: Draft #152, Commit
`66eb956005af86addd58ff56537f76535f078e3d`.
[Kapitel III.5: D2Q9 und Wirbel‑Stromfunktion](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/66eb956005af86addd58ff56537f76535f078e3d/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L18-L70),
[C++‑Kern: BGK und vorgegebener bewegter Deckel](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/66eb956005af86addd58ff56537f76535f078e3d/argesim_benchmarks/kernels/cavity_d2q9.cpp#L103-L163),
[QSS/RK: C12‑Kontaktlokalisierung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/66eb956005af86addd58ff56537f76535f078e3d/docs/SOLVER_SELECTION.md#L114-L122).

### Was bleibt, was kommt dazu?

| Schicht | Wiederverwenden | Ergänzen, weil … |
|---|---|---|
| Physikalisches Modell | Navier–Stokes, starre Haftwand, Gravitation als Körperkraft | Wasser **und** Luft, Grenzflächenspannung, Benetzung, bewegter Starrkörper; sonst gibt es weder freien Pegel noch eine vom Fluid beeinflusste Bahn. |
| Numerischer Solver | Bilanztests, Wandtests, Netz-/Zeitschrittverfeinerung, CP2 als unveränderter Kontrollfall | Konservative Phasenadvektion und konsistenter Masse-/Impulstransport, Druckkopplung, bewegte Kugelgrenze. Ein vorhandener qualifizierter VOF- oder Zweiphasen-LBM-Kern wird **konfiguriert**; nur nicht unterstützte Fähigkeiten werden implementiert. |
| Kopplung | Bewährte ODE-Integration für den Starrkörper und Prüfmuster für Kräfte | Die zeitgleiche Kraft und Gegenkraft zwischen Fluid und Kugel sowie konsistentes Auffüllen/Entfernen bewegter Zellen; eine vorgegebene Deckelgeschwindigkeit ist kein Ersatz. |
| Ereignisse und Film | QSS/RK-Muster für Klammerung einer Nullstelle, bestehende Film-Synchronisation | Beobachter für Kontakt und Gas-Konnektivität, Bildkalibrierung, Kameraprojektion. Kein Impulsreset wie bei einem idealisierten elastischen C12‑Stoß. |

### Reihenfolge mit Eintritts- und Austrittskriterien

1. **Referenzfall einfrieren.** Beide Fälle B-I/B-II mit gleichem Durchmesser,
   gleicher Masse und 1,72 m/s, kein Drall; nominal 68°/120°. Den
   unbekannten Wasserstand und das Kameramodell als fehlend oder
   sensitivitätsgeprüft markieren. *Warum zuerst?* Andernfalls kann eine
   Abweichung vom Realfilm nicht sicher dem Solver statt den Eingaben
   zugeordnet werden. **Nachweis:** Fall‑Manifest mit Herkunft,
   Unsicherheit und den geprüften Videodatei‑Hashes; keine vermischten
   Werte aus Video A, Artikel B und Drall‑Fall C.
2. **Offenes Becken ohne Kugel.** 3D‑Domäne mit Luftüberstand,
   hydrostatischem Druck, festem Boden und Seiten und offenem oberen Rand.
   *Warum?* Der Solver darf das Wasser weder ohne Anlass in Bewegung
   setzen noch Luft am oberen Rand einschließen. **Nachweis:** ebener
   Pegel, dokumentierter Wasserhaushalt inkl. Randflüssen, keine
   merklichen Artefaktströmungen; gesondert Laplace‑Druck und konservativen
   Transport mit bewegter Grenzfläche prüfen.
3. **Benetzung bei fester Kugel.** Erst statischen Kontaktwinkel durch die
   Flüssigkeit und danach Krümmungs-/Netzabhängigkeit prüfen. Die nominellen
   Winkel sind keine gemessenen dynamischen Winkel; ±10° aus B als
   Sensitivitätsbereich führen und Rauheitsunterschied notieren. *Warum?*
   Eine vertauschte Phasenkonvention kehrt die Interpretation der beiden
   Versuchsfälle um. **Nachweis:** richtige Winkelkonvention, Wasser/
   Luft‑Volumen, Kontaktlinienkraft ohne doppelte Kapillarzählung.
4. **Bewegte Wand, dann frei bewegte Kugel.** Vorgeschriebene Kugelbewegung
   zuerst als technischer Stub (bewegte Kontrollvolumina; kein physisches
   Ergebnis), dann Kräfte und Drehmoment in Newton–Euler zurückführen.
   Untergetauchten Auftrieb getrennt vom Aufprall prüfen. *Warum?* Damit
   unterscheiden wir Fehler der Wandrekonstruktion von Fehlern der
   wechselseitigen Kopplung. **Nachweis:** korrekte Impulsbilanz inklusive
   Rand- und Netzbewegungsflüssen; unterschiedliche Anfangslagen relativ
   zum Gitter überprüfen. Den bereits gerechneten planaren Couette‑Test
   nicht als Nachweis für eine gekrümmte bewegte Oberfläche umdeuten.
5. **Konservativen Zweiphasen‑Aufprall ausführen.** Aus Luft starten;
   gemessene Auftreffgeschwindigkeit nachrechnen. Beide Benetzungen
   mit denselben Zeitschritt- und Netzregeln lösen. (t=0) am ersten
   Wasserkontakt als Beobachtung. *Warum?* Erst jetzt sind freie
   Oberfläche, Benetzung und Körperdynamik zusammen aktiv.
   **Nachweis:** Massenerhalt, Impulsbilanz und Netz-/Zeitkonvergenz
   der vorab festgelegten Ausgaben, kein Film aus einem abgebrochenen
   Lauf. OpenFOAM/VOF ist hier ein Kandidat, kein schon ausgeführter
   Ziellauf; Overset‑Flüsse separat bilanzieren.
6. **Ereignisse und Kameras abnehmen.** Postprocessing auf unveränderten
   gespeicherten Zuständen, mit Quellzeit und Unsicherheit pro Ereignis.
   Oberflächenverschluss: oberer Hohlraum verliert Verbindung zur
   Atmosphäre; Tiefenabschnürung: oberer und unterer Hohlraum trennen
   sich unter Wasser. Bei unaufgelöster Geometrie nur
   „Konnektivitätsänderung nicht eindeutig lokalisiert“ ausgeben.
   *Warum?* Ein echter Unterwasserabriss darf nicht als
   Kronenverschluss fehlklassifiziert werden. **Nachweis:** synthetische
   Negativfälle, zusätzlich räumliche Bestätigung im Solverfeld, und pro
   Benetzung reale und simulierte Seiten-/Draufsicht mit gleichem
   Projektionsmodell. Keine physikalische Zeitübereinstimmung ohne
   unabhängige Filmzeitbasis; qualitatives Urteil trotzdem möglich.
7. **Erst danach LBM, NO und Hybrid.** LBM zunächst material- und
   netzspezifisch qualifizieren, dann **denselben** eingefrorenen
   Benetzungsfall und **denselben** Auswerter verwenden. NO‑Training erst mit
   ausreichend vollständigen Referenzläufen; Testtrennung nach Aufprall
   statt Frame. Für Hybrid zunächst NO als Hinweis zur lokalen
   Netzentscheidung, mit Rückfall auf klassischen Indikator.
   **Nachweis:** jede Methode gegen Realfilm; Gewinn nur bei
   gleicher überprüfter Genauigkeit und offengelegten Rechenkosten.

### Schnittstellen eines separaten Labors

Die folgende Aufteilung ist ein **Entwurf**, keine Behauptung über bereits
vorhandene Runner oder Book‑Integration:

- `case`: Versionierte SI‑Parameter, Koordinaten, Anfangsbedingungen,
  Modellannahmen und Quelle je Wert; ein einziger Unterschied zwischen
  den zwei Fällen, sofern Rauheit nicht bewusst als separater Faktor
  variiert wird.
- `engine`: Diskretisierung, Materialgesetz, Flüssigkeits-/Gaskopplung,
  bewegte Wand, Newton–Euler und Bilanzbelege. Der Betrachter kann
  keine Zustände des Solvers ändern.
- `snapshot`: Zeit in SI, Gittergeometrie, Phasenanteil, Festkörperlage
  und ‑geschwindigkeit, Kräfte und ausgewählte Feldwerte; ausreichend
  feine Ausgabe um Kontakt und vermutete Einschnürung.
- `observables`: Pro Kandidatenereignis Zeitintervall, räumlicher Ort,
  Bestätigung und Auflösungswarnung; dazu Kugeltiefe, Kronenradius und
  Gasvolumen. Abwesenheit eines beobachteten Ereignisses nicht als
  Nullzeit speichern.
- `validation`: Kalibrierung und Videoprovenienz, eindeutig
  reproduzierbare Real‑Sim‑Bilder, Vergleichsgrößen, Unsicherheiten und
  getrennte Status „numerisch geprüft / qualitativ verglichen /
  quantitativ validiert“.

**Aktueller Stand:** Modellkontrakt, konservative Kontrollrechnungen,
LBM‑Wandprüfung und neun Ereignisregressionen liegen vor. Der
voll gekoppelte Aufprallsolver ist noch nicht einsatzbereit.
Der bestehende CP2‑Solver und der V12‑Draft werden durch diese
Studienfassung nicht geändert.

## 15. C++20-Aufpralllabor: modulare Implementierung und Nachweis

**Implementierungsentscheidung:** C++20; bestehende CP2‑Kerne und GitHub
Draft bleiben unangetastet. Alle neuen ausführbaren Module in diesem Paket
benötigen nur C++20 und die Standardbibliothek; kein Python und kein
Trainingsruntime beim Simulieren. Frühere Python‑Kontrollen sind
historische Referenzen in v7. Das beiliegende C++‑Paket enthält sie
bewusst nicht, und noch nicht jedes alte Python‑Hilfsprogramm
(Kamerasynchronisierung, Grafikexport) ist nach C++ portiert.

### Bauen und Module zur Laufzeit auswählen

```sh
cd cpp-aufprallkern
sh build.sh
cd build
./aufprall-lab --list
./aufprall-lab --run phase
./aufprall-lab --run phase-pressure events
./aufprall-lab --run phase pressure phase-pressure ns sphere events inference
```

Die Modulnamen wählen im **selben kompilierten Programm** einzelne
Prüfläufe aus. Die Liste wird vor dem Start vollständig validiert.
`--run phase-pressure events` führt zwei Prüfungen nacheinander aus,
nicht einen physikalisch gekoppelten Aufprall. Ein echter gekoppelter
Bausteinverband wird gesondert namentlich implementiert (hier
`phase-pressure`). `training-demo` ist absichtlich ein eigener
expliziter Lauf; `inference` lädt ein eingefrorenes Modell und trainiert
nicht. Das Laden unbekannter Formate oder ein unzulässiger Vorschlag
wird nicht stillschweigend als gültige Inferenz behandelt.

| Modul | Tatsächlich implementiert und ausgeführt | Noch nicht geleistet |
|---|---|---|
| `phase` | Derselbe integrierte Flächenfluss aktualisiert beide Zellen mit Gegenzeichen. Wasser/Luft und konvektiver Impuls nutzen dieselben Flüsse. Analytisch vorgeschriebene periodische Schicht in beiden Richtungen, 256 Takte je Richtung: Wasservolumen und Phasenfeld exakt, Impulsfehler ≤3,91×10⁻¹⁴ in Testeinheiten. 24 Assertions inkl. Gitterbewegung, falschem Vorzeichen, Donor‑Überschreitung und NaN. | Keine Rekonstruktion einer beliebigen gekrümmten Grenzfläche, keine Kapillarkraft oder Beckenwand. |
| `pressure` | 3D‑MAC‑Druckprojektion auf periodischem Netz, flächenbasierte Mobilität aus Nachbardichten, gaugekorrigiertes CG und nachgerechnetes Residuum. Mit Dichteverhältnis 829 sank der maximale Divergenzdefekt von 17,26 auf 7,64×10⁻¹² in Testeinheiten; Druck und Geschwindigkeit treffen die konstruierte Lösung. | Kein Betriebsnachweis der Druckprojektion mit offener Obergrenze, Kugel oder Kapillarsprung. |
| `phase-pressure` | Tatsächlich gekoppelte Sequenz: Phasen‑ und Impulsflüsse → aktualisierte Dichte → Flächengeschwindigkeiten → Druckprojektion. Exakt vorgegebene wandernde Schicht, je 64 Takte, beide Richtungen. Wasservolumenfehler 0, kein Scheindruck, Geschwindigkeitsfehler ≤1,51×10⁻¹⁴. | Noch keine selbst verformte Grenzfläche, kein Ausrunden der Kontaktlinie. |
| `ns` | Inkompressibles periodisches Navier–Stokes‑Zeitstepping mit konservativem konvektivem Fluss auf dem versetzten Gitter, Viskosität und Druckprojektion. Einphasiger Taylor‑Green‑Kontrollfall auf 3D‑Gittern (in dritter Richtung invariant): relativer L²‑Fehler 2,44×10⁻⁴ → 5,80×10⁻⁵ bei Verfeinerung, Maximaldivergenz <2×10⁻¹⁴. | Kein zweiphasiges, frei bewegtes Aufprallfeld. |
| `sphere` | Starrkörperlage, Drehrate, normiertes Lagequaternion und Kraft‑Gegenkraft‑Vertrag für einen gegebenen Impuls. 18 Assertions, inklusive Nachrechnung des hydrostatischen Kontaktfalls: 1,72 m/s am Kontakt, 30,974 ms bis volle Eintauchtiefe im vereinfachten Modell. | Kein Impulsintegral einer berechneten Wasserströmung. Eintauchzeit nicht am Realvideo validiert. |
| `events` | 3D‑Gas‑Konnektivität auf echten Arrays, nur flächenbenachbarte Zellen; Persistenz und Ereignisklammer. Alle 12 C++‑Regressionen bestanden, darunter Tiefenabschnürung bei offener Oberfläche und umgekehrt. | Physische Ortsklassifikation und Masken aus berechneten Aufprallfeldern müssen noch angeschlossen werden. |
| `inference` | Native C++‑Inferenz lädt eingefrorene lineare Demonstrationsgewichte und prüft Version und Einheiten. Getrenntes C++‑Demotraining auf synthetischen Daten, Inferenz auf nicht trainiertem Beispiel. Test der Kopplung mit Gegenimpuls, Eingabe- und Energiebudget und Null‑Korrektur bei Ablehnung; 10 Assertions. | Das ist **kein FNO oder GINO**, kein trainiertes Aufprallmodell, kein bereits lauffähiger ONNX‑Import. |
 
### Welche Kopplungen der produktive Kern noch schließen muss

1. **Geometrische Grenzflächenflüsse:** Im geprüften Schichttest kommen sie
   aus einer analytischen Vorgabe. Für die Rechnung aus α und lokalen
   Normalen rekonstruieren, etwa durch PLIC, und die gleichen Flüsse
   für Stoffe und Impuls benutzen. Prüfen: schräg transportierter
   Phasenkörper, reversible Scherung, Boundedness ohne nachträgliches
   Wegclippen.
2. **VOF, Kapillarkraft, Benetzung und Druck:** konservative Impulsbilanz
   und druckkonsistent ausgewogene Grenzflächenkraft gemeinsam
   testen (ruhender Tropfen, hydrostatisches Zweiphasen‑Becken,
   Benetzungswinkel durch die Flüssigkeit). Für die Zielrechnung
   reicht eine periodische Druckprojektion nicht; offene Luftgrenze
   und feste Beckenwände brauchen reale Randbehandlung.
3. **Fluid und Kugel:** vom Solver berechnete Wandkräfte und
   Kontaktlinienbeitrag an den vorhandenen Starrkörperteil liefern,
   neue Kugellage und Wandgeschwindigkeit zurückgeben. Gleiche
   Beiträge mit Gegenzeichen am selben Ort und Zeitpunkt zählen;
   überdeckte Zellen konservativ behandeln. Der aktuelle Code prüft
   den Impulsaustausch **bei gegebenem Impuls**, er berechnet diesen
   noch nicht an einer realen nassen Kugel.
4. **LBM und Kopplung:** Erprobter Einphasen‑TRT bleibt als Kontrollkern.
   Zweiphasen‑LBM erst nach Modellwahl und verifizierter Dichte‐/
   Mach‐Skalierung anschließen. Für einen FV↔LBM‑Hybrid einen
   gemeinsam orientierten, über das gemeinsame Zeitfenster
   integrierten Massen‑ und Impulsfluss definieren, keine unabhängigen
   Korrekturen beider Seiten. Ereignisse sollen nur mitlesen.
5. **Echte trainierte NOs:** Adapter zu signierter bzw.
   prüfsummengebundener Modelldatei mit dokumentierten Tensorachsen,
   Einheiten, Skalierung, Gitter‑ und Modellversion. Ein optionaler
   nativer ONNX‑Runtime‑Backend ist möglich, wenn tatsächlich
   exportiertes Modell, unterstützte Operatoren und Laufzeit vorliegen.
   Die Demoinferenz bleibt das belastbare Einheiten‑ und Fallback‑Fixture.
   Ein Energie‑Fallback gilt hier nur für **als dissipativ
   deklarierte** Korrekturen; Schwerkraft, Druckarbeit und nicht
   dissipative Erhaltungsmodelle dürfen nicht damit verwechselt werden.
6. **Erst dann Ziel‑Ausführung und Realfilm‑Abnahme:** Beide Winkel auf
   identischer Geometrie, zunächst numerischer Referenzlauf ohne
   Learner. Ereignispunkte und Bilanz ausgeben. Erst gegen die
   Videoansichten vergleichen, dann LBM, NO und Hybrid bewerten.
   Keine Wasseraufprallsimulation aus den Kontrollplots oder dem
   analytisch verschobenen Phasenstreifen ableiten.

**Definition of Done:** Zwei tatsächlich gerechnete, reproduzierbare
B‑Aufprallläufe mit passender Wasser-/Impulsbilanz, räumlich bestätigten
Ereignissen und Vergleich beider Ansichten mit dem Original. Numerische
Kontrollen, C++‑Umstellung und Laufzeit‑Auswahl sind hier umgesetzt;
die Produktion dieses Aufpralls und sein Real–Sim‑Film sind offen.


## 16. Verbindliche Filmabnahme (Definition of Done)

### Was geliefert werden muss

- **B-I (hydrophil, 68°) und B-II (hydrophob, 120°):** je ein Vergleichsfilm
  mit vier Feldern: Original und Simulation jeweils von der Seite und von oben.
  Ein zusätzlicher gemeinsamer Übersichtsfilm ist möglich, ersetzt aber keinen
  der Einzelvergleiche. Für jede Methode, die als validiert bezeichnet werden
  soll, gelten dieselben Kriterien und Referenzbilder.
- Sichtbares Kontakt-Nullsignal, physikalische Zeit in ms, gleiche
  Abspielgeschwindigkeit innerhalb jedes Vergleichs und geometrische Skala.
  Die Simulation wird in die kalibrierte Kameraperspektive projiziert;
  freie 3D-Perspektive und Strömungsfarben sind Zusatzansichten, kein Ersatz.
- Mitliefern: Fallparameter, Code- und Modellstand, Frame-zu-Zeit-Zuordnung
  mit Unsicherheit, Kameraabgleich, Gitter- und Zeitschrittstudie, CSV der
  Messkurven und Ereignisintervalle, Auswertungs- und Renderanleitung,
  Prüfsummen. Kein Originalmaterial im öffentlichen ZIP ohne geklärte Rechte;
  für den lokalen Vergleich muss der Renderer die Originaldatei übergeben
  bekommen. Eine nachstellbare Komposition ist kein Nachweis vor der
  tatsächlichen Sicht- und Messprüfung des gerenderten Vergleichs.

### Wie geprüft wird

1. **Referenzidentität und Kalibrierung:** Beide Originalfälle und alle vier
   Ausschnitte anhand der lokalen Archivdatei, Prüfsumme und Framebereiche
   belegen; räumlich am Kugeldurchmesser und den sichtbaren Bezugslinien,
   zeitlich am Erstkontakt und einer belegten Erfassungszeitbasis
   synchronisieren. Container-fps und nominelle Hochgeschwindigkeits-fps
   nicht gleichsetzen. Die vorläufige Anflugschätzung allein reicht nicht
   für die quantitative Abnahme in Millisekunden. Jeder Blick behält seinen
   eigenen dokumentierten räumlichen Kalibrierfehler. Keine nachträgliche
   Zeitverzerrung oder individuelle Verschiebung von Ereignissen.
2. **Blind auswertbare Merkmale:** In der Seitenansicht mindestens
   Kugelzentrum und Eintauchtiefe, beobachtbare Kavitätenkontur und deren
   Tiefe/Breite. In der Aufsicht mindestens sichtbar projizierter
   Spritzkronenradius und, soweit aufgelöst, Symmetrie. Erstkontakt für beide
   Fälle; größte Kavitätenausdehnung und gegebenenfalls Oberflächenverschluss
   und tiefe Abschnürung im hydrophoben Fall separat, jeweils als
   Frame-Intervalle. Verdeckung oder nicht trennbare Ereignisse als
   „nicht beobachtbar“ markieren, nicht als Nullwert oder PASS.
3. **Vorab Grenzen festlegen:** Für die beobachtbaren Pflichtmerkmale
   Vergleichsfenster, Messverfahren, Fehlermaße und fachlich begründete
   Grenzwerte vor Sichtung der Simulation dokumentieren; Unsicherheiten der
   Referenz und der numerischen Auflösung getrennt ausweisen. Keine
   PASS-Entscheidung solange Pflichtgrenzen oder Kalibrierung fehlen.
   Auf die Vergleichskurven normierte Längen (z. B. x/D) und Zeitfehler
   zusätzlich in SI berichten. Die Benetzung muss den beobachteten
   qualitativen Unterschied ergeben: keine große Unterwasser-Luftkavität
   bei B-I, ausgeprägte bei B-II. Dieser Befund allein ist noch kein PASS.
4. **Film und Zahlen zusammen abnehmen:** Aus denselben Feld- und
   Kameradaten rendern, aus denen die Vergleichsmetriken berechnet werden.
   Das Ergebnis ist nur dann „validiert“, wenn beide Filme dekodiert und
   kontrolliert sind und beide Fälle die vorab definierten Pflichtprüfungen
   bestehen. Kalibrierte Messung und Reproduzierbarkeit müssen nachweisbar
   sein. Modellanpassungen anhand eines Clips sind Kalibrierung, keine
   unabhängige Validierung an demselben Clip; darüber hinausgehende
   Generalisierung verlangt separate Experimentläufe.

### Stand dieser Revision

**OPEN.** Originalaufnahmen und der beobachtete Unterschied sind belegt.
Die absolute Zeitzuordnung ist noch nicht bestätigt; vollständige gekoppelte
Aufprallfelder, quantitative Fallvergleiche und abgenommene Filme fehlen.
Die nächste numerische Stufe (geometrische Rekonstruktion des
Flüssigkeitsinterfaces) ist ein Baustein, kein Abnahmeergebnis.

## 17. Verbindlicher Softwareentwurf: modularer und erweiterbarer C++20-Kern

**Leitentscheidung:** Fachliche Module werden zur Laufzeit über ein versioniertes
Fallprofil zusammengesteckt. Der Integrator kennt Schnittstellen, keine konkreten
Solver. Zunächst statisch gebaute Module mit Laufzeitregistrierung; damit sind
Auswahl und Deaktivierung dynamisch, ohne eine instabile binäre C++-Plugin-ABI
einzuführen. Module werden für einen Lauf vor dem ersten Zeitschritt festgelegt;
kein Hot-Swap mitten im Aufprall.

| Modul | Vertrag und unabhängiger Prüffall |
|---|---|
| Gitter, Felder, Einheiten | Geometrie, Randkennungen, SI-Skalierung und Feldanordnung; Test mit gedrehtem/manuell konstruiertem Gitter. |
| Referenzsolver: FV-Navier–Stokes + VOF | Druckprojektion, Impulsbilanz, Phasentransport, Kapillarität und Benetzung über definierte Schnittstellen; einzeln mit Herstelllösung, konservativer Advektion, Laplace-Druck und statischem Kontaktwinkel prüfen. |
| LBM-Backend | Separater Strömungssolver für denselben Fall; unabhängige Tests für Kollision, Streaming, Randzellen und Maßstabsabbildung. Kein impliziter Austausch des Referenzsolvers. |
| Starrkörper und Kopplung | Pose, Kräfte und Drehmomente; je Kopplungsfläche genau ein bilanziertes Impulspaar, sauberer Zeitbezug und keine doppelt gezählte Kontaktlinienkraft. Test mit vorgegebenen Kräften, Momenten und Gegenbuchung. |
| Ereignisse | Beobachten akzeptierte Zustände, melden Zeitintervalle, Sichtbarkeit und Ursache. Keine stillen Zustandsänderungen. Falls ein Ereignis eine Änderung auslösen soll, entscheidet der Integrator über eine explizite, reproduzierbare Regel. |
| Neural Operator und Hybridkopplungen | NO-Inferenz erhält typisierte Felder und Metadaten; Checkpoint, Einheiten, Skalierung und Auflösung werden vor Nutzung geprüft. Eigenständiges NO-Experiment oder explizit aktiviert als Zusatzkorrektur mit dokumentierter Rückfallregel. FV/LBM-Interface bilanziert gemeinsame Flüsse; keine direkte Kopplung interner Datenstrukturen. |
| Auswertung und Filme | Lesen akzeptierte Zustände über ein versioniertes Ausgabeformat; getrennt vom Solver reproduzierbar. Dieselbe Auswertung für FV, LBM, NO und Hybrid, stets gegen dieselbe Realfilmreferenz. |

**Ablauf eines Laufs:** Konfiguration und Fähigkeiten prüfen → Zeitschritt und
Kopplungsstrategie wählen → Zustandsvorschlag ausführen → Erhaltung,
Gültigkeitsgrenzen und notwendige Konvergenz prüfen → bei Fehler gesamten
Versuchsschritt verwerfen → akzeptierten Zustand, Bilanz und Ereignisse ausgeben.
Die Reihenfolge innerhalb eines Schritts gehört zum geprüften Integrationsverfahren,
nicht zu einer frei umstellbaren Liste. Ausgabe, Rendering und reine Beobachtung
dürfen den numerischen Zustand nicht verändern. Teilmodule erhalten keine
Schreibrechte auf fremde Zustände; Übergaben erfolgen über explizite Felder,
Grenzflüsse und Zeitstempel.

**Laufprofile:** Minimalreferenz, FV-VOF mit Starrkörper, LBM mit Starrkörper,
reine NO-Inferenz und Hybrid sind getrennte Konfigurationen. Ereignisse, Diagnostik
und Filmexport werden einzeln aktiviert. Pflichtabhängigkeiten bleiben Pflicht:
Ein Aufprallprofil ohne freien Spiegel oder kompatible Körperkopplung wird vor
dem Lauf abgelehnt. Fehlende Module oder nicht kompatible Modellgewichte
verursachen eine klare Fehlermeldung. Ein ausdrücklich konfigurierter Rückfall
auf den klassischen Solver wird im Laufprotokoll sichtbar.

**Reproduzierbarkeit:** Effektives Profil, Modulversionen, Modellprüfsummen,
Gitter, SI-Skalierung, Randbedingungen und Laufzeitoptionen werden mit jedem
Ergebnis gespeichert. Checkpoints enthalten alle für die Fortsetzung benötigten
Zustände inklusive Integrator- und Ereignishistorie. Neustarttest gegen einen
ununterbrochenen Lauf ist Pflicht; bitgleiche Reproduktion nur dort zusagen,
wo sie nachgewiesen ist, sonst numerische Toleranz angeben.

**Portierung und Erweiterung:** Bestehenden Python-Fall zuerst als Referenz
einfrieren, dann Modul für Modul nach C++ portieren. Nicht bloß den alten
Output nachbilden: zusätzlich analytische Gegenproben und fehlerhafte Eingaben
testen. Neuer Solver oder Modelladapter muss ohne Änderung am Ereignis-,
Auswertungs- und Rendercode registrierbar sein. Erweiterbarkeit gilt erst
als nachgewiesen, wenn ein zweites Backend denselben Schnittstellen- und
Ausgabetest besteht. Die Filmabnahme aus Abschnitt 16 bleibt davon unberührt.

**Status:** Architekturvertrag, kein Implementierungsnachweis. Der aktuelle
Prototyp kann Kontrollmodule separat auswählen. Vollständig austauschbare
Aufprall-Backends, Produktionsprofile und die Filmvalidierung sind noch offen.


## 18. C++-Nachweis: geometrische Phasenrekonstruktion und Transport

**Idee:** Ein Zellfüllgrad sagt, wie viel Wasser in einer Zelle steht, aber
nicht wo. Das Modul erhält den Füllgrad und eine vorgegebene Normalenrichtung.
Es rekonstruiert daraus eine Ebene, die das korrekte Wasservolumen abschneidet.
Dann bestimmt es geometrisch, welcher Teil des Wassers bei einem gerichteten
Teilzeitschritt tatsächlich durch die Zellfläche tritt.

Im normierten Einheitsquader gilt Wasser für n·x ≤ c. Zur Volumenberechnung
wird die Koordinate mit größtem Betrag der transformierten Normalkomponente
analytisch integriert. Über den übrigen Koordinaten ergibt sich ein Bereich
voller Höhe und ein Bereich mit linearer Höhe. Beide Polygone werden
ausgeschnitten und die lineare Höhe je Dreieck über den Schwerpunkt exakt
integriert, bis auf Gleitkommarundung. Eine monotone Bisektion bestimmt c.
Für den gerichteten Fluss wird dasselbe Volumenintegral im ausgestrichenen
Teilquader ausgewertet. Das Vorzeichen folgt der Flächenrichtung;
die Ausgabe ist ein Anteil des Zellvolumens und wird genau einmal in m³
umgerechnet. Die Tests verwenden Einheitsvolumina.

Die Kopplung mit dem konservativen Transport verbucht denselben gerichteten
Wasser- und Gasfluss auf beiden Seiten der Fläche. Eine Abweichung des
geometrischen Flusses von der je Donor verfügbaren Wasser- und Gasmenge
wird nur innerhalb einer expliziten Rundungstoleranz auf die zulässige
Flussgrenze gesetzt. Größere Abweichungen werden abgelehnt. Die Zellfüllung
selbst wird nicht nachträglich abgeschnitten.

**Ausgeführt:** 11.101 Einzelprüfungen, darunter exakte Tetraeder- und
Prismenvolumina, Spiegelung, Komplement, Grenzfüllgrade, beide Flussrichtungen
und ungültige Eingaben. Die schräge, spanweit gleichförmige Schicht wurde
mit unabhängig analytisch bestimmter Referenz je 16 Schritte pro Richtung
transportiert. Maximaler Füllgradfehler bei Rekonstruktion und Transport:
jeweils 2,22·10⁻¹⁶ in diesem Test. Zellfüllgrade blieben in [0,1];
Wasser und transportierter Impuls bestanden den Bilanztest. Der Aufruf
aller bisherigen Kontrollmodule und der separate PLIC-Lauf mit ASan/UBSan
waren erfolgreich. LeakSanitizer war deaktiviert.

```sh
cd cpp-aufprallkern
sh build.sh
cd build
./aufprall-lab --run plic
```

**Grenze:** Der kontrollierte Transport setzt die Normalen voraus. Aus einem
allgemeinen Füllgradfeld müssen Normalen und Krümmung noch rekonstruiert
werden. Geprüft wurde ein gerichteter Sweep, kein ungesplitteter Transport
mit mehreren ausströmenden Flächen. Es fehlen insbesondere abgestimmte
Kapillarkraft und Druckgradient, Benetzungsrandbedingung, die zweiseitige
Kraftkopplung am bewegten Körper und der reale Aufpralllauf.
**Filmabnahme: weiterhin offen.**

## 19. Grenzflächenrichtung aus dem Volumenanteilsfeld

Im Vorgängertest war die Orientierung bekannt. Das neue unabhängige
C++20-Modul `plic-normals` bekommt dagegen nur Zellfüllgrade. Es wählt
aus der orientierten zentralen Differenz eine erste Höhenrichtung. In
dieser Richtung summiert es die Füllgrade über je sieben Zellen in
neun benachbarten Spalten. Vollständig erfasste, monotone Spalten haben
an den Enden entgegengesetzte reine Phasen. Dann liefern die
Höhendifferenzen die beiden Querkomponenten der orientierten Normale.
Für eine ebene Fläche ist die mittlere Höhe in einer Spalte gleich
der Höhe über der Spaltenmitte; die Differenzen reproduzieren ihre Neigung.

Die Normale zeigt von Wasser zu Luft und wird an PLIC in lokalen
Zellkoordinaten übergeben. Bei unterschiedlichen Zellbreiten muss eine
physikalische Normale mit inversen Zellbreiten umgerechnet und erneut
normiert werden. Rand- und Geisterzellen kommen vom Fallmodell, nicht
aus einer Annahme der Rekonstruktion. Ist keine vollständige monotone
Spalte verfügbar, ist die zentrale Differenz als Rückfall gekennzeichnet.
Eine konstante gemischte Umgebung ohne aufgelöste Richtung liefert keine
Normale. Nicht endliche oder unzulässige Eingaben werden abgelehnt.

**Geprüft:** 720 schräge Ebenen mit wechselnden Achsen und Orientierungen,
insgesamt 7.206 Einzelprüfungen. Vergleich der aus dem Füllgrad
rekonstruierten Normale und der vorzeichenbehafteten PLIC-Volumenflüsse
mit einer unabhängigen analytischen Formel. Größter Normalen-Komponentenfehler
3,11·10⁻¹⁵, größter Flussfehler 1,08·10⁻¹⁵ Zellvolumina in diesen
Ebenentests. Reine Zellen, fehlende Richtung, nicht monotone und unvollständige
Spalten und ungültige Eingaben sind getrennt geprüft.

```sh
cd cpp-aufprallkern
sh build.sh
cd build
./aufprall-lab --run plic-normals
```

**Nicht nachgewiesen:** Genauigkeit auf gekrümmten oder dünnen Grenzflächen,
Krümmung und kapillarer Kraft-Druck-Ausgleich, Kontaktwinkel an der bewegten
Kugel, gekoppelte Aufprallrechnung und Vergleichsfilme. Nächstes Prüfgate
vor dem Kugellauf: statischer Tropfen mit Laplace-Druck und gemessenen
spuriösen Geschwindigkeiten, plus Gitterverfeinerung.

## 20. Kapillarkraft und Druck: Gleichgewicht mit bekannter Krümmung

**Ziel:** Zuerst ausschließen, dass der diskrete Kapillarterm und die
Druckprojektion bereits bei bekannter Krümmung gegeneinander arbeiten.
Der neue C++20-Prüfpfad verwendet dieselben orientierten MAC-Flächen,
denselben Druckgradienten und dieselbe inverse Flächendichte für beide
Terme. Für konstantes κ ist der Kapillarterm deshalb exakt der diskrete
Gradient von σκ α, abzüglich numerischer Lösefehler. Der Sollwert ist
p(Wasser)−p(Luft)=2σ/R. Ein Test nur gegen Geschwindigkeit null
wäre zu schwach: Auch eine umgekehrte Kraft könnte vom falsch
orientierten Drucksprung ausgeglichen werden.

**Ausgeführt:** periodischer Einheitswürfel, nicht gitterzentrierter
Tropfen, 16³, 24³ und 32³ Zellen, zwei Radien (0,17 und 0,23 m).
Geometrische Füllgrade aus Querschnittsintegration und Subzellquadratur;
ρWasser=998,2 kg/m³, ρLuft=1,204 kg/m³, σ=0,0728 N/m. Aus ruhendem
Anfangszustand wird ein Kapillarkraft-Prädiktor gebildet und projiziert.
40 Prüfaussagen bestanden:

- Drucksprung 0,85647059 bzw. 0,63304348 Pa; maximaler absoluter Fehler
  1,55·10⁻¹⁴ Pa über die sechs Testfälle.
- Größte verbleibende MAC-Geschwindigkeitskomponente 7,49·10⁻¹⁸ m/s,
  maximale Divergenz 4,15·10⁻¹⁶ s⁻¹.
- Negativkontrollen: falsches Krümmungsvorzeichen erzeugt falschen
  Drucksprung; absichtlich räumlich verzerrte Kraft hinterlässt
  1,68·10⁻⁷ m/s; σ=0 ergibt weder Kraft noch Druck; ungültiges α wird abgelehnt.

```sh
cd cpp-aufprallkern
sh build.sh
cd build
./aufprall-lab --run capillary
```

**Was dieser Test nicht zeigt:** κ=2/R wurde vorgegeben, nicht aus α
ermittelt. Die Ergebnisse sind ein diskreter Gleichgewichtstest, keine
nachgewiesene Gitterkonvergenz für real berechnete Krümmung und kein
instationärer Tropfenlauf. Nächste Stufe ist κ aus den Höhenstencils,
zuerst mit analytischer Krümmungsreferenz, dann mit Drucksprung und
parasitären Strömungen bei verfeinertem Gitter. Danach folgen
Kontaktwinkel und bewegte Festkörperkopplung. Die Abnahme über beide
Originalfilme bleibt unverändert offen.

## 21. Physikalische Pflichtprüfungen für den Aufprallsimulator

Die Filmabnahme in §16 ist **notwendig, aber nicht ausreichend**. Die
Bilanz-Prüfungen müssen für denselben Lauf und dieselben Felddaten gelten.
Die Lehrbuchgrundlage ist die Trennung von **Schrittweitenkonvergenz,
Zwangsbedingungen, Energiebilanz und Langzeitdrift**: [Band I.5,
Energiezuwachs bei expliziter Zeitintegration](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/b3bf91450d80fb587dfe7455fd5877a9f35b6802/book/canonical/band1/ch05_ode_explizit.tex#L233-L292);
[Band I.8, erfüllte Bindung bei dennoch messbarem Energiefehler](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/b3bf91450d80fb587dfe7455fd5877a9f35b6802/book/canonical/band1/ch08_dae_zwangsbedingungen.tex#L284-L303);
und [Band III.5, Randbedingungen und Massenerhaltung](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/blob/b3bf91450d80fb587dfe7455fd5877a9f35b6802/book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex#L37-L59).
Die nachstehende gekoppelte Bilanz ist der Studienvertrag, keine Behauptung,
die Buchkapitel lieferten bereits einen validierten Aufprallsolver.

| Pflichtprüfung | Messgröße und Abnahme |
|---|---|
| Wasser und Luft getrennt | Änderung der beiden Phasenmassen gegen den zugehörigen Nettozufluss; in der geschlossenen, nicht verdampfenden Kontrolle je konstant. Die Summenmasse allein reicht nicht. Keine negativen Dichten, kein Clipping zur Kaschierung von Fehlern. |
| Impuls und Drehimpuls | Fluid und Körper gemeinsam; Änderung gegen advektiven Randtransport sowie äußere Kräfte und Momente, einschließlich Schwerkraft und Wandreaktion. Einheitlicher fester Bezugspunkt für Körper, Flüsse und Drehmomente. Interne Fluid-Körper-Impulse müssen als Paar aufgehen. |
| Mechanische Energiebilanz | Kinetische Energie von Fluid und Körper (Translation und Rotation), gravitative Energie, Luft-Wasser-Fläche und geänderte Festkörperbenetzung erfassen. Das Residuum ist ΔE − äußerer Energieeintrag + physikalische Dissipation. Separate Beiträge für Energiefluss, Arbeit, Viskosität und gegebenenfalls modellierte Kontaktlinienverluste. |
| Kinematik, Füllgrad und Geometrie | Divergenz und Druckresiduum sowie Integritäts-, Gitter- und Zeitschrittgrenzen protokollieren. Kein unphysikalischer Materialdurchtritt an Festkörper/Wand, keine unzulässige Überlappung; Winkelmessung am Festkörper gegen das tatsächlich gewählte Benetzungsmodell. |
| Verfeinerung und Restfehler | Passgrenzen je Fall vor der Auswertung festlegen und an physikalischer Referenzskalierung orientieren. Lokale Spitzen, vorzeichenbehaftete kumulierte Drift und Summe der betragsmäßigen Schrittresiduen über Kontakt und Abschnürung berichten. Gitter und Zeitschritt getrennt variieren. Keine Gesamtfreigabe durch bloßes Wegmitteln oder einen schönen Film. |

Für den viskosen, isothermen Aufprall ist die **mechanische Energie nicht
konstant**. Ihr Abbau durch Zähigkeit entspricht thermischer Dissipation.
Die modellierte viskose Dissipation muss unabhängig aus Geschwindigkeits-
gradienten, etwa über die integrierte Newtonsche Dissipation
2μD(u):D(u), ausgewertet werden, nicht als Rückschluss aus der fehlenden
Energie. Eine Benetzungsenergie relativ zur Festkörper-Gas-Grenzfläche
kann bei homogenen Flächen und statischem Young-Gleichgewicht mit
(σ_Sℓ−σ_Sg) A_benetzt beschrieben werden. Hysterese oder eine explizite
Reibung der Kontaktlinie bleiben davon getrennt. Gravitative Energie
und Schwerkraftarbeit nicht doppelt zählen; relativ zu einem festen
Gravitationsdatum auch den Ab- und Zufluss potentieller Energie buchen.
Bei bewegtem Kontrollvolumen ist der advektive Transport relativ zum Rand
anzusetzen. Für eine kompressible LBM-Variante ist ein eigener, zu ihrer
Zustandsgleichung passender Energievertrag nötig; diesen inkompressiblen
Kontrollvertrag nicht unbesehen übernehmen.

Die Bilanz läuft mit identischem Zeitbezug für alte/neue Zustände,
Flächenflüsse und integrierte Kräfte. Sie erhält dieselben konservativen
Flüsse wie der Zeitschritt und liest weder rückgerechnete „Verluste“
noch eine geglättete Ersatzspur aus dem Film. Die Druckprojektion allein
liefert keinen Nachweis korrekter Kraft, Energie oder Benetzung.

**Umgesetzt:** `./aufprall-lab --run balance` prüft die Bilanzarithmetik
und das Ablehnungsverhalten mit Testdaten. 19 Prüfaussagen, unter anderem
dissipative und offene Kontrollfälle, getrennte Phasenmassen, falsches
Vorzeichen, ungebuchten Drehimpuls und kompensierende Schrittfehler.
Im ungedämpften Lehrbuch-Federwagen LB-01 erkennt die Bilanz den
expliziten Euler-Energiezuwachs von 0,0025 J beim ersten Schritt
(m=2 kg, k=8 N/m, q₀=0,25 m, h=0,05 s), während die implizite
Mittelpunktregel für dieselbe quadratische Energie besteht.

**Offen:** Anschluss des Prüfmoduls an den ganzen Aufprall-Zeitschritt,
insbesondere Feldquadraturen für Energie, Außenflüsse, Kontaktlinie und
viskose Verluste, sowie physikalische Toleranzen für diese Auflösung.
Die Kunstfälle weisen nicht nach, dass ein Aufprall bereits Energie
bilanziert oder validiert ist.

## 22. Vorhandene Python-Solver als Referenz für die C++-Portierung

Portiert wird nur, was ein prüfbares physikalisches Teilproblem und eine
brauchbare Integrationsschnittstelle hat. Jede Übernahme erhält drei
getrennte Urteile: **Python↔C++-Parität**, **unabhängige physikalische
Verifikation**, **tatsächliche Integration in den Aufprallschritt**.
Eine bestandene Portierung ändert die Grenzen des ursprünglichen Modells nicht.

| Bestand | Portierungs- und Integrationsurteil |
|---|---|
| `layered_ns.py`, zweiphasige geschichtete FV-Strömung | Nach C++20 portiert und unter `layered-fv` zuschaltbar. Interne geteilte viskose Traktion, harmonische Grenzflächenmittelung und impliziter Referenzschritt eignen sich zur Überprüfung des späteren viskosen Operators. Das 1D-System selbst ist wegen feststehender ebener Grenzfläche und vorgegebener Geometrie **kein** 3D-Aufprall-Backend. |
| `transport_vof.py`, periodische geometrische Schicht | Direkter Kandidat für Paritätsprüfung des C++-Flusspfades. Beide Implementierungen haben unabhängige Kontrollläufe, aber Startlage, Geschwindigkeits-/Dichteskalierung und Diagnosepunkt müssen für denselben Vergleich exakt harmonisiert werden. Der Referenzfall ersetzt keine deformierende 3D-Grenzfläche. |
| `kontrollfaelle.py`, Hydrostatik und Spenderzellen | Hydrostatischer Kontakt und Eintauchereignisse eignen sich zur Prüfung des C++-Starrkörper- und Ereignisadapters. Erst exakte Kraftgleichheit, Startzustand und Ereigniskriterium abgleichen. Spenderzellen bleiben bewusst diffusive Negativ-/Baselinekontrolle, nicht Default für Aufprall. |
| `ereignisse.py` | Read-only-Analyse, kein Solver; C++-Pendant existiert bereits. Gemeinsame Feldfixtures mit identischen Masken, Zeitstempeln und Konnektivität für echte Cross-Language-Parität fehlen noch. |
| CP2-LBM-Pilot | Getrenntes Kavitätenexperiment. Kandidat für Portierung von Streaming/Kollision und periodischen Kontrollfällen; für Wasser/Luft am Aufprall sind zusätzliche EOS-, Benetzungs- und Kraftkopplungsnachweise notwendig. Keine automatische Übernahme allein aufgrund guter CP2-Tests. |

### Durchgeführt: `layered_ns.py` gegen natives C++20

Das unveränderte Python-Original (SHA-256
`8a17cb31a6bb7bbebd05b9b57f268ac5cc6688b5279ff96372ba75516670cb2d`)
läuft getrennt im Test. C++ benötigt beim Start kein Python. Für
16, 32 und 64 Zellen stimmen in dieser Umgebung **alle 784 verglichenen
Werte** numerisch exakt überein: Ort, Füllgrad, beide Druckflächenwerte,
Geschwindigkeit bei t=2, stationäres FV-Ergebnis und analytischer
Zellmittelwert. Die Prüftoleranz bleibt 2·10⁻¹³ statt einer plattformübergreifenden
Bitzusage. Die unabhängige analytische Lösung liefert stationäre relative
L²-Fehler 2,612 %, 0,6504 % und 0,1624 %. Die absichtlich falsche arithmetische
Grenzflächenviskosität liefert bei 64 Zellen 3,958 % und fällt somit trotz
ausgeglichener Impulsbilanz durch.

Der native Kontrollfall schließt außerdem die diskrete Energiebilanz:
ΔE = Antriebsarbeit − viskoser Verlust − Rückwärts-Euler-Dämpfung.
Der numerische Term ist separat berechnet (½ Σ mᵢ Δuᵢ²), **nicht**
als physikalischer Verlust umgebucht. Das größte Schrittresiduum
über die drei Kontrollgitter beträgt 1,04·10⁻²¹ in den Einheiten des
dimensionslosen Modells. Die Bilanz ist kein Nachweis für eine
bewegte freie Oberfläche. Der Referenzfall läuft unabhängig von der
noch fehlenden dreidimensionalen Aufprallkopplung.

```sh
cd cpp-aufprallkern
sh build.sh
(cd build && ./aufprall-lab --run layered-fv)
# Optionaler Paritätsnachweis, benötigt Python und NumPy:
python3 python-oracle/compare_layered.py build/aufprall-lab
```

Der endgültige Aufprall gilt erst mit den Passkriterien in §16 und §21
als abgenommen. Ein Port läuft erst dann als Produktionsmodul, wenn seine
Schnittstelle mit realen Kopplungsdaten und physikalischen Kontrollen
getestet ist. Eine bestandene Paritätsprüfung allein genügt nicht.

## 23. Krümmung aus dem Füllgrad: 3D-Tropfen ohne vorgegebenes κ

Für eine zusammenhängende Grenzfläche liefert das C++-Labor jetzt nicht
nur die Normale, sondern aus den Höhenstencils auch die vorzeichenbehaftete
Krümmung. Die Längen der Flüssigkeitssäulen ergeben die lokalen
Höhen (H). Erste und zweite zentrale Differenzen auf neun Spalten
einschließlich der gemischten Ableitung werden in die Krümmung des
Höhengraphen eingesetzt. Das Ergebnis in Zellkoordinaten wird auf dem
**isotropen** Gitter durch die Zellbreite geteilt. Getestet wurden beide
Orientierungen, der ebene Grenzfall κ=0 und Ablehnung von Krümmungsinformation
bei nicht vollständigem Stencil. Für ganze Spalten werden 7–13 Zellen
zugelassen; die vorhandene Normalen-Schnittstelle nutzt ohne explizite
Freigabe weiterhin maximal sieben.

Der Tropfentest beginnt mit diskreten Volumenanteilen einer Kugel;
die berechnete Krümmung geht als Kapillarquelle σκ∇ₕα in den vorhandenen
MAC-Druckschritt ein. **κ=2/R wird nur zur Fehlerauswertung verwendet.**
Flächen ohne direkt angrenzende auswertbare Höhenkurve erhalten eine
lokale, invers quadratisch gewichtete Fortsetzung aus Nachbarn in
höchstens zwei Zellabständen. Diese Fortsetzung ist nur für diese einzeln
stehende Grenzfläche geprüft. Ohne Nachweis derselben Grenzfläche ist
sie für mehrere Grenzflächen oder beim Tropfenabriss nicht freigegeben.
Eine ungedeckte aktive Fläche wird zurückgewiesen, nicht mit
analytischer Krümmung aufgefüllt.

Bei R = 0,20 m, Δt = 0,2 ms
und 48×48 Subzellen zur unabhängigen Initialisierung der Füllgrade:

| Zellen | Relativer RMS-Krümmungsfehler | Relativer Fehler im Drucksprung | Größte künstliche Flächengeschwindigkeit nach einem Schritt |
|---|---:|---:|---:|
| 48³ | 0,699 % | 0,139 % | 1,79·10⁻⁷ m/s |
| 56³ | 0,630 % | 0,0898 % | 2,55·10⁻⁷ m/s |
| 64³ | 0,509 % | 0,0734 % | 4,34·10⁻⁷ m/s |

Die berechneten Drucksprünge und mittleren Krümmungsfehler werden
kleiner, die maximale parasitäre Strömung bei konstantem Zeitschritt
**nicht**. Kein Konvergenz-PASS dafür. Der kontrollierte Gegenlauf mit
nur 10×10 Subzellen verliert sogar die Verbesserung des
Krümmungsfehlers; beide Initialisierungsqualitäten sind in den Nachweisen
erhalten. Sehr grobe Netze ließen im Entwicklungsversuch aktive Flächen
ohne einsatzfähiges Stencil stehen.

```sh
cd cpp-aufprallkern
sh build.sh
(cd build && ./aufprall-lab --run curvature)
```

**Noch ausstehend:** Mehrschritttest mit Grenzflächenadvektion und
Kapillar-Zeitschrittverfeinerung, physikalische Benetzungsrandbedingung
und bewegte Festkörperkopplung. Der Tropfen ist im Test einen
Kraft-/Druckschritt lang am eingefrorenen Füllgrad beobachtet, kein
zeitentwickelter Wassereintritt. Film- und Bilanzabnahme bleiben offen.

## 24. Zehn nächste Prüfetappen in einem Durchgang

**Abnahme bleibt offen.** Die Ergebnisse qualifizieren Prüffälle,
nicht das reale Aufschlagen. Insbesondere ist der neue dreidimensionale
Transport auf räumlich konstante gerichtete Geschwindigkeiten
beschränkt. Es gibt noch keinen frei gekoppelten Aufpralllauf.

| Nr. | Abgeschlossener Aspekt | Beleg / Grenze |
|---:|---|---|
| 1 | Python↔C++-Parität der periodischen VOF-Schicht | 16.384 Zell-/Schrittvergleiche, beide Richtungen. Füllgrad, Mischmasse und Wasser- beziehungsweise Massenfluss stimmen exakt überein; lokale Impulsabweichung ≤8,33·10⁻¹⁷ in normierten Einheiten. Beide Halbfüllereignisse bei Schritt 30. Separates ganzzahliges Sollprofil. |
| 2 | Geometrische Mehrschrittadvektion über drei Achsen | 24³ Zellen, schräge periodische Schicht, wechselnd positive/negative Komponenten, 12 bzw. 24 volle Schritte bei gleichem Endzeitpunkt. Füllgrad nach jedem gerichteten Sweep gegen analytischen Ebenenschnitt: maximal 2,78·10⁻¹⁶. Keine Korrektur des Zellfüllgrads durch Clipping. |
| 3 | Bilanz und Geschwindigkeitskonsistenz desselben Mehrschrittversuchs | Wasser und Luft getrennt, drei Impulskomponenten und kinetische Energie nach jedem Sweep geprüft. Maximaler absoluter Fehler über alle Komponenten: Phase 4,98·10⁻¹⁰, Impuls 1,67·10⁻¹⁰, kinetische Energie 7,57·10⁻¹¹ in den Einheiten des Testgitters. Größte lokale Geschwindigkeitsabweichung 2,78·10⁻¹⁶. Keine Aussage zu viskosem oder kapillarem Energietransfer im Aufprall. |
| 4 | Druckprojektion → Transportschnittstelle und Negativtest | Ein tatsächlich projizierter konstanter Fluss speist einen VOF-Schritt. Ein ebenfalls exakt divergenzfreies, aber räumlich variierendes Scherfeld wird ausdrücklich abgelehnt. Divergenzfreiheit allein rechtfertigt den eindimensional konstanten CFL-Adapter nicht. |
| 5 | Orientierung der statischen Benetzung | Geometrie der Sollwinkel 68° und 120° durch die Flüssigkeit, je drei Azimute. Kugelkappenvolumen unabhängig als Scheibenintegral bestätigt. Umgekehrte Wandnormale und unbestimmte Kontaktlinie werden erkannt. |
| 6 | Vorzeichen der Benetzungsenergie | Für beide Sollwinkel werden bei festem Kappenvolumen jeweils 170 Alternativen geprüft; Sollwinkel energetisch bevorzugt. Umgekehrtes Vorzeichen bevorzugt den Supplementwinkel. Das ist eine Kontrolle der Young-Energie, kein simuliertes Wandgleichgewicht. |
| 7 | Ballistische Eintrittszeit und Zustandswechsel | 8 Testgruppen: synthetischer Start in Ruhe mit 0,1508364 m Abstand der Kugelunterseite ergibt den Eintritt bei 0,1753912 s und 1,72 m/s abwärts, unabhängig von der getesteten Schrittaufteilung. Tangieren, bereits eingetauchter Start und Mehrfachmeldung getrennt. Keine Ableitung der realen Abwurfhöhe. |
| 8 | Synthetische Druck- und Schubtraktion an geschlossener Kugel | Uniformdruck ergibt null, linearer Druck ergibt −V∇p. Am feinsten Winkelgitter (128×256) Fehler 2,37·10⁻⁵ N und für räumlich variierende Schubspannung 9,64·10⁻⁷ N·m; jeweils zweite Ordnung. Gepaarte lineare und angulare Impulsresiduen null. Keine Kraft aus Aufprallfeldern und kein bewegter Festkörperrand. |
| 9 | Dekodierte Filmzeitachse | Prüfsummen beider Cornell-Dateien stimmen; beide dekodieren zu 5390 progressiven Bildern. Von Index 1020 bis 1176 liegen die dekodierten Präsentationszeiten beider Dateien exakt gleich; Schritte 33 366 oder 33 367 µs. Container-Zusammenfassungen und physikalische Kamerazeit sind nicht gleichzusetzen. |
| 10 | Bildzuordnung oben/seitlich in beiden Cornell-Ausgaben | Auf gemeinsames Grauraster normalisierte Ausschnitte in 4 Feldern, Vergleich bei Verschiebungen −6 bis +6 Bilder; in jedem Feld gewinnt Verschiebung null. Median der räumlichen Korrelation 0,99691–0,99905, Minimum >0,99395. Das prüft **Ausgabe gegen Ausgabe**, nicht vollständig Experiment gegen Simulation. |

**Zeitbasis bleibt HOLD:** Die referenzierte Publikation dokumentiert
synchronisierte Originalansichten und 800 Aufnahmebilder pro Sekunde,
aber keine Abbildung der dekodierten Cornell-Bildindizes auf die
Kamerabilder. Relevante visuelle Ereignisse bleiben deshalb zunächst
Intervalle in der kodierten Wiedergabezeit. Das Vorhandensein zweier
konsistenter Exportdateien löst diese Lücke nicht.

**Nächster physikalischer Engpass:** Ein räumlich variierendes
Geschwindigkeitsfeld über mehrere Schritte erfordert geometrischen
3D-Transport mit gemeinsamen konservativen Flüssen und gültiger
Donorpartition. Die Tests Nr. 2–4 belegen nicht, dass der
Kapillardruck- oder Aufpralllauf diesen Transport schon benutzen darf.
Danach kommen Benetzungsrandversuch am Feld, bewegte Kugel mit
rückgebuchten Kraft-/Drehimpulsen und die filmgestützte Validierung.

Die Module `transport3d projection-handoff wetting first-contact traction`
sind separat im C++-Launcher auswählbar. Der Test `sh vof-parity/run.sh`
verwendet Python nur als Originalreferenz, nicht im nativen Simulator.
Die Cornell-Dateien bleiben privat; veröffentlicht wird allenfalls der
Messcode und die numerische Auswertung ohne Originalbilder.

## 25. Die nächsten 20 Etappen: Nachweise und Sperren

| Nr. | Status | Nachweis bzw. verbleibende Arbeit |
|---:|---|---|
| 1 | NACHGEWIESEN | Räumlich variable, zeilenweise konstante Scherung mit wechselndem Vorzeichen. Zwei Gitter, zwei Schrittweiten, Verformung und Rückkehr exakt gegen Intervallüberlappung. |
| 2 | OPEN | Allgemeiner konservativer **geometrischer** 3D-Fluss für räumlich variierende MAC-Geschwindigkeiten fehlt. Zusätzlich gibt es jetzt einen konservativen, bewusst diffusen Upwind-Referenzlauf. |
| 3 | NACHGEWIESEN (Diagnose) | Donor-Überlappung 14.339 Kontrollen inkl. Eck- und Dreifachüberlappung. Bei Courant-Summe 0,5 können Teilvolumina doppelt zählen. Deterministische lokale Verteilung ist kein Ersatz für ein geometrisch korrektes Mehrflächenverfahren. |
| 4 | NACHGEWIESEN (Vergleichsfall) | Differentielle Rotation im nichthomogenen divergenzfreien Feld und Umkehr, unabhängige Charakteristiken. Auf 16³/32³ Rückkehr-L¹ ≈ 0,0178/0,0126. Nicht exakt reversibel; Zeitverfeinerung bei festem Gitter verbessert den diffusen Fehler nicht. |
| 5 | NACHGEWIESEN (Vergleichsfall) | Das ursprüngliche Python-Skript hat nur skalaren CFL. Neue unabhängige Integer-Python-Referenz für den Scherfall: exakt übereinstimmende Füllgrade in 10.240 exportierten C++-Zeilen, Impulsgeschwindigkeitsfehler höchstens 3,81·10⁻¹⁵ m/s. |
| 6 | TEILNACHWEIS | Wasser, Luft, Impuls und kinetische Energie gemeinsam im variablen Upwind-Fall geprüft; konstante materielle Geschwindigkeit bleibt erhalten. Der Geschwindigkeits-Tracer ist passiv, kein Nachweis dynamischer Impulskopplung am Aufprall. |
| 7 | OPEN | Zeitentwickelte Kapillar-/Viskositäts-/Druckkopplung noch nicht abgenommen; §23 prüft nur einen Kapillarschritt. |
| 8 | TEILNACHWEIS | Diskrete Kugelkappen auf drei Gittern: 67,9986° und 120,0043° auf 64er Auflösung. Der aus der Geometrie hergeleitete Drucksprung ist kein gelöster Gleichgewichtsdruck. Die fehlerhafte Füllung unter dem 120°-Überhang fügt 3,708 % Volumen hinzu und wird erkannt. |
| 9 | OPEN | Bewegte Kontaktlinie, Schlupf- und Benetzungsmodell und unabhängiger Benchmark fehlen. |
| 10 | TEILNACHWEIS | Drei synthetische Kugeltranslationen verändern reale partielle Zellbelegungen (131/114/80 Zellen); lokaler geometrischer Bilanzrest ≤1,39·10⁻¹⁷ m³. Unbekannte bzw. doppelte Flächeninhaber und lokale Korrekturen trotz scheinbar richtiger Globalsumme werden abgelehnt. Kein undurchlässiger gekoppelter Rand nachgewiesen. |
| 11 | OPEN | Traktionsintegration synthetischer Belastungen aus §24 vorhanden; Druck- und Schubfelder des Aufpralls fehlen. |
| 12 | TEILNACHWEIS | Geteilte Fluss-/Impulsbuchung im synthetischen bewegten Volumen; keine hydrodynamische Gegenkraft im gekoppelten Körperzustand. |
| 13 | TEILNACHWEIS | Separate Massen-, Impuls- und kinetische Energiereste des Verformungslaufs im Materialtracer geprüft; volle Energie inkl. Kapillararbeit, Viskosität und Körperpotential ist am Aufprall offen. |
| 14 | TEILNACHWEIS / PRÄFLUG | Native Profile B-I/B-II mit 68°/120°, U=1,72 ±0,10 m/s und D=57,2 mm, Maßzahlen und Mess-/Annahme-Trennung. Nicht belegte Becken-/Freigabe-/Zeitdaten sperren einen experimentell zugeordneten Produktionsstart. |
| 15 | TEILNACHWEIS | Checkpoint-Rücklesen am Scherfall: 16.384 Fließkommawerte nach Neustart bitgleich im Testsystem. Falsches Profil, gekürzte, manipulierte und angehängte Bytes abgewiesen. Keine Aufprall-Kleinläufe und keine produktive Checkpoint-Konfiguration. |
| 16 | OPEN | Keine qualifizierten B-I-/B-II-Aufprallfelder. |
| 17 | HOLD | In beiden Cornell-Dateien nur redaktionelle MPEG-Zeitcodes, keine offengelegte Rohaufnahmetaktung. Unabhängiger Schwerkraftfit ohne U-Anker lässt bei ±1 px sowohl 1,020 als auch 1,250 ms je Wiedergabebild zu. Kein positiver Unterrand und keine physikalische Zuordnung für den Kontakt-/Abrissvergleich. |
| 18 | TEILNACHWEIS | C++-Reprojektions- und Zeitvertrag gegen synthetische, unabhängig berechnete Kontrollpunkte getestet. Fehlender physikalischer Zeitbeleg wird abgelehnt. Keine reale Ausrichtung der Views. |
| 19 | OPEN | Ausschluss falscher und unvollständiger Filmnachweise als C++-Prüffälle implementiert; kein echtes gemessenes Real/Sim-Paar oder unabhängiges Abnahmeurteil. |
| 20 | OPEN | Dieser Forschungszwischenstand wird nach reproduzierten Kontrollen veröffentlicht; die DoD-Ausgabe mit beiden abgenommenen Filmen ist nicht erreicht. |

### Neue ausführbare Module und reproduzierbare Grenzen

`row-shear`, `deformation`, `donor-partition`, `wall-field`,
`solid-sweep`, `case-profile`, `restart-check`, `film-metrics`
und `film-admission` können einzeln im nativen Launcher gestartet werden.
Die Python-Referenz des Scherfalls erzeugt keine Solver-Daten; sie
testet exportierte Profile anhand ganzzahliger Intervalle:

```sh
cd cpp-aufprallkern
c++ -std=c++20 -O2 -DWATER_EXPORT_SHEAR shear-transport/test_row_shear.cpp -o /tmp/water-row-shear-reference
python3 shear-transport/verify_python_reference.py /tmp/water-row-shear-reference
```

Der Zeitbefund in `media-audit/stage17` verwendet ausschließlich
numerische Diagnose und eine C++-Auswertung. Das [MIT-Poster](https://web.mit.edu/ahtechet/www/posters/Techet_Truscott_APS2007a.pdf)
stützt D=57,2 mm, U=1,72 m/s und 120° für den nicht rotierenden
hydrophoben Fall, liefert aber keine Kamerazeit für dieses Bild. Die
explizit beschrifteten Zeiten gehören zu anderen, rotierenden oder
heterogen beschichteten Fällen und werden nicht übertragen.

**Konkreter nächster Engpass:** Multiaxialer geometrischer Transport
muss die pro Flächenpaar geteilten diskreten Trägervolumina einhalten und
die disjunkten Spenderteilräume korrekt zuordnen. Überlappungen zählen
nicht mehrfach; bloßes Greedy-Aufteilen von überlappenden Slabs
würde dagegen die vorgeschriebenen Flächenvolumina ändern. Der validierte
Upwind-Vergleichsfall misst die Fehler dieser Ersatzdiskretisierung, ist
aber keine geometrische Produktionslösung. Ruhender Wandtropfen und
bewegte Kugel sind separat zu qualifizieren, bevor reale Filme entstehen.

## 26. Beginn des 100er-Programms: zwei neue Transportkontrollen

Die [100 Meilensteine](Wassereintritt-100-Meilensteine.md) bauen auf der
20-Etappen-Matrix auf und ersetzen die Filmabnahme nicht. Hier sind
zwei neue Bausteine nachgewiesen:

1. **Ungesplittete räumlich konstante Verschiebung.** Jeder Quader wird
   gleichzeitig in x, y und z verschoben. Seine bis zu acht geometrisch
   disjunkten Teilquader gehen an die passenden Empfänger, einschließlich
   der Kanten- und Ecknachbarn. Wasser und Luft werden auf genau diesen
   Teilquadern getrennt integriert. Ankunftsvolumen und Spenderkapazität
   werden geprüft. Die überlappenden Abflussbänder der früheren
   Eckdiagnose werden nicht nacheinander willkürlich zugeteilt;
   die Empfängergeometrie legt die Teilräume direkt fest.
   Zwei periodische 24³-Versuche mit acht Hin- und acht Rückschritten
   je Richtung reproduzieren das analytische Profil einer schrägen
   Schicht mit maximal 1,12·10⁻¹⁶ Füllgradfehler. Auch bei einer Summe
   der Verschiebungsbeträge über einer Zellbreite bleibt die Zuordnung
   gültig, solange jede Komponente höchstens eine Zellbreite beträgt.
   Ein markierter Spender an der periodischen Ecke bestätigt alle
   acht Empfänger und die dazugehörigen Impulsanteile.
2. **Geteilter MAC-Volumenvertrag in SI.** Aus zeitgemittelter normaler
   Geschwindigkeit, jeweiligem Flächeninhalt und Schrittzeit entsteht
   je positive Zellfläche genau ein gerichteter Volumeneintrag.
   180 eindeutige Flächen auf einem anisotropen periodischen Gitter
   wurden geprüft. Eine absichtlich geänderte Innenfläche wird trotz
   weiterhin exakt ausgleichender globaler Summe anhand der lokalen
   Volumenbilanz abgelehnt.

Die nativen Module heißen `remap3d` und `mac-volume`. Der erste Test
ist ein geometrischer Referenzfall für **ein einziges konstantes
Verschiebungsfeld**. Er ist nicht an den räumlich variablen MAC-Vertrag
des zweiten Tests gekoppelt. Insbesondere beweist er nicht, dass
geometrische Volumenpfade auf einer beliebigen gekrümmten Trajektorie
die vorgegebenen MAC-Flächenintegrale reproduzieren. Dieser Abgleich
bleibt der nächste notwendige Schritt. Die gekoppelten Aufprälle und
die Filmabnahme sind weiterhin offen.
