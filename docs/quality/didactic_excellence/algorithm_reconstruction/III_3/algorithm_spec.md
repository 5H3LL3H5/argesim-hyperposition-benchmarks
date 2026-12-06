# Blind Algorithm Specification: III_3
Source Chapter: book/canonical/band3/ch25_argesim_hybride_des_systeme.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Deterministischer \texttt{HyperTime}-DES-Kern mit Tie-Break-Regel]
\label{alg:III_3_hypertime_des}
\begin{enumerate}
  \item \textbf{Warteschlange}: Verwalte eine Min-Heap-Queue mit Schl\"ussel $(t, m, \text{prio}, \text{seq}, \text{event})$.
  \item \textbf{Zeitfortschritt}: Entnimm das n\"achste Element $(t, m, \dots)$; falls $t > t_{\text{end}}$, beende den Lauf.
  \item \textbf{Zustands\"ubergang}: F\"uhre den diskreten Zustandswechsel aus; neue abgeleitete Ereignisse zum selben Zeitpunkt erhalten $(t, m + 1)$, neue physikalische Ereignisse nach Dauer $\Delta t > 0$ erhalten $(t + \Delta t, 0)$.
  \item \textbf{Konfliktaufl\"osung (z.~B.~C10)}: Konkurrieren mehrere Akteure am selben Tupel $(t, m)$, entscheidet die explizite Priorit\"atskennzahl \texttt{prio} (etwa rechter Nachbar vor linkem), niemals die Speicheradresse.
  \item \textbf{Hybride Kopplung (C09)}: Periodische Abtastereignisse $(k T_{\text{ab}}, 0)$ lesen den kontinuierlichen Integratorzustand exakt am Gitterpunkt aus und aktualisieren die konstante Stellgr\"o{\ss}e f\"ur das n\"achste Intervall.
\end{enumerate}
\end{algorithmus}
```

