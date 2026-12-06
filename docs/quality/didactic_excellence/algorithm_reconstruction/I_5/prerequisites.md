# Mathematical Prerequisites: I_5

## Prerequisite Block 1
```latex
\begin{definitionbox}[Explizites $s$-stufiges Runge--Kutta-Verfahren]
\label{def:I_5_erk}
Ein $s$-stufiges explizites Runge--Kutta-Verfahren (ERK) mit Knoten $c_i$, Kopplungsmatrix $\mat{A} = (a_{ij})$ (streng untere Dreiecksform: $a_{ij} = 0$ f\"ur $j \ge i$) und Gewichten $b_i$ berechnet die Stufensteigungen $\statevec{k}_1, \dots, \statevec{k}_s$ nacheinander durch
\begin{equation}
  \statevec{k}_i = \statevec{f}\!\left(t_n + c_i \hstep,\; \statevec{y}_n + \hstep\sum_{j=1}^{i-1} a_{ij}\statevec{k}_j\right) \quad (i = 1, \dots, s),
  \qquad
  \statevec{y}_{n+1} = \statevec{y}_n + \hstep\sum_{i=1}^{s} b_i \statevec{k}_i.
  \label{eq:I_5_erk}
\end{equation}
Man setzt voraus, dass $\sum_{j=1}^{i-1} a_{ij} = c_i$ f\"ur alle $i$ gilt (Zeilensummenbedingung; insbesondere $c_1 = 0$).
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{definitionbox}[Lokaler Abschneidefehler, Konsistenz und globaler Fehler]
\label{def:I_5_fehler}
Sei $\statevec{y}(t)$ die exakte L\"osung von \glref{eq:I_5_awp}.
\begin{enumerate}
  \item Der \textbf{lokale Schrittfehler} (Abweichung nach einem Schritt ausgehend vom \emph{exakten} Zustand $\statevec{y}(t_n)$) ist
  \begin{equation}
    \statevec{\tau}_{n+1}(\hstep) = \statevec{y}(t_n + \hstep) - \bigl(\statevec{y}(t_n) + \hstep\,\statevec{\Phi}(t_n, \statevec{y}(t_n), \hstep)\bigr),
    \label{eq:I_5_lokaler_fehler}
  \end{equation}
  und $\statevec{d}_{n+1}(\hstep) = \statevec{\tau}_{n+1}(\hstep)/\hstep$ hei{\ss}t \textbf{normierter lokaler Abschneidefehler}.
  \item Das Einschrittverfahren hat \textbf{Konsistenzordnung $p \ge 1$}, falls f\"ur jede hinreichend glatte L\"osung eine Konstante $C > 0$ existiert, sodass f\"ur alle hinreichend kleinen $\hstep > 0$:
  \begin{equation}
    \norm{\statevec{\tau}_{n+1}(\hstep)} \le C\,\hstep^{p+1}
    \quad\Longleftrightarrow\quad
    \norm{\statevec{d}_{n+1}(\hstep)} \le C\,\hstep^p.
    \label{eq:I_5_konsistenzordnung}
  \end{equation}
  \item Der \textbf{globale Fehler} an der Stelle $t_n$ beim Startwert $\statevec{y}_0$ ist $\errvec_n = \statevec{y}(t_n) - \statevec{y}_n$.
\end{enumerate}
\end{definitionbox}
```

## Prerequisite Block 3
```latex
\begin{satzbox}[Konvergenz expliziter Einschrittverfahren]
\label{satz:I_5_konvergenz}
Das Einschrittverfahren \glref{eq:I_5_einschritt} besitze auf $[\tzero, \tend]$ die Konsistenzordnung $p \ge 1$ (\glref{eq:I_5_konsistenzordnung} mit Konstante $C$) und eine in $\statevec{y}$ Lipschitz-stetige Inkrementfunktion $\statevec{\Phi}$ mit Konstante $L_\Phi \ge 0$. Dann gilt f\"ur jede gleichm\"a{\ss}ige Schrittweite $\hstep = (\tend - \tzero)/N > 0$ und alle $n \in \{0, 1, \dots, N\}$ die globale Fehlerabsch\"atzung
\begin{equation}
  \norm{\errvec_n} = \norm{\statevec{y}(t_n) - \statevec{y}_n}
  \le
  \begin{cases}
    e^{L_\Phi (t_n - \tzero)}\norm{\errvec_0} + C\,\dfrac{e^{L_\Phi (t_n - \tzero)} - 1}{L_\Phi}\,\hstep^p, & \text{falls } L_\Phi > 0, \\[10pt]
    \norm{\errvec_0} + C(t_n - \tzero)\,\hstep^p, & \text{falls } L_\Phi = 0.
  \end{cases}
  \label{eq:I_5_konvergenz}
\end{equation}
Insbesondere konvergiert das Verfahren bei exaktem Start ($\errvec_0 = \zero$) mit globaler Konvergenzordnung $p$: $\max_{0 \le n \le N}\norm{\errvec_n} = \bigO(\hstep^p)$.
\end{satzbox}
```

