# Blind Algorithm Specification: I_7
Source Chapter: book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Adaptives ESDIRK-Verfahren mit vereinfachtem Newton]
\label{alg:I_7_esdirk}
\textbf{Eingabe:} RHS $\statevec{f}$, optionale analytische Jacobi-Funktion $\jac$ (sonst zentrale Differenzen), Startwert $(t_0, \statevec{y}_0)$, Butcher-Tableau $(\statevec{c}, \mat{A}, \statevec{b}^{[3]}, \statevec{b}^{[2]})$ mit Diagonaleintrag $\gamma = a_{ii}$ ($i \ge 2$, hier~\eqref{eq:I_7_esdirk32_tableau}), Toleranzen $(\atol, \rtol)$, Newton-Limit $K_{\max}$.
\begin{enumerate}
  \item Initialisiere $\statevec{k}_1 \leftarrow \statevec{f}(t_0, \statevec{y}_0)$ (explizite Stufe~1, da $a_{11} = 0$).
  \item \textbf{F\"ur jeden Schrittversuch $(t, \statevec{y}, \hstep)$:}
  \begin{enumerate}
    \item Bilde (oder pr\"ufe) $\jac(t, \statevec{y})$ und faktorisiere die einzige $d\times d$-Matrix $\mat{M} = \eye - \hstep \gamma \jac$ per LU-Zerlegung mit Spaltenpivotierung; bei Singularit\"at verwerfe mit $\hstep \leftarrow \hstep/2$.
    \item \textbf{F\"ur jede implizite Stufe $i = 2, \dots, s$:}
          Berechne expliziten Vorrat $\statevec{b}_i = \statevec{y} + \hstep \sum_{j=1}^{i-1} a_{ij}\statevec{k}_j$ und Startsch\"atzung $\statevec{Y}_i^{(0)} = \statevec{Y}_{i-1}$ (mit $\statevec{Y}_1 = \statevec{y}$).
          Iteriere maximal $K_{\max}$ vereinfachte Newton-Schritte:
          $\statevec{r} = \statevec{b}_i - \statevec{Y}_i^{(k)} + \hstep\gamma \statevec{f}(t + c_i\hstep, \statevec{Y}_i^{(k)})$, l\"ose $\mat{M}\,\Delta\statevec{Y} = \statevec{r}$, pr\"ufe skalierte Korrektur und Nachresiduum; bei Nichtkonvergenz brich den Versuch ab und halbiere $\hstep$. Nach Konvergenz setze $\statevec{k}_i \leftarrow \statevec{f}(t + c_i\hstep, \statevec{Y}_i)$.
    \item Berechne Fehlerdifferenz $\statevec{\delta} = \statevec{Y}_s - \statevec{Y}_{s-1}$ (in~\eqref{eq:I_7_esdirk32_tableau} entspricht $\statevec{Y}_4$ Ordnung~$3$ mit $\statevec{b}^{[3]}$ und $\statevec{Y}_3$ der eingebetteten Stufe $\statevec{b}^{[2]}$ zweiter Ordnung); berechne RMS-Norm $E$.
    \item Bei $E \le 1$: akzeptiere $(t+\hstep, \statevec{Y}_s)$ mit FSAL $\statevec{k}_1 \leftarrow \statevec{k}_s$ und passe $\hstep$ an; sonst wiederhole am alten $(t, \statevec{y})$ mit kleinerem $\hstep$.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

