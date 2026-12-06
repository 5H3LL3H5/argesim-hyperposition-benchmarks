# Blind Algorithm Specification: III_1
Source Chapter: book/canonical/band3/ch23_methodik_vergleichsstudien.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Auswertung von Fehlerbudget, Pareto-Front und Dolan--Mor\'e-Profil]
\label{alg:III_1_evaluation}
\begin{enumerate}
  \item \textbf{Eingabe}: Kandidatenl\"aufe $\{(p, s, T_{p,s}, Q_{p,s}, E_{p,s})\}$ und Referenzdaten $\{(p, Q_p^\ast, E_p^\ast, \atol_p, \rtol_p)\}$.
  \item \textbf{F\"ur jedes Paar $(p,s)$}: Pr\"ufe Ereignisfolge $E_{p,s}$ gegen $E_p^\ast$. Falls ungleich: markiere \texttt{event\_mismatch}, setze $r_{p,s} = \infty$. Sonst berechne $S_{p,s} = \max_j \abs{Q_{p,s,j} - Q_{p,j}^\ast}/(\atol_{p,j} + \rtol_{p,j}\abs{Q_{p,j}^\ast})$. Markiere \texttt{pass} genau dann, wenn $S_{p,s} \le 1$ und $T_{p,s} \le T_{\max}$.
  \item \textbf{Bestzeiten}: F\"ur jedes Problem~$p$ bestimme $t_p^\ast = \min \{T_{p,s} : (p,s)\text{ hat Status \texttt{pass}}\}$ und setze $r_{p,s} = T_{p,s} / t_p^\ast$ f\"ur bestandene L\"aufe, sonst $r_{p,s} = \infty$.
  \item \textbf{Dolan--Mor\'e-Kurven}: Sortiere f\"ur jedes $s \in \mathcal{S}$ die endlichen Werte $r_{p,s}$ und berechne $\rho_s(\tau) = \frac{1}{\abs{\mathcal{P}}}\sum_{p \in \mathcal{P}} \mathbf{1}\{r_{p,s} \le \tau\}$.
  \item \textbf{Pareto-Filter}: Sortiere alle abgeschlossenen Paare $(T, S)$ lexikographisch aufsteigend ($T$ aufsteigend, bei gleichem $T$ sekund\"ar $S$ aufsteigend); behalte genau jene Punkte, deren $S$-Wert echt kleiner ist als das Minimum aller vorangehenden $S$-Werte (und f\"ur die \emph{zul\"assige} Pareto-Front zus\"atzlich $S \le 1$).
\end{enumerate}
\end{algorithmus}
```

