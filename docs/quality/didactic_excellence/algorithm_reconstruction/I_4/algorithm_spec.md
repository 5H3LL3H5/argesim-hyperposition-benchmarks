# Blind Algorithm Specification: I_4
Source Chapter: book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Zustandsreduktion und Gleichgewichtsanalyse]
\label{alg:I_4_zustandsraum}
\textbf{Eingabe:} Skalar- oder Vektorgleichung $q^{(r)} = G(t, q, \dots, q^{(r-1)})$, Sch\"atzwert $\statevec{y}_{\mathrm{guess}}$, St\"orung $h_{\mathrm{FD}} \approx 1{,}5\cdot 10^{-8}$.\\
\textbf{Ausgabe:} Zustands-RHS $\statevec{f}(t,\statevec{y})$, Gleichgewicht $\statevec{y}^\ast$, Jacobi-Matrix $\jac$ und Stabilit\"atstyp.
\begin{enumerate}
  \item \textbf{Ordnungsreduktion:} Ordne $\statevec{y} = (y_1,\dots,y_r)$ mit $y_j = q^{(j-1)}$ und liefere $\tdot{\statevec{y}} = (y_2,\dots,y_r, G(t, y_1,\dots,y_r))$.
  \item \textbf{Gleichgewichtssuche (autonomes $\statevec{f}$):} Suche $\statevec{f}(\statevec{y}^\ast) = \zero$ mittels ged\"ampftem Newton-Verfahren $\statevec{y}^{(k+1)} = \statevec{y}^{(k)} - \jac(\statevec{y}^{(k)})\inv \statevec{f}(\statevec{y}^{(k)})$ bis $\norm{\statevec{f}(\statevec{y}^{(k)})}_\infty \le \mathrm{tol}$.
  \item \textbf{Jacobi-Approximation:} Berechne Spalte $j$ durch zentrale Differenzen (unter Beachtung der Rundungsgrenze aus \kapref{ch:I_3}) oder analytisch:
  \[
    \jac_{:,j}(\statevec{y}^\ast) \approx \frac{\statevec{f}(\statevec{y}^\ast + h_{\mathrm{FD}}\statevec{e}_j) - \statevec{f}(\statevec{y}^\ast - h_{\mathrm{FD}}\statevec{e}_j)}{2h_{\mathrm{FD}}}.
  \]
  \item \textbf{Spektralklassifikation:} Bestimme Eigenwerte $\lambda_i$ von $\jac$ (f\"ur $d = 2$ direkt \"uber \glref{eq:I_4_spur_det}). Falls $\max_i \operatorname{Re}(\lambda_i) < 0$: asymptotisch stabil; falls $\exists i: \operatorname{Re}(\lambda_i) > 0$: instabil; falls $\max_i \operatorname{Re}(\lambda_i) = 0$: Grenzfall (nichtlinear pr\"ufen!).
\end{enumerate}
\end{algorithmus}
```

