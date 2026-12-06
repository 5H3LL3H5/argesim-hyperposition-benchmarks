# Blind Algorithm Specification: III_5
Source Chapter: book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[D2Q9-Kavit\"atsl\"oser mit gleitender Grob-Fein-Hankel-\"Uberblendung]
\label{alg:III_5_d2q9_hermite}
\begin{enumerate}
  \item \textbf{Initialisierung}: Setze auf Feingitter ($257^2$) und Grobgitter ($65^2$) jeweils Ruhedichte $\rho_0 = 1{,}0$, $\statevec{u} = \statevec{0}$, $f_i = w_i$, berechne $\tau_{\text{fein}}, \tau_{\text{grob}}$ nach \glref{eq:III_5_reynolds_scaling} f\"ur dieselbe Deckelgeschwindigkeit $U_0 = 0{,}1$ und lade die vortrainierte 24-Moden-Hankel-Korrektur.
  \item \textbf{Kollision, Str\"omen und Half-Way Bounce-Back}: F\"uhre bis $n \le K_2 = 65\,536$ den D2Q9-BGK-Schritt auf dem $257^2$-Netz (mit bewegtem Bounce-Back $-6 w_{\bar{i}} \rho_w c_{\bar{i},x} U_0$ am Norddeckel) und parallel die entsprechenden Zeitschritte auf dem $65^2$-Netz plus Hankel-Korrektur $\statevec{u}_{\text{Hankel}}$ aus; f\"ur $n > K_2$ l\"auft ausschlie{\ss}lich das $65^2$-Grobgitter weiter bis $87\,500$ Grobticks ($t^\ast = 136{,}71875$).
  \item \textbf{Hermite-Feld\"uberblendung}: F\"ur $n \in [K_1, K_2]$ berechne $w(s_n) = s_n^2(3 - 2 s_n)$ und mische $\statevec{u}(n) = (1 - w)\statevec{u}_{\text{fein}}(n) + w\,\statevec{u}_{\text{Hankel}}(n)$ gem\"a{\ss} \glref{eq:III_5_hermite_blend}.
  \item \textbf{Verifikationskontrolle}: Pr\"ufe sowohl das $255^2$-Innenfeld ($L_2 \le 1\,\%$, $L_\infty \le 0{,}01\,U_0$) als auch die Vier-Tick-Inkremente $\Delta_4 \statevec{u}$ und Mittellinien gegen Ghia~\cite{ghia1982cavity}.
\end{enumerate}
\end{algorithmus}
```

