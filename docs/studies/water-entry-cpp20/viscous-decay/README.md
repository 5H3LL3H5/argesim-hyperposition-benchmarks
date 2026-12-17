## Unabhängige Viskositätskontrolle für M26

Periodische Einphasen-Scherwelle ohne Grenzfläche, Kapillarspannung,
Druckarbeit, Advektion oder Körperkopplung. Der diskrete
Finite-Differenzen-Laplace-Operator wird im Fourier-Raum diagonalisiert;
die implizite Schrittfolge löst die lineare Diffusionsgleichung.
Vergleichswerte: analytische Kontinuumsamplitude und exakte
semidiskrete Amplitude. Mit diesen beiden Referenzen bleiben Raum- und
Zeitfehler unterscheidbar.

Die Energiebilanz pro Schritt führt zwei getrennte nichtnegative Terme:
ν Δt ∑((uⁿ⁺¹ⱼ−uⁿ⁺¹ⱼ₋₁)/Δx)² Δx als viskosen Verlust und
½ ∑(uⁿ⁺¹ⱼ−uⁿⱼ)² Δx als algebraischen Rückwärts-Euler-Verlust.
Einheiten in der Ausgabe: kinetische Energie je Dichte und
senkrechter Querschnittsfläche. Die Halbierung von Δt halbiert
den künstlichen Verlust näherungsweise. Kein Schluss auf physikalische
Dämpfung in der kapillaren Tropfenrechnung; dort dürfen numerische
Drift und parasitäre Strömung nicht als Viskosität bezeichnet werden.
