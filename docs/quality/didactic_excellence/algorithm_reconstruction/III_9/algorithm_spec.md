# Blind Algorithm Specification: III_9
Source Chapter: book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Fehlergesicherter Hybrid-Solver mit OOD-Monitor und UQ]
\label{alg:III_9_hybrid}
\textbf{Eingabe:} Trainiertes Basis- und Residualmodell $(\opG_{\mathrm{phys}}, \mathcal{R}_\theta)$, kalibriertes Konformquantil $\conformalq$, OOD-Schwellen $(\tau_1, \tau_2)$, Pr\"ufeingabe $\statevec{x}$, physikalisches Budget $b_{\mathrm{tol}}$.
\begin{enumerate}
  \item \textbf{OOD-Bewertung:} Berechne $\oodscore(\statevec{x})$ gem\"a{\ss}~\eqref{eq:III_9_ood_score} gegen Trainingsenergie und -spektrum; bestimme Mischgewicht $\blendalpha(\oodscore)$ nach~\eqref{eq:III_9_blend}.
  \item \textbf{Harter R\"uckfall:} Falls $\blendalpha = 0$, f\"uhre ausschlie{\ss}lich den verifizierten klassischen L\"oser $\opG_{\mathrm{fb}}(\statevec{x})$ aus und protokolliere das R\"uckfallereignis.
  \item \textbf{Hybride Auswertung und Projektion:} Berechne $\hat{\statevec{u}}_{\mathrm{hyb}} = \opG_{\mathrm{phys}}(\statevec{x}) + \gamma_{\mathrm{res}}\mathcal{R}_\theta(\statevec{x})$, projiziere bei Nebenbedingungen $\mat{A}\statevec{u}=\statevec{d}$ per~\eqref{eq:III_9_lagrange_proj} und pr\"ufe gegebenenfalls das Residuum bzw.\ das Konformintervall $\conformalq\hat{\sigma}$.
  \item \textbf{Budget-Entscheidung:} Verletzt der projizierte Vorschlag das Budget oder die Ereigniskonsistenz, verwirf ihn und setze im letzten gesicherten Zustand mit $\opG_{\mathrm{fb}}$ fort.
\end{enumerate}
\end{algorithmus}
```

