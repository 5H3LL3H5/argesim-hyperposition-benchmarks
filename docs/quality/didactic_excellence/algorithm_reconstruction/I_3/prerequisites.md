# Mathematical Prerequisites: I_3

## Prerequisite Block 1
```latex
\begin{definitionbox}[Maschinengenauigkeit und Rundungsmodell]
\label{def:I_3_macheps}
Der Abstand zwischen $1{,}0$ und der n\"achstgr\"o{\ss}eren in \texttt{binary64} darstellbaren Zahl hei{\ss}t \textbf{Maschinengenauigkeit} (Unit in the Last Place bei $1$):
\begin{equation}
  \macheps = 2^{-52} \approx 2{,}220446049 \cdot 10^{-16}.
  \label{eq:I_3_macheps}
\end{equation}
Bei Rundung zur n\"achsten Gleitkommazahl gilt f\"ur jede Grundrechenart $\circ \in \{+, -, \cdot, /\}$ auf nicht-\"uberlaufenden Operanden das Standard-Rundungsmodell
\begin{equation}
  \mathrm{fl}(a \circ b) = (a \circ b)(1 + \delta), \qquad \abs{\delta} \le u = \frac{\macheps}{2} = 2^{-53} \approx 1{,}11 \cdot 10^{-16},
  \label{eq:I_3_rundung}
\end{equation}
wobei $u$ die \textbf{Rundungseinheit} (\emph{unit roundoff}) bezeichnet.
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Kondition linearer Gleichungssysteme]
\label{satz:I_3_kondition}
F\"ur jede regul\"are Matrix $\mat{A} \in \R^{d\times d}$ und jede induzierte Matrixnorm $\norm{\cdot}$ gilt mit der \textbf{Konditionszahl} $\kappa(\mat{A}) = \norm{\mat{A}}\,\norm{\mat{A}\inv} \ge 1$ die relative Fehlerabsch\"atzung
\begin{equation}
  \frac{\norm{\statevec{x} - \widehat{\statevec{x}}}}{\norm{\statevec{x}}}
  \le \kappa(\mat{A})\,\frac{\norm{\res}}{\norm{\statevec{b}}}.
  \label{eq:I_3_kondition}
\end{equation}
\end{satzbox}
```

## Prerequisite Block 3
```latex
\begin{satzbox}[Taylor-Formel mit Integralrestglied zweiter und dritter Ordnung]
\label{satz:I_3_taylor}
Sei $y \in C^2([t, t+h])$ und $h > 0$. Dann gilt exakt
\begin{equation}
  y(t+h) = y(t) + h\,\tdot{y}(t) + \int_0^h (h - r)\,\tddot{y}(t+r)\dd r.
  \label{eq:I_3_taylor2}
\end{equation}
Gilt zus\"atzlich $y \in C^3([t, t+h])$, so folgt entsprechend
\begin{equation}
  y(t+h) = y(t) + h\,\tdot{y}(t) + \frac{h^2}{2}\,\tddot{y}(t) + \int_0^h \frac{(h - \xi)^2}{2}\,y^{(3)}(t+\xi)\dd\xi.
  \label{eq:I_3_taylor3}
\end{equation}
\end{satzbox}
```

