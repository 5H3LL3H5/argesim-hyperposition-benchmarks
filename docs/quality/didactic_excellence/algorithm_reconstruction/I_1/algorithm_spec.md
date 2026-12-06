# Blind Algorithm Specification: I_1
Source Chapter: book/canonical/band1/ch01_motivation_modellierung.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[F\"unfstufiger Simulationsworkflow]
\label{alg:I_1_workflow}
\textbf{Eingabe:} Physikalisches System, Beobachtungsgr\"o{\ss}en (Observablen), Toleranzbudget $\mathrm{tol}$, Zeitintervall $[\tzero, \tend]$.\\
\textbf{Ausgabe:} Verifizierte und validierte Simulationsergebnisse samt Reproduzierbarkeitsprotokoll.
\begin{enumerate}
  \item \textbf{Modellformulierung und Skalierung:} Zustandsvektor $\statevec{y}$ festlegen, Erhaltungss\"atze und konstitutive Gesetze aufstellen, Einheiten konsistent machen und charakteristische Zeitskalen (z.\,B.\ $\tau$) bestimmen.
  \item \textbf{Problemklassifikation:} Nach \defref{def:I_1_klassen} pr\"ufen, ob eine nicht-steife ODE, eine steife ODE, eine DAE, ein hybrides System (Ereignisse) oder eine PDE vorliegt.
  \item \textbf{Diskretisierung und Solverwahl:} Passendes Verfahren (z.\,B.\ explizites RK, implizites ESDIRK/Radau, RATTLE, ereignisgesteuerter Solver) sowie Schrittweite oder Toleranzen $(\rtol, \atol)$ w\"ahlen.
  \item \textbf{Numerische Verifikation:}
    \begin{itemize}
      \item Konvergenzprobe durch Schrittweitenhalbierung (Verifikation der erwarteten Ordnung).
      \item Unabh\"angige Pr\"ufung von Erhaltungsgr\"o{\ss}en (Masse, Ladung, Energie) oder Vergleich mit einem zweiten, unabh\"angigen Verfahren.
    \end{itemize}
  \item \textbf{Validierung und Dokumentation:} Vergleich mit Messdaten oder physikalischen Grenz\-f\"allen; Parameter, Softwareversion, Seed und Datenpr\"ufsummen protokollieren.
\end{enumerate}
\end{algorithmus}
```

