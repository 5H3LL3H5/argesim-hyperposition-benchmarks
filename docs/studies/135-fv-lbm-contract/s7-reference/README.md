# ARGESIM S7: isolierter Referenzprototyp

Stand: 8. Dezember 2026. Bezug: PR #147, Merge
`d3f41d47feb2cb6cd0b1d53920234900520037eb`.

Dieses eigenständige Paket implementiert die in der Studie vorgeschlagenen
KIN-27-/OPT-Prüfungen und klassische lokale Rekonstruktionsverfahren. Es
enthält keinen CFD-Solver, kein Training, keine Netzwerkanfragen und keine
Git-Operationen. Es wurde außerhalb eines Repository-Arbeitsbaums erstellt.

## Einstieg

Die vollständigen Befunde und Grenzen stehen in `S7_ABNAHMEBERICHT.md`.

```bash
# In einer Umgebung mit den Versionen aus requirements.txt:
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python run_validation.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python compare_baselines.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python plot_results.py
sha256sum -c SHA256SUMS
```

Der letzte Befehl überprüft das ausgelieferte Paket. Nach erneutem Ausführen
ändern sich Laufzeiten in den Ergebnisdateien; deren ursprüngliche
Prüfsummen gelten dann erwartungsgemäß nicht mehr. Quellcode-Prüfsummen
bleiben davon unberührt. Es wird `unittest` verwendet, kein `pytest`.

Ausgeführt mit Python 3.12.16, NumPy 2.3.5 und SciPy 1.17.0; Matplotlib 3.10.8
ist nur für die Diagramme erforderlich. Alle Solverberechnungen verwenden
`numpy.float64`. Die exakte Gegenrechnung benötigt nur die Standardbibliothek.

## Dateien

| Datei/Ordner | Inhalt |
|---|---|
| `s7_reference.py` | Validierung, Nullräume, analytischer D2-Löser, gemeinsame QP-Projektion, Entropie-/Budget-/Trust-Region-Löser, unabhängige Ausgabekontrolle |
| `test_s7_reference.py` | 53 KIN-27-/OPT-Referenztests und Grenzfallregressionen |
| `audit/` | Unabhängige 13 exakte Tests, zwei Negativtests der Zertifizierung und Reviewberichte |
| `sources/` | Eingelesene Spezifikation, unveränderte vorhandene Tests, Issue-Snapshots und Provenienz |
| `run_validation.py` | Zusammengefasster Offline-Testlauf mit JSON- und Textprotokoll |
| `compare_baselines.py` | Deterministischer synthetischer Vergleich, getrennte zulässige Mengen, serielle lokale Zeitmessung |
| `plot_results.py` | PNG-/SVG-Diagramme aus den gemessenen Ergebnissen |
| `results/` | Rohdaten, Einzelergebnisse, Zusammenfassungen und Diagramme |

## API-Beispiel

```python
import numpy as np
from s7_reference import D27, reconstruct

f = np.ones(9, dtype=np.float64)
target = D27.B @ f + np.array([1., 1., 0., 0., 0., 0.])
r = reconstruct(D27, f, target)
assert r.is_optimal
np.testing.assert_allclose(r.amplitudes, [2/3, 2/3, 0, 0, 0, 1/3], atol=2e-14)
print(r.diagnostics['kkt'])
```

Für D2Q9 ist die Reihenfolge `(1,0), (1,1), (1,-1)`; das erste Element ist
die normal einlaufende Population, keine Ruhepopulation. Für D3Q27 gilt
`(1,y,z)` mit `y,z` lexikografisch in `(-1,0,1)`. Die Amplitudenreihenfolge
ist `yy, zz, yz, y^2 z, y z^2, y^2 z^2`. Alle anderen Populationen bleiben
außerhalb dieser lokalen Korrektur unverändert.

`baseline_control` entspricht S7.0. `target_stress_d2` behandelt physikalisch
skalierte totale zweite Momente einschließlich des festen übrigen Beitrags.
`entropy_minimum` minimiert das kinetische H auf derselben Momentenfaser.
`reconstruct` verarbeitet lineare Momentenabbildungen, positiv semidefinite
Metriken, Regularisierung, Entropiestrafe sowie optionale Entropie- und
euklidische Trust-Region-Bedingungen.

## Einheiten und Zielfunktion

Für die einlaufende Masse `S=sum(f)` arbeitet der Löser mit `p=f/S` und
`alpha=a/S`. Das vereinbarte dimensionslose Ziel lautet:

```text
(B(p + N alpha) - target/S)^T W (B(p + N alpha) - target/S)
    + entropy_weight H(p + N alpha | w)
    + regularization ||alpha||_2^2
```

`target` besitzt dieselben Dichte-/Gittereinheiten wie `B f`. `eps` und
`trust_radius` stehen in ursprünglichen Populationseinheiten; der
Trust-Radius verwendet die euklidische Norm der Populationskorrektur.
`entropy_budget` steht in den ursprünglichen Einheiten von `H(f|w)`.
Der Vergleich verwendet `W=I`, `mu=0.1` und gegebenenfalls `lambda=0.02`.
Die Zahl der Amplituden und ihre Normierung unterscheiden sich zwischen
D2Q9 und D3Q27; die beiden Stencils sind getrennte Versuchsgruppen.

Der physikalische D2-Wrapper minimiert ausdrücklich
`weight*(2*c^2*a-Delta)^2 + regularization*a^2`. Er transformiert neben dem
Ziel auch den Regularisierungsterm mit `c^4`. Unzulässige oder nicht in FP64
darstellbare Skalierungen werden zurückgewiesen.

## Statussemantik

| Status | Bedeutung |
|---|---|
| `BASELINE` | Ausgewiesene S7.0-Kontrolle; keine Optimalitätsbehauptung |
| `OPTIMAL` | Lokales Optimum innerhalb deklarierter numerischer Prüfgrenzen |
| `OPTIMAL_ROUNDOFF_RETREAT` | Winziger gemeinsamer Nullraum-Rückzug, danach erneut bestandene KKT-/Ausgabeprüfung |
| `EQUILIBRIUM` | Exakte Übereinstimmung mit einem ausdrücklich übergebenen akzeptierten Gleichgewicht; Policy setzt `a=0` |
| `SINGLETON` | Exakt degenerierte erste Momentenfaser, Nullmasse oder explizit verschwindender Trust-Radius |
| `ENTROPY_STATIONARY_BASELINE` | Nullbudget und numerisch stationäre Entropie-Basis; unverändert zurückgegeben, kein reguläres KKT- oder Optimizerfolgsprädikat |
| `FALLBACK` | Gültige klassische Basis unverändert; ungültiger Vorschlag, fehlendes Zertifikat oder numerisch nicht auflösbarer Fall |

`is_optimal` ist ausschließlich bei den beiden `OPTIMAL`-Statuswerten wahr.
Invalide klassische Populationen, inkompatible vereinbarte Normalflüsse und
widersprechende Druck-/Kraft-/Zeit-/Einheiten-/EOS-Konventionen lösen
`ContractError` aus. Sie lassen sich nicht durch eine Nullraumkorrektur
reparieren. Ohne übergebenen realen Normalfluss-/Konventionsvertrag gilt
das Ergebnis ausdrücklich nur als lokale Algebra; es nimmt keine FV-LBM-
Schnittstelle ab.

## FP64-Vertrag und Grenzen

- Erhaltungsprüfung an den tatsächlich ausgegebenen Populationen:
  maximal `128*ulp(sum(f))` pro unabhängiger Momentenkomponente.
- Populationsboden: tatsächlicher Vergleich `f_new >= eps`, ohne
  komponentenweises Clipping.
- Gemeinsamer Rückzug bei ausschließlich rundungsbedingter Verletzung:
  alle Amplituden werden mit demselben Faktor verkleinert; anschließend
  werden KKT, Entropie und Invarianten erneut geprüft.
- Numerische KKT-Toleranzen: primär `3e-12`, skalierte Stationarität und
  Komplementarität `2e-8`; aktive Kandidaten werden mit `2e-8` erkannt.
  Dualmultiplikatoren werden separat nichtnegativ rekonstruiert.
- Entropie: echte positive Logarithmen im finalen Zertifikat; die glatte
  Fortsetzung wird nur zur Kandidatenerzeugung verwendet. Bewegliche
  Nullpopulationen ohne gültige glatte Ableitung führen nicht zu einem
  falschen Entropiezertifikat.
- Die direkte stabile Entropiedifferenz berücksichtigt die tatsächlich
  vorhandene FP64-Massedrift. Die ausgewiesene Budgettoleranz enthält
  Rundungsanteile einschließlich des Beitrags mit `log(S)`.
- Verlorene positive Populationen oder Restabstände oberhalb eines Bodens
  bei der Normalisierung führen zu einem gekennzeichneten Rückfall.
- Exaktes Gleichgewicht wird über `accepted_equilibrium` ausdrücklich
  übergeben. Ohne diese Information kann der Prototyp kein allgemeines
  physikalisches Gleichgewicht erkennen. Nahe Zustände werden nicht
  stillschweigend als exakt gleich behandelt.

Die QP-Projektion zählt aktive Mengen auf; der Suchraum ist hier klein.
Die allgemeine nichtlineare Kandidatenerzeugung verwendet SLSQP mit
anschließender KKT-Nachverfeinerung und unabhängiger Prüfung. Das ist eine
prüfbare Referenzimplementierung, kein zeitoptimierter Produktionskern.
Ein fail-closed Rückfall bleibt ein gültiger Ausgang für schwierige Daten.

## Abnahmegrenzen

S7.0 bis S7.4 sind lokal umgesetzt; S7.5 wird durch eine Zielmoment-API
vorbereitet, ohne gelifteten Schätzer oder zusätzliche Information zu
behaupten. S7.6 wurde nicht ausgeführt. LIFT-01/02/03 und gekoppelte
Stabilitäts-/Konvergenztests gehören nicht zu diesem Paket.

Die vollständige klassische 2D-Abnahme in #119 bleibt erforderlich;
#120 bleibt für echte 3D-Referenzen und Film davon abhängig. Keine Ausgabe
dieses Pakets ersetzt diese Gates. Es wurden weder Repository-Inhalte,
Issues/Labels/Claims noch externe Nachrichten verändert.
