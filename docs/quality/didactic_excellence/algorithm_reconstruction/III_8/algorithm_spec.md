# Blind Algorithm Specification: III_8
Source Chapter: book/canonical/band3/ch30_neural_operators.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Einheitliche Operator-Trainings- und Kostenpipeline]
\label{alg:III_8_pipeline}
\textbf{Eingabe:} Datensatz $\{(\statevec{x}_i, \statevec{y}_i)\}$ mit Parameter- oder Seed-Schl\"usseln; Operatorfamilie $\mathcal{M}$; Epochenbudget; klassische Referenzzeit $t_{\mathrm{klass}}$.
\begin{enumerate}
  \item \textbf{Schl\"ussel- und Hash-Split:} Teile mittels \texttt{ParameterHoldoutSplit} in Training, Validierung und Test; pr\"ufe per SHA-256 (\texttt{array\_row\_hashes}), dass identische Eingangsproben nicht mehrfach \"uber Splits gestreut sind.
  \item \textbf{Modellaufbau und Parameterbuchf\"uhrung:} Z\"ahle \emph{reelle} skalare Parameter (komplexe Gewichte z\"ahlen doppelt: \texttt{count\_parameters}) sowie theoretische Vorw\"arts-FLOPs.
  \item \textbf{Validierungsgesteuerte Auswahl:} Trainiere mit deterministischem Seed und Adam; sichere ausschlie{\ss}lich den Zustand mit kleinstem Validierungs-MSE (kein Blick auf Test- oder OOD-Daten!).
  \item \textbf{Mehrskaliger Test und Amortisation:} Werte Testfehler ($13\times 13$), Aufl\"osungstransfer ($25\times 25$), OOD-Shift und warme Abfragezeit aus; berechne Break-Even~\eqref{eq:III_7_breakeven} \"uber \texttt{ComputeBudgetRecord}.
\end{enumerate}
\end{algorithmus}
```

