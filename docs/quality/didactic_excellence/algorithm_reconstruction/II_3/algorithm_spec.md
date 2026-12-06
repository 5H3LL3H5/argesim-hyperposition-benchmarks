# Blind Algorithm Specification: II_3
Source Chapter: book/canonical/band2/ch13_implizit_jacobi_linear.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Greedy-Graphf\"arbung f\"ur sp\"arliche Jacobimatrizen und Band-LU]
\label{alg:II_3_coloring_banded}
\textbf{Eingabe:} Besetzungsmuster $\mathcal{S} \subseteq \{1,\dots,d\}^2$ (oder untere/obere Bandbreite $p, q$), Auswertung $\statevec{f}_0 = \statevec{f}(t, \statevec{y})$, St\"orung $\delta_{\mathrm{FD}}$.\\
\textbf{Ausgabe:} Gef\"arbte Jacobi $\jac$ und Band-Faktoren $(\mat{L}, \mat{U})$.
\begin{enumerate}
  \item \textbf{Distanz-2-F\"arbung (\emph{Curtis--Powell--Reid}):} F\"ur jede Spalte $j = 1, \dots, d$: sammle alle Konfliktspalten $j' < j$, die mindestens eine gemeinsame Nichtnullzeile $i$ mit Spalte $j$ besitzen ($\exists i: (i,j)\in\mathcal{S} \land (i,j')\in\mathcal{S}$), und weise Spalte $j$ die kleinste Farbe $c_j \in \{1, 2, \dots\}$ zu, die von keiner dieser Konfliktspalten belegt ist.
  \item \textbf{Paralleles FD-Auswerten:} F\"ur jede Farbe $c = 1, \dots, C_{\max}$: setze Perturbationsvektor $v_j = \delta_{\mathrm{FD}}\max(1, \abs{y_j})$ f\"ur $c_j = c$ (sonst $0$), berechne $\Delta\statevec{f} = \statevec{f}(t, \statevec{y}+\statevec{v}) - \statevec{f}_0$ mit nur \emph{einem} RHS-Aufruf und lese f\"ur jedes $(i,j) \in \mathcal{S}$ mit $c_j = c$ direkt $J_{ij} = \Delta f_i / v_j$ aus.
  \item \textbf{Band-LU (falls $J_{ij} = 0$ f\"ur $i-j > p$ oder $j-i > q$):} Bilde $\mat{M} = \eye - \hstep\gamma\jac$. F\"ur Pivotspalte $k = 1,\dots,d-1$: eliminiere nur Zeilen $i = k+1,\dots,\min(d, k+p)$ (Faktor $\ell_{ik} = M_{ik}/M_{kk}$) und aktualisiere Spalten $j = k+1,\dots,\min(d, k+q+p)$ innerhalb des Bands ($\bigO(d\,p(p+q))$ Operationen; analog $\mat{L}\mat{L}\transpose$ bei SPD-Matrizen).
\end{enumerate}
\end{algorithmus}
```

## Algorithm Block 2
```latex
\begin{algorithmus}[Jacobian-free Newton-Krylov (rechts-vorkonditioniertes Arnoldi-GMRES)]
\label{alg:II_3_jfnk}
\textbf{Eingabe:} Linearer Operator $\mat{M}\statevec{v} = \statevec{v} - \hstep\gamma\,\jac\statevec{v}$ via FD-Produkt $\jac\statevec{v} \approx (\statevec{f}(\statevec{y}+\varepsilon\statevec{v}) - \statevec{f}(\statevec{y}))/\varepsilon$, Rechtsvorkonditionierer $\mat{P}\inv$, Residuum $\statevec{r}_0 = -\statevec{G}(\statevec{Y})$, Neustartdimension $m$.\\
\textbf{Ausgabe:} Newton-Korrektur $\Delta\statevec{Y}$ mit $\normt{\mat{M}\,\Delta\statevec{Y} - \statevec{r}_0}{2} \le \eta_k \normt{\statevec{r}_0}{2}$.
\begin{enumerate}
  \item Setze $\beta \leftarrow \normt{\statevec{r}_0}{2}$, $\statevec{v}_1 \leftarrow \statevec{r}_0/\beta$, Krylov-Basis $\mat{V}_1 = [\statevec{v}_1]$, $\statevec{g} \leftarrow (\beta, 0, \dots, 0)\transpose$.
  \item F\"ur $j = 1, \dots, m$:
  \begin{enumerate}
    \item Berechne $\statevec{z}_j \leftarrow \mat{P}\inv\statevec{v}_j$ und Matrix-freies Produkt $\statevec{w} \leftarrow \mat{M}\statevec{z}_j$ (1 RHS-Aufruf).
    \item Modifiziertes Gram--Schmidt: f\"ur $i = 1,\dots,j$: $h_{ij} \leftarrow \statevec{v}_i\transpose\statevec{w}$, $\statevec{w} \leftarrow \statevec{w} - h_{ij}\statevec{v}_i$.
    \item Setze $h_{j+1,j} \leftarrow \normt{\statevec{w}}{2}$; falls $h_{j+1,j} > 0$, $\statevec{v}_{j+1} \leftarrow \statevec{w}/h_{j+1,j}$.
    \item Wende akkumulierte Givens-Rotationen auf Spalte $j$ der Hessenberg-Matrix $\overline{\mat{H}}_j$ an und eliminiere $h_{j+1,j}$ durch neue Rotation $(c_j, s_j)$ auf $\overline{\mat{H}}_j$ und $\statevec{g}$; brich ab, sobald $\abs{g_{j+1}} \le \eta_k\beta$.
  \end{enumerate}
  \item L\"ose das obere Dreieckssystem $\mat{R}_j\,\statevec{y}_j = \statevec{g}_{1:j}$ und gib $\Delta\statevec{Y} = \mat{P}\inv\mat{V}_j\statevec{y}_j$ zur\"uck.
\end{enumerate}
\end{algorithmus}
```

## Algorithm Block 3
```latex
\begin{algorithmus}[ESDIRK-Stufenl\"oser mit vereinfachtem Newton und Schrittwiederholung]
\label{alg:II_3_esdirk}
\textbf{Eingabe:} Problem $(\statevec{f}, t_n, \statevec{y}_n, \hstep)$, optionale analytische Jacobi $\jac_{\mathrm{fn}}$ (sonst zentrale FD mit $\delta_{\mathrm{FD}}$), ESDIRK-Tableau $(\gamma, \mat{A}, \statevec{c})$, Toleranzen $(\atol, \rtol)$, Iterationslimit $K_{\max}$.\\
\textbf{Ausgabe:} Stufenendwert $\statevec{y}_{\mathrm{hi}}$, eingebetteter Sch\"atzer $\statevec{y}_{\mathrm{lo}}$, neue Endsteigung $\statevec{k}_s$ oder \texttt{RetryStep}.
\begin{enumerate}
  \item Berechne (oder reuse FSAL) $\statevec{k}_1 \leftarrow \statevec{f}(t_n, \statevec{y}_n)$.
  \item Ermittle $\jac$ bei $(t_n, \statevec{y}_n)$ analytisch oder per zentraler FD ($\delta_j = \delta_{\mathrm{FD}}\max(1, \abs{y_{n,j}})$).
  \item Bilde $\mat{M} = \eye - \hstep\gamma\,\jac$ und faktorisiere $\mat{P}\mat{M} = \mat{L}\mat{U}$; bei Singularit\"at melde \texttt{RetryStep} ($\hstep \leftarrow \hstep/2$).
  \item Setze Startsch\"atzung $\statevec{Y} \leftarrow \statevec{y}_n$. F\"ur jede implizite Stufe $i = 2, \dots, s$:
  \begin{enumerate}
    \item Bilde explizite Stufenbasis $\statevec{b}_{\mathrm{basis}} \leftarrow \statevec{y}_n + \hstep\sum_{j=1}^{i-1} a_{ij}\statevec{k}_j$ (Startsch\"atzung $\statevec{Y}$ bleibt die konvergierte Vorstufe $\statevec{Y}_{i-1}$!).
    \item Starte $\statevec{r} \leftarrow \statevec{f}(t_n + c_i\hstep, \statevec{Y})$.
    \item F\"ur $k = 1, \dots, K_{\max}$:
      \begin{itemize}
        \item Berechne Defekt $\statevec{d} \leftarrow \statevec{b}_{\mathrm{basis}} - \statevec{Y} + \hstep\gamma\,\statevec{r}$. Falls alle Komponenten von $\statevec{d}$ null sind (\texttt{not any(d)}): sofortige R\"uckgabe von $(\statevec{Y}, \statevec{r})$ ohne L\"osen von $\mat{M}$.
        \item L\"ose $\mat{L}\mat{U}\,\Delta\statevec{Y} = \mat{P}\statevec{d}$ und setze $\statevec{Y}_{\mathrm{neu}} \leftarrow \statevec{Y} + \Delta\statevec{Y}$ (Abbruch per \texttt{RetryStep} bei nichtendlichen Werten).
        \item Werte $\statevec{r} \leftarrow \statevec{f}(t_n + c_i\hstep, \statevec{Y}_{\mathrm{neu}})$ aus; pr\"ufe bez\"uglich $(\statevec{Y}, \statevec{Y}_{\mathrm{neu}})$ skaliert $\norm{\Delta\statevec{Y}}_{\mathrm{RMS}(\statevec{Y}, \statevec{Y}_{\mathrm{neu}})} \le 0{,}01$.
        \item Falls erf\"ullt: berechne neuen Defekt $\statevec{d}_{\mathrm{neu}} \leftarrow \statevec{b}_{\mathrm{basis}} - \statevec{Y}_{\mathrm{neu}} + \hstep\gamma\,\statevec{r}$ und pr\"ufe $\norm{\mat{M}\inv\statevec{d}_{\mathrm{neu}}}_{\mathrm{RMS}(\statevec{Y}, \statevec{Y}_{\mathrm{neu}})} \le 0{,}01$; bei Erfolg akzeptiere Stufe $(\statevec{Y}_{\mathrm{neu}}, \statevec{r})$.
        \item Sonst $\statevec{Y} \leftarrow \statevec{Y}_{\mathrm{neu}}$.
      \end{itemize}
    \item Falls $K_{\max}$ erreicht: melde \texttt{RetryStep} ($\hstep \leftarrow 0{,}5\hstep$ im \"au{\ss}eren $q=3$-Regler).
  \end{enumerate}
  \item Liefere $\statevec{y}_{\mathrm{hi}} = \statevec{Y}_s$, $\statevec{y}_{\mathrm{lo}} = \statevec{Y}_{s-1}$ (aus $c_{s-1}=c_s=1$) und FSAL-Steigung $\statevec{k}_s$.
\end{enumerate}
\end{algorithmus}
```

