# Blind Algorithm Specification: II_2
Source Chapter: book/canonical/band2/ch12_ode_solver_adaptiv.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Adaptive eingebettete FSAL-Schrittschleife mit Dichter Ausgabe]
\label{alg:II_2_adaptive_fsal}
\textbf{Eingabe:} Problem $(\statevec{f}, \tzero, \statevec{y}_0, \tend)$, Butcher-Paar $(\mat{A}, \statevec{b}^{[p]}, \statevec{b}^{[\hat{p}]}, \statevec{c})$ der Fehlerordnung $q = \min(p, \hat{p}) + 1$ mit FSAL ($c_s = 1$), Toleranzen $(\atol, \rtol)$, Grenzen $(\hmin, \hmax, N_{\max})$, optionales $\hstep_0$ (Vorgabe $(\tend - \tzero)/100$).\\
\textbf{Ausgabe:} Akzeptierte St\"utzpunkte $(t_n, \statevec{y}_n)$, Hermite-Segmente $(t_n, \hstep_n, \statevec{y}_n, \statevec{y}_{n+1}, \statevec{f}_n, \statevec{f}_{n+1})$, Z\"ahler.
\begin{enumerate}
  \item Initialisiere $t \leftarrow \tzero$, $\statevec{y} \leftarrow \statevec{y}_0$, $\hstep_{\mathrm{raw}} \leftarrow \hstep_0$ falls angegeben, sonst $(\tend - \tzero)/100$; $\hstep \leftarrow \min(\max(\hstep_{\mathrm{raw}}, \hmin),\, \hmax,\, \tend - \tzero)$; $E_{\mathrm{alt}} \leftarrow 1$, $n_{\mathrm{acc}} \leftarrow 0$, $n_{\mathrm{rej}} \leftarrow 0$.
  \item Berechne Startsteigung $\statevec{k}_1 \leftarrow \statevec{f}(t, \statevec{y})$; $\mathrm{evals} \leftarrow 1$.
  \item Solange $t < \tend$:
  \begin{enumerate}
    \item Falls $n_{\mathrm{acc}} + n_{\mathrm{rej}} \ge N_{\max}$: Abbruch (\texttt{max\_steps}).
    \item $\hstep \leftarrow \min(\hstep,\, \hmax,\, \tend - t)$. Falls $(\hstep < \hmin \land \hstep < \tend - t)$ oder $t + \hstep = t$: Abbruch (\texttt{min\_step} bzw.\ Unterlauf).
    \item Berechne die Stufen $i = 2, \dots, s$ aus $\statevec{k}_1$: $\statevec{k}_i \leftarrow \statevec{f}(t + c_i \hstep,\, \statevec{y} + \hstep\sum_{j=1}^{i-1} a_{ij}\statevec{k}_j)$, $\mathrm{evals} \leftarrow \mathrm{evals} + (s-1)$.
    \item Bilde $\statevec{y}_{\mathrm{hi}} \leftarrow \statevec{y} + \hstep\sum_{i=1}^s b_i^{[p]}\statevec{k}_i$ und $\statevec{y}_{\mathrm{lo}} \leftarrow \statevec{y} + \hstep\sum_{i=1}^s b_i^{[\hat{p}]}\statevec{k}_i$ (mit Endlichkeitspr\"ufung).
    \item Berechne $E_n$ nach \glref{eq:II_2_rms} aus $\statevec{\delta} = \statevec{y}_{\mathrm{hi}} - \statevec{y}_{\mathrm{lo}}$.
    \item \textbf{Fall $E_n \le 1$ (Akzeptanz):}
      Speichere Segment $(t, \hstep, \statevec{y}, \statevec{y}_{\mathrm{hi}}, \statevec{k}_1, \statevec{k}_s)$; setze $t \leftarrow \min(\tend, t + \hstep)$, $\statevec{y} \leftarrow \statevec{y}_{\mathrm{hi}}$, $\statevec{k}_1 \leftarrow \statevec{k}_s$ (FSAL), $n_{\mathrm{acc}} \leftarrow n_{\mathrm{acc}} + 1$; passe $\hstep$ per I-Regler~\eqref{eq:II_2_i_regler} (Kernpaket) bzw.\ PI-Regler~\eqref{eq:II_2_pi_regler} (Lehrlabor) mit Exponent $1/q$ an und aktualisiere $E_{\mathrm{alt}} \leftarrow \max(E_n, 10^{-14})$.
    \item \textbf{Fall $E_n > 1$ (Ablehnung):}
      $n_{\mathrm{rej}} \leftarrow n_{\mathrm{rej}} + 1$; behalte $(t, \statevec{y}, \statevec{k}_1, E_{\mathrm{alt}})$ unver\"andert; setze $\hstep \leftarrow \max(\hmin,\, \hstep \cdot \max(0{,}2,\, \min(0{,}9,\, 0{,}9\,E_n^{-1/q})))$.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

