# Blind Algorithm Specification: II_4
Source Chapter: book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Konsistente Initialisierung und IDAS-Residualschritt]
\label{alg:II_4_dae_init}
\textbf{Eingabe:} Residuum $\statevec{F}(t, \statevec{x}, \tdot{\statevec{x}}, \statevec{z}) = \zero$, Startzeit $t_0$, vorgegebene differenzielle Werte $\statevec{x}_0$, Sch\"atzwerte $\statevec{w}^{(0)} = (\statevec{z}^{(0)}, \tdot{\statevec{x}}^{(0)})$, Toleranz $\varepsilon_{\mathrm{IC}}$, maximale Line-Search-Schritte $L_{\max}$.\\
\textbf{Ausgabe:} Konsistentes Starttupel $(t_0, \statevec{x}_0, \tdot{\statevec{x}}_0, \statevec{z}_0)$ oder Diagnosefehler.
\begin{enumerate}
  \item Setze $\statevec{w} \leftarrow \statevec{w}^{(0)}$.
  \item F\"ur $k = 0, 1, \dots, K_{\max}$:
  \begin{enumerate}
    \item Werte $\res \leftarrow \statevec{F}(t_0, \statevec{x}_0, \tdot{\statevec{x}}, \statevec{z})$ aus. Falls $\normt{\res}{\infty} \le \varepsilon_{\mathrm{IC}}$: pr\"ufe $\det(\partial\statevec{F}/\partial\statevec{w}) \neq 0$ und gib $(t_0, \statevec{x}_0, \statevec{w})$ zur\"uck.
    \item Berechne $\mat{J}_{\mathrm{aux}} \leftarrow \partial\statevec{F}/\partial\statevec{w}$ bei $(t_0, \statevec{x}_0, \statevec{w})$. Bei Singularit\"at: Abbruch (Faltstelle oder h\"oherer Index $> 1$ ohne Indexreduktion).
    \item L\"ose $\mat{J}_{\mathrm{aux}}\,\Delta\statevec{w} = -\res$.
    \item \textbf{Ged\"ampfte Line Search:} Setze $\sigma \leftarrow 1$; f\"ur $m = 0, \dots, L_{\max}$: pr\"ufe $\statevec{w}_{\mathrm{cand}} = \statevec{w} + \sigma\,\Delta\statevec{w}$; falls $\normt{\statevec{F}(t_0, \statevec{x}_0, \statevec{w}_{\mathrm{cand}})}{\infty} < (1 - 10^{-4}\sigma)\normt{\res}{\infty}$: akzeptiere $\statevec{w} \leftarrow \statevec{w}_{\mathrm{cand}}$ und beende Line Search; sonst $\sigma \leftarrow \sigma/2$.
    \item Falls keine D\"ampfung gen\"ugt: Abbruch (inkonsistente Vorgabe $\statevec{x}_0$).
  \end{enumerate}
  \item \textbf{Zeitschritt (BDF-$k$/IDAS):} Auf Gitter $t_{n+1} = t_n + \hstep$ bilde den Extrapolationspr\"adiktor $\statevec{x}^{(0)} = \statevec{x}^{\mathrm{pred}}$, $\statevec{z}^{(0)} = \statevec{z}^{\mathrm{pred}}$ und den BDF-Verlaufsterm $\statevec{\beta}_n = \sum_{j=1}^k (\alpha_j/\hstep)\statevec{x}_{n+1-j}$, sodass $\tdot{\statevec{x}} = \alpha\statevec{x} + \statevec{\beta}_n$ ($\alpha = \alpha_0/\hstep$). L\"ose $\statevec{F}(t_{n+1}, \statevec{x}, \alpha\statevec{x}+\statevec{\beta}_n, \statevec{z}) = \zero$ mittels vereinfachter Newton-Iteration~\eqref{eq:II_4_dae_newton_mat} ($\statevec{F}_{\statevec{y}} + \alpha\statevec{F}_{\tdot{\statevec{y}}}$) und pr\"ufe den mit $(\atol, \rtol)$ gewichteten RMS-Schrittfehler gegen~$1$.
\end{enumerate}
\end{algorithmus}
```

