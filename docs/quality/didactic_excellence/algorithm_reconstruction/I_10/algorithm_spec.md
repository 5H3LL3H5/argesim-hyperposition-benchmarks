# Blind Algorithm Specification: I_10
Source Chapter: book/canonical/band1/ch10_pde_mol_auswahl.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Systematische Verfahrensauswahl und MOL-L\"osungsablauf]
\label{alg:I_10_selection}
\textbf{Eingabe:} Physikalisches Modell (Bilanzgleichungen, Randbedingungen, Schaltbedingungen, Zielgr\"o{\ss}en und Toleranzbudget).
\begin{enumerate}
  \item \textbf{Strukturpr\"ufung:}
  \begin{enumerate}
    \item Gibt es r\"aumliche Ableitungen? Falls ja: w\"ahle MOL (FD/FV/FEM) gem\"a{\ss} Geometrie und Erhaltungsform (bzw.\ LBM bei komplexer Str\"omung) und pr\"ufe Randtyp (Dirichlet/Neumann/Robin/Einlass).
    \item Treten algebraische Bindungen auf? Bestimme den Differentiationsindex $\nu$: Bei $\nu = 1$ direkt DAE-Solver (\texttt{IDA}/\texttt{Radau}), bei $\nu \ge 2$ Indexreduktion oder symplektische Projektion (\texttt{RATTLE}).
    \item Treten Schaltereignisse oder St\"o{\ss}e auf? Definiere Modi, gerichtete W\"achter und Reset-Regeln inklusive Zeno-Abbruchkriterium.
  \end{enumerate}
  \item \textbf{Zeitskalen- und Stabilit\"atspr\"ufung:} Sch\"atze $\hstep_{\mathrm{Beob}}\cdot \abs{\lambda_{\max}}$ (bei MOL-Diffusion $\sim 4\alpha\hstep/\dx^2$). Falls $\gg 1$: w\"ahle L-stabiles implizites Verfahren (\texttt{ESDIRK32}, \texttt{Radau~IIA}, \texttt{BDF}); sonst explizites eingebettetes Paar (\texttt{DP5(4)}, \texttt{BS3(2)}).
  \item \textbf{Verifikation:} Trenne bei PDEs Raumfehler ($\dx$-Studie bei kleinem $\hstep$) und Zeitfehler ($\hstep$-Studie bei festem Gitter) und pr\"ufe Erhaltungsgr\"o{\ss}en (Masse, Energie, TVD).
\end{enumerate}
\end{algorithmus}
```

