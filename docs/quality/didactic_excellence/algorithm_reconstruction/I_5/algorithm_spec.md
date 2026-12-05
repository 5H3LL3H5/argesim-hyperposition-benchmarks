# Blind Algorithm Specification: I_5
Source Chapter: book/canonical/band1/ch05_ode_explizit.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Generischer expliziter Runge--Kutta-Integrator]
\label{alg:I_5_erk}
\textbf{Eingabe:} $\statevec{f}(t,\statevec{y})$, $[\tzero, \tend]$, $\statevec{y}_0$, nominale Schrittweite $\hstep_{\mathrm{nom}} > 0$, Butcher-Tableau $(\mat{A}, \statevec{b}, \statevec{c})$ der Stufenzahl $s$, Maximalzahl Schritte $N_{\max}$.\\
\textbf{Ausgabe:} Zeitgitter $(t_n)$, Zustandsfolge $(\statevec{y}_n)$, Z\"ahler $(\mathrm{accepted\_steps}, \mathrm{rhs\_evals})$.
\begin{enumerate}
  \item Initialisiere $t \leftarrow \tzero$, $\statevec{y} \leftarrow \statevec{y}_0$, $n \leftarrow 0$, $\mathrm{evals} \leftarrow 0$.
  \item Solange $t < \tend$:
  \begin{enumerate}
    \item Falls $n \ge N_{\max}$: Fehler (\texttt{max\_steps} \"uberschritten).
    \item Klemme letzten Schritt exakt auf den Rand: $\hstep \leftarrow \min(\hstep_{\mathrm{nom}}, \tend - t)$.
    \item \textbf{Gleitkomma-Unterlaufschutz:} Falls $t + \hstep = t$ (Aufl\"osungsgrenze): Fehler ausl\"osen.
    \item F\"ur $i = 1, \dots, s$:
      $\statevec{u}_i \leftarrow \statevec{y} + \hstep \sum_{j=1}^{i-1} a_{ij}\statevec{k}_j$; \quad
      $\statevec{k}_i \leftarrow \statevec{f}(t + c_i \hstep, \statevec{u}_i)$; \quad $\mathrm{evals} \leftarrow \mathrm{evals} + 1$.
    \item $\statevec{y} \leftarrow \statevec{y} + \hstep \sum_{i=1}^s b_i \statevec{k}_i$; pr\"ufe Endlichkeit jeder Komponente.
    \item $t \leftarrow \min(\tend, t + \hstep)$; $n \leftarrow n + 1$; speichere $(t, \statevec{y})$.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

