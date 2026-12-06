# Mathematical Prerequisites: II_1

## Prerequisite Block 1
```latex
\begin{definitionbox}[Zustandsloser RHS-Vertrag (\emph{Pure Value Semantics})]
\label{def:II_1_stateless_rhs}
Eine Rechte-Seite-Funktion $\statevec{f} : [\tzero, \tend] \times \R^d \to \R^d$ erf\"ullt genau dann den \textbf{zustandslosen RHS-Vertrag}, wenn f\"ur je zwei Aufrufe mit identischen Argumenten $(t_1, \statevec{y}_1) = (t_2, \statevec{y}_2)$ --- unabh\"angig von Aufrufanzahl, Reihenfolge oder dazwischenliegenden verworfenen Schritten --- identische R\"uckgabewerte entstehen:
\begin{equation}
  (t_1, \statevec{y}_1) = (t_2, \statevec{y}_2)
  \quad\Longrightarrow\quad
  \statevec{f}(t_1, \statevec{y}_1) = \statevec{f}(t_2, \statevec{y}_2)
  \quad \text{und}\quad \statevec{y}_1 \text{ bleibt unver\"andert.}
  \label{eq:II_1_stateless}
\end{equation}
Insbesondere besitzt $\statevec{f}$ keinerlei versteckten ver\"anderlichen Innenzustand (weder globale Z\"ahler noch schritt\"ubergreifende Puffer) und ver\"andert den \"ubergebenen Eingangsvektor $\statevec{y}$ nicht am Ort (\emph{const-Invarianz}).
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Invarianz unter Schrittablehnung und Stufenwiederverwendung]
\label{satz:II_1_rejection_invariance}
Erf\"ullt ein Anfangswertproblem \glref{eq:II_1_stateless}, so beeinflusst ein abgelehnter Schrittversuch die nachfolgende akzeptierte Trajektorie nicht: Die Wiederholung ab $(t_n, \statevec{y}_n)$ mit verk\"urzter Schrittweite $\hstep' < \hstep$ liefert exakt dieselben Werte wie eine Integration ohne den Fehlversuch, und eine zwischengespeicherte FSAL-Endsteigung bleibt g\"ultig. Bricht dagegen $\statevec{f}$ die Bedingung~\eqref{eq:II_1_stateless}, h\"angt die L\"osung vom Pfad der Schrittversuche und der Auswertungsreihenfolge ab.
\end{satzbox}
```

