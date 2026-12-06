# Blind Algorithm Specification: III_6
Source Chapter: book/canonical/band3/ch28_parallelisierungsstudien.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Systematische Diagnose paralleler Skalierungskurven]
\label{alg:III_6_diagnosis}
\begin{enumerate}
  \item \textbf{Umgebung fixieren}: Setze \texttt{OMP\_NUM\_THREADS=1}, \texttt{MKL\_NUM\_THREADS=1}, \texttt{OPENBLAS\_NUM\_THREADS=1}, damit Arbeiterprozesse nicht um versteckte Unter-Threads k\"ampfen.
  \item \textbf{Sequentielle Basis $T_1$ messen}: Miss denselben Codepfad exakt mit $p = 1$ (Median \"uber $\ge 5$ L\"aufe nach Warm-up).
  \item \textbf{Physische Kerne vs.~SMT trennen}: F\"uhre $p = 1, 2, \dots, p_{\text{phys}}$ und erst danach $p_{\text{SMT}}$ aus; werte $\Speedup(p)$, $\Efficiency(p)$ und $\karpflatt(p)$ nach \glref{eq:III_6_scaling_metrics} aus.
  \item \textbf{Bottleneck klassifizieren}: $\karpflatt(p) \gg 1$ signalisiert Lock-/GIL-Konflikt; wachsendes $\karpflatt(p) \in (0, 1)$ zeigt Kommunikations- oder Speicherbandbreiten-Wachstum; konstantes $\karpflatt$ beweist Amdahl-Limitierung.
  \item \textbf{Korrektheit pr\"ufen}: Vergleiche bei PDES/QSS stets eine deterministische Trace-Pr\"ufsumme gegen den $p=1$-Lauf.
\end{enumerate}
\end{algorithmus}
```

