# Mathematical Prerequisites: I_8

## Prerequisite Block 1
```latex
\begin{definitionbox}[Konsistenter Anfangswert und Differentiationsindex]
\label{def:I_8_index}
Ein Tupel $(t_0, \statevec{y}_0, \tdot{\statevec{y}}_0)$ hei{\ss}t \emph{konsistenter Anfangszustand} der DAE~\eqref{eq:I_8_residual}, wenn es nicht nur $\statevec{F}(t_0, \statevec{y}_0, \tdot{\statevec{y}}_0) = \statevec{0}$ erf\"ullt, sondern auch alle durch Differentiation entlang einer L\"osung entstehenden versteckten Zwangsbedingungen. Der \emph{Differentiationsindex} $\nu \in \N_0$ einer DAE ist die kleinste Anzahl von Zeitableitungen der Gleichung $\statevec{F}(t, \statevec{y}, \tdot{\statevec{y}}) = \statevec{0}$, die ben\"otigt wird, um durch rein algebraische Umformung eine explizite gew\"ohnliche Differentialgleichung $\tdot{\statevec{y}} = \statevec{\Phi}(t, \statevec{y})$ f\"ur alle Komponenten von $\statevec{y}$ zu gewinnen \cite{hairer1996stiff}.
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[RATTLE-Verfahren f\"ur das kartesische Pendel]
\label{satz:I_8_rattle}
Ausgehend von einem konsistenten Zustand $(\statevec{q}_n, \statevec{v}_n)$ mit $\norm{\statevec{q}_n} = \ell$ und $\statevec{q}_n\transpose \statevec{v}_n = 0$ sowie der \"au{\ss}eren Beschleunigung $\statevec{a}(\statevec{q})$ f\"uhrt \texttt{RATTLE} in einem Schritt der L\"ange $\hstep$ folgende zwei gekoppelte Projektionen aus:
\begin{enumerate}
  \item \textbf{Erster Halbschritt und Ortsprojektion auf den Kreis:} Mit dem freien Verlet-Pr\"adiktor $\statevec{a}_* = \statevec{q}_n + \hstep\statevec{v}_n + \frac{\hstep^2}{2}\statevec{a}(\statevec{q}_n)$ und der alten Einheitsnormalen $\statevec{n} = \statevec{q}_n/\ell$ zerlegen wir $\statevec{a}_* = \statevec{b} + (\statevec{n}\transpose \statevec{a}_*)\statevec{n}$ in seinen Normalenanteil und seinen Queranteil $\statevec{b} = \statevec{a}_* - (\statevec{n}\transpose \statevec{a}_*)\statevec{n}$ ($\statevec{n}\transpose\statevec{b} = 0$). Die RATTLE-Ortsgleichung $\statevec{q}_{n+1} = \statevec{a}_* - \frac{\hstep^2}{2m}\lambda_{n+1/2}\statevec{q}_n = \statevec{b} + \alpha\statevec{n}$ (mit $\alpha := \statevec{n}\transpose\statevec{a}_* - \frac{\hstep^2\ell}{2m}\lambda_{n+1/2}$) verlangt $\norm{\statevec{q}_{n+1}}^2 = \statevec{b}\transpose\statevec{b} + \alpha^2 = \ell^2$. Solange $\ell^2 - \statevec{b}\transpose \statevec{b} > 0$, w\"ahlt der stetig an $\statevec{q}_n$ angeschlossene Zweig $\alpha = +\sqrt{\ell^2 - \statevec{b}\transpose\statevec{b}}$ (was $\lambda_{n+1/2}$ eindeutig festlegt):
  \begin{equation}
    \statevec{q}_{n+1} = \statevec{b} + \statevec{n}\sqrt{\ell^2 - \statevec{b}\transpose \statevec{b}}.
    \label{eq:I_8_rattle_q}
  \end{equation}
  \item \textbf{Zweiter Halbschritt und Tangentialprojektion der Geschwindigkeit:} Mit $\statevec{w} = \frac{\statevec{q}_{n+1} - \statevec{q}_n}{\hstep} + \frac{\hstep}{2}\statevec{a}(\statevec{q}_{n+1})$ liefert Multiplikation von $\statevec{v}_{n+1} = \statevec{w} - \frac{\hstep}{2m}\mu_{n+1}\statevec{q}_{n+1}$ mit $\statevec{q}_{n+1}\transpose$ aus $\statevec{q}_{n+1}\transpose\statevec{v}_{n+1} = 0$ direkt $\frac{\hstep}{2m}\mu_{n+1} = \frac{\statevec{q}_{n+1}\transpose \statevec{w}}{\statevec{q}_{n+1}\transpose \statevec{q}_{n+1}}$, und damit die orthogonale Projektion:
  \begin{equation}
    \statevec{v}_{n+1} = \statevec{w} - \frac{\statevec{q}_{n+1}\transpose \statevec{w}}{\statevec{q}_{n+1}\transpose \statevec{q}_{n+1}}\,\statevec{q}_{n+1}.
    \label{eq:I_8_rattle_v}
  \end{equation}
\end{enumerate}
Das Verfahren~\eqref{eq:I_8_rattle_q}--\eqref{eq:I_8_rattle_v} ist symplektisch auf der Zwangsbedingungen-Mannigfaltigkeit, zeitsymmetrisch ($\hstep \mapsto -\hstep$) und besitzt globale Konvergenzordnung~$2$ bei exakter Einhaltung von Position und Geschwindigkeit auf Maschinengenauigkeit.
\end{satzbox}
```

