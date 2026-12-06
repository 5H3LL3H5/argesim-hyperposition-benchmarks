# Blind Algorithm Specification: II_7
Source Chapter: book/canonical/band2/ch17_qss_hoeherer_ordnung.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Ereignisgesteuerter QSS$p$-Simulator mit Versionierung]
\label{alg:II_7_qss}
\textbf{Eingabe:} Autonome RHS $\statevec{f}(\statevec{q})$, Startwert $\statevec{y}_0$, Quanten $\dq_i$, Ordnung $p \in \{1..4\}$, Abh\"angigkeitsgraph $\mathcal{D}(i)$.
\begin{enumerate}
  \item \textbf{Bootstrap:} Setze $t \leftarrow \tzero$, $x_i[0] \leftarrow y_{0,i}$, bestimme anf\"angliche Taylor-Polynome $\xpoly{i}, \qpoly{i}$ (\glref{eq:II_7_state_taylor}), setze $\mathrm{ver}_i \leftarrow 0$ und plane f\"ur alle $i$ die fr\"uheste positive Wurzel von \glref{eq:II_7_root_eq} in den Ereigniskalender.
  \item \textbf{N\"achsten Beutel w\"ahlen:} Entnimm den fr\"uhesten g\"ultigen Zeitpunkt $t_*$ (\"uberspringe Eintr\"age mit $\mathrm{ver} \neq \mathrm{ver}_i$) und sammle alle gleichzeitig f\"alligen Indizes $I = \{i : t_i = t_* \land \mathrm{ver} = \mathrm{ver}_i\}$. Falls $t_* \ge \tend$, werte alle $\xpoly{i}$ bei $\tend - t$ aus und beende.
  \item \textbf{Phase 1 (Fortschreiben \& Ausgaben):} F\"ur alle beeinflussten Indizes $J = I \cup \bigcup_{i \in I}\mathcal{D}(i)$ verschiebe $\xpoly{j}, \qpoly{j}$ per \glref{eq:II_7_shift} um $t_* - t$. Setze $t \leftarrow t_*$ und f\"ur jedes $i \in I$ aktualisiere $\qpoly{i} \leftarrow \xpoly{i}[0:p-1]$ (bei relativen Quanten passe $\dq_i$ nach \glref{eq:II_7_rel_quantum} an).
  \item \textbf{Phase 2 (Neuplanung):} Berechne die neuen lokalen Taylor-Koeffizienten der rechten Seite f\"ur alle $j \in J$, aktualisiere $\xpoly{j}$, erh\"ohe $\mathrm{ver}_j \leftarrow \mathrm{ver}_j + 1$ und trage die neue Wurzel von \glref{eq:II_7_root_eq} (falls $<\infty$) mit $\mathrm{ver}_j$ ein. Gehe zu Schritt~2.
\end{enumerate}
\end{algorithmus}
```

