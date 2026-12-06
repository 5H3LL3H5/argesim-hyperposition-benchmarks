# Blind Algorithm Specification: III_2
Source Chapter: book/canonical/band3/ch24_argesim_klassische_systeme.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Ereigniskalender f\"ur die elastische/inelastische Kugelwiege C12]
\label{alg:III_2_c12}
\begin{enumerate}
  \item \textbf{Initialisierung}: Zustand $(x_1, \dots, x_n)$, Geschwindigkeiten $(v_1, \dots, v_n)$, Radius $r$, Restitution $e$, Endzeit $t_{\text{end}}$.
  \item \textbf{Kollisionszeiten berechnen}: F\"ur jedes benachbarte Paar $(i, i+1)$ mit Relativgeschwindigkeit $v_i - v_{i+1} > 0$ berechne $\Delta t_i = (x_{i+1} - x_i - 2r)/(v_i - v_{i+1})$; sonst $\Delta t_i = +\infty$.
  \item \textbf{Minimum ziehen}: Setze $\Delta t_{\min} = \min_i \Delta t_i$ und Sto{\ss}index $k = \arg\min_i \Delta t_i$. Falls $t + \Delta t_{\min} > t_{\text{end}}$, integriere frei bis $t_{\text{end}}$ und beende.
  \item \textbf{Freie Drift und Sto{\ss}gesetz}: R\"ucke alle Kugeln um $x_j \leftarrow x_j + v_j \Delta t_{\min}$ vor, setze $t \leftarrow t + \Delta t_{\min}$ und aktualisiere $(v_k, v_{k+1})$ gem\"a{\ss} \glref{eq:III_2_c12}.
  \item \textbf{Wiederholung}: Aktualisiere nur die betroffenen Nachbarpaare $(k-1, k)$, $(k, k+1)$, $(k+1, k+2)$ und kehre zu Schritt~3 zur\"uck.
\end{enumerate}
\end{algorithmus}
```

