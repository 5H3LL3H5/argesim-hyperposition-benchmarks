# Blind Algorithm Specification: III_12
Source Chapter: book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Das 7-Schritte-Verifikationsprotokoll f\"ur neue Simulationsprojekte]
\label{alg:III_12_protocol}
\begin{enumerate}
  \item \textbf{Auftrag und Budget fixieren:} Bevor ein Solver gew\"ahlt wird, lege Observablen, SI-Einheiten, unabh\"angige Referenz, Toleranzbudgets $\budget_j > 0$ und zul\"assige Ereignisfolgen schriftlich fest.
  \item \textbf{Gleichungsstruktur klassifizieren:} Pr\"ufe Differentialindex $\nu$ (DAE), Schaltw\"achter (Hybrid), Steifigkeitsratio $\kappa$ sowie r\"aumliche Operatoren und Erhaltungsgesetze (MOL/LBM).
  \item \textbf{Klassische Referenzl\"osung erstellen:} Starte mit dem passenden gepr\"uften Kernverfahren (\texttt{rk45}, \texttt{esdirk32}/\texttt{Radau}, \texttt{RATTLE}, \texttt{brentq}, \texttt{D2Q9} oder \texttt{QSS2/LIQSS}) und trenne Raum-, Zeit- und Ereignisfehler durch unabh\"angige Verfeinerung.
  \item \textbf{Leckagefrei reduzieren oder lernen (falls gerechtfertigt):} Berechne zuerst einen Break-Even-Check~\eqref{eq:III_7_breakeven}. Reduziere glatte PDEs per POD-Galerkin (\kapref{ch:III_10}) oder trainiere Neural Operators ausschlie{\ss}lich auf schl\"ussel- und zeitgetrennten Splits (\kapref{ch:III_7}--\kapref{ch:III_8}).
  \item \textbf{Unsicherheit und OOD absichern:} Kopple jedes Surrogat mit einer konformen Kalibrierung, Nebenbedingungsprojektion und einem harten R\"uckfall auf den klassischen Solver (\kapref{ch:III_9}).
  \item \textbf{Sch\"atzer und Regler pr\"ufen:} Verifiziere bei geregelten Anlagen PBH-Beobachtbarkeit, Joseph-Kalman-Kovarianz, St\"orkompensation (\texttt{OffsetFreeMPC}) und Ratenbeschr\"ankungen unter Fehlanpassung (\kapref{ch:III_11}).
  \item \textbf{Reproduzierbar archivieren:} Verkn\"upfe jedes Ergebnis in einem Traceability-Manifest mit Git-Commit, Seed, Konfigurationsdatei, Daten-SHA-256 und der gemessenen Plattformumgebung.
\end{enumerate}
\end{algorithmus}
```

