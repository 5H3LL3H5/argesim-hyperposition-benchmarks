# Blind Algorithm Specification: II_10
Source Chapter: book/canonical/band2/ch20_pdes_synchronisation.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Konservative CMB-Schleife und Optimistischer Time-Warp-Kern]
\label{alg:II_10_pdes}
\textbf{Teil A (Konservatives CMB):}
\begin{enumerate}
  \item Pr\"ufe LP-Graph mittels Tarjan-SCC auf Null-Lookahead-Zyklen; lehne zyklische Null-Kanten ab.
  \item Solange Ereignisse verbleiben: F\"uhre auf jedem LP~$i$ alle Eing\"ange mit $t_{\mathrm{ev}} < \LBTS_i = \min_k C_{ki}$ chronologisch aus und versende Emissionen unter Pr\"ufung $t_{\mathrm{emit}} \ge t_{\mathrm{ev}} + \lookahead_{ij}$.
  \item Sende f\"ur jede Kante $(i, j)$ eine Nullnachricht mit $\EOT_{i\to j} = \min(\LBTS_i, t_{\mathrm{next},i}) + \lookahead_{ij}$, falls sie $C_{ij}$ erh\"oht.
\end{enumerate}
\textbf{Teil B (Optimistisches Time Warp):}
\begin{enumerate}
  \item Zustellung eingehender Nachrichten $m$ an LP~$i$: Bei Anti-Nachricht pr\"ufe Ausl\"oschung in \texttt{unprocessed} (Fall~1), Rollback + Ausl\"oschung in \texttt{processed} (Fall~2) oder Warten (Fall~3). Bei positiver Nachricht pr\"ufe wartende Anti-Nachricht, sonst Straggler-Check ($k_m < k_{\mathrm{last\_cp}}$) mit \texttt{rollback\_lp}.
  \item W\"ahle aktiven LP nach Scheduler-Politik, sichere Checkpoint vor Zustandstransition, f\"uhre fr\"uhestes Ereignis in \texttt{unprocessed} aus und lege Emissionen in \texttt{in\_transit}.
  \item Alle \texttt{gvt\_interval} Schritte berechne $\GVT$ gem\"a{\ss} \glref{eq:II_10_gvt}, best\"atige Ereignisse $< \GVT$ unwiderruflich und l\"osche alte Checkpoints.
\end{enumerate}
\end{algorithmus}
```

