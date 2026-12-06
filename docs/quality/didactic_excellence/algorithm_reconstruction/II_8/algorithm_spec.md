# Blind Algorithm Specification: II_8
Source Chapter: book/canonical/band2/ch18_liqss_stiff_qss.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[\texttt{LIQSS}/\texttt{mLIQSS}-Ereignisupdate mit Paar-Erkennung]
\label{alg:II_8_mliqss}
\textbf{Eingabe:} Aktuelle Zust\"ande $\xpoly{}$, Meldungen $\qpoly{}$, lineare Koeffizienten $\mat{J}$, f\"allige Indizes $I$, Kopplungstoleranz $\mathrm{tol}_{\mathrm{cpl}}$.
\begin{enumerate}
  \item \textbf{Einzelkandidaten (\texttt{LIQSS}$p$):} Berechne f\"ur jedes $i \in I$ nach \defref{def:II_8_liqss} das Einzelpolynom $\qpoly{i}^{\mathrm{cand}}$ und setze $\Delta q_i = \qpoly{i}^{\mathrm{cand}} - \qpoly{i}$.
  \item \textbf{Paar-Pr\"ufung (\texttt{mLIQSS}, $O(N)$ pro Ereignis durch Zeilen-Caching):} F\"ur jedes $i \in I$ mit $\Delta q_i \neq \zero$ und bereits zwischengespeicherter Zeilenskala $S_i = \max(1, \normt{\mat{J}_{i,\cdot}}{\infty})$:
  \begin{enumerate}
    \item Suche Partner $j \notin \mathrm{paired}$ mit $\abs{J_{ij}} > \mathrm{tol}_{\mathrm{cpl}} S_i$, $\abs{J_{ji}} > \mathrm{tol}_{\mathrm{cpl}} S_j$ und signifikanter gegenseitiger Ableitungs\"anderung.
    \item L\"ose das $2p \times 2p$-System~\eqref{eq:II_8_mliqss_matching} mit $72$-stufiger Bisektion auf $H$ f\"ur zul\"assige Bandgrenzen und aktualisiere $(\qpoly{i}, \qpoly{j})$ gemeinsam.
  \end{enumerate}
  \item \textbf{Prognose:} Plane f\"ur alle aktualisierten Komponenten das Minimum aus Bandkontakt $\abs{\xpoly{k} - \qpoly{k}^-} = \dq_k$ und Richtungswechsel $\hat{d}_k(s) = 0$.
\end{enumerate}
\end{algorithmus}
```

