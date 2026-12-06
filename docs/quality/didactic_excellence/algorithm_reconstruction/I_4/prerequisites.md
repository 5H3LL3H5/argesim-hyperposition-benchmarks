# Mathematical Prerequisites: I_4

## Prerequisite Block 1
```latex
\begin{satzbox}[\"Aquivalenz von Gleichung $r$-ter Ordnung und System erster Ordnung]
\label{satz:I_4_ordnungsreduktion}
Sei $q : I \to \R^m$ ($m \ge 1$) eine Funktion auf einem Intervall $I$ mit $\tzero \in I$, und sei die Differentialgleichung $r$-ter Ordnung ($r \ge 1$) explizit nach der h\"ochsten Ableitung aufgel\"ost:
\begin{equation}
  q^{(r)}(t) = G\bigl(t, q(t), \tdot{q}(t), \dots, q^{(r-1)}(t)\bigr),
  \qquad q^{(\ell)}(\tzero) = a_\ell \quad (0 \le \ell < r),
  \label{eq:I_4_hoehere_ord}
\end{equation}
mit stetigem $G$. Dann entsprechen die $C^r$-L\"osungen von \glref{eq:I_4_hoehere_ord} eineindeutig den $C^1$-L\"osungen des $r\cdot m$-dimensionalen Systems erster Ordnung
\begin{equation}
  \tdot{y}_j = y_{j+1} \quad (1 \le j < r), \qquad
  \tdot{y}_r = G(t, y_1, \dots, y_r), \qquad
  y_j(\tzero) = a_{j-1} \quad (1 \le j \le r).
  \label{eq:I_4_system_1_ord}
\end{equation}
\end{satzbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Satz von Picard--Lindel\"of und Gr\"onwall-Abh\"angigkeit]
\label{satz:I_4_picard}
Auf dem kompakten Zylinder $Q = [\tzero, \tzero + a] \times \overline{B}_b(\statevec{y}_0)$ mit $a, b > 0$ und $\overline{B}_b(\statevec{y}_0) = \{\statevec{y} \in \R^d : \norm{\statevec{y} - \statevec{y}_0} \le b\}$ sei $\statevec{f}$ stetig mit Schranke $M = \max_{(t,\statevec{y}) \in Q} \norm{\statevec{f}(t,\statevec{y})}$ und erf\"ulle eine \textbf{Lipschitz-Bedingung im Zustand}:
\begin{equation}
  \norm{\statevec{f}(t, \statevec{u}) - \statevec{f}(t, \statevec{v})} \le L\,\norm{\statevec{u} - \statevec{v}}
  \qquad \forall (t,\statevec{u}), (t,\statevec{v}) \in Q.
  \label{eq:I_4_lipschitz}
\end{equation}
W\"ahlt man $0 < h \le a$ so, dass $hM \le b$ und $\rho = hL < 1$ gelten, dann besitzt $\tdot{\statevec{y}} = \statevec{f}(t,\statevec{y})$, $\statevec{y}(\tzero) = \statevec{y}_0$ auf $I = [\tzero, \tzero + h]$ eine \textbf{eindeutige} L\"osung. F\"ur je zwei L\"osungen $\statevec{u}, \statevec{v}$ im Lipschitz-Bereich gilt zudem die Stabilit\"atsschranke von Gr\"onwall:
\begin{equation}
  \norm{\statevec{u}(t) - \statevec{v}(t)} \le \norm{\statevec{u}(\tzero) - \statevec{v}(\tzero)}\,e^{L(t - \tzero)}.
  \label{eq:I_4_groenwall}
\end{equation}
\end{satzbox}
```

