# Blind Algorithm Specification: II_1
Source Chapter: book/canonical/band2/ch11_softwarearchitektur.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Vertrags- und Invarianzpr\"ufung einer RHS-Schnittstelle]
\label{alg:II_1_rhs_guard}
\textbf{Eingabe:} Modellproblem $P = (\statevec{f}, \tzero, \statevec{y}_0, \tend)$ mit Dimension $d$, Pr\"ufpunkte $\{(t_m, \statevec{u}_m)\}_{m=1}^M$, Toleranz $\varepsilon_{\mathrm{rep}} = 0$ (bitgenau) bzw.\ Allokationsz\"ahler $A$.\\
\textbf{Ausgabe:} \texttt{PASS} oder diagnostischer Vertragsfehler.
\begin{enumerate}
  \item \textbf{Negativproben an der Grenze:} Teste $\statevec{y}_{\mathrm{NaN}} = (\mathrm{NaN}, \dots)$ und $\statevec{u}_{\mathrm{dim}} \in \R^{d+1}$; beide m\"ussen vor Aufruf von $\statevec{f}$ abgewiesen werden. Pr\"ufe zudem, dass eine falsche R\"uckgabedimension $\dim(\statevec{f}) \neq d$ oder nichtendliche Ableitung eine Ausnahme ausl\"ost.
  \item \textbf{Wertsemantik und \emph{const}-Invarianz:} F\"ur jeden Pr\"ufpunkt $(t_m, \statevec{u}_m)$:
  \begin{enumerate}
    \item Erstelle eine schreibgesch\"utzte Kopie $\statevec{u}_{\mathrm{ref}} \leftarrow \mathrm{copy}(\statevec{u}_m)$.
    \item Werte $\statevec{r}_1 \leftarrow \statevec{f}(t_m, \statevec{u}_m)$ unter aktivem Speicherw\"achter ($A \leftarrow 0$) aus; fordere $A = 0$ und $\statevec{u}_m = \statevec{u}_{\mathrm{ref}}$.
    \item Werte eine st\"orende Sequenz an fremden Punkten $(t', \statevec{v}')$ aus (simuliert verworfene Schritte und FD-Jacobi-St\"orungen).
    \item Werte erneut $\statevec{r}_2 \leftarrow \statevec{f}(t_m, \statevec{u}_m)$ aus und fordere $\normt{\statevec{r}_2 - \statevec{r}_1}{\infty} \le \varepsilon_{\mathrm{rep}}$.
  \end{enumerate}
  \item \textbf{Endwertbudget-Pr\"ufung:} Integriere die Referenzaufgabe $\tdot{y} = -2y$ mit $\hstep = 0{,}01$ und pr\"ufe das Taylor-Budget nach \bspref{bsp:II_1_vertrag}.
\end{enumerate}
\end{algorithmus}
```

