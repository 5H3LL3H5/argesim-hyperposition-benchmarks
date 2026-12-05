# Blind Algorithm Specification: I_9
Source Chapter: book/canonical/band1/ch09_hybride_systeme.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Hybride Ereignisschleife mit Isolierung, Brent-Suche und Neustart]
\label{alg:I_9_hybrid}
\textbf{Eingabe:} Modi $\{\sigma\}$, Anfangsmodus $\sigma_0$, Startzustand $\statevec{x}_0$, Horizont $[t_0, \tend]$, Ereignistoleranz $\varepsilon_{\mathrm{ev}}$, Ereignislimit $M_{\max}$.
\begin{enumerate}
  \item Setze $t \leftarrow t_0$, $\statevec{x} \leftarrow \statevec{x}_0$, $\sigma \leftarrow \sigma_0$.
  \item \textbf{Solange} $t < \tend$:
  \begin{enumerate}
    \item Begrenze Integrationsschritt auf n\"achstes bekanntes Zeitereignis $\tau_{\mathrm{cal}}$ bzw.\ $\tend$.
    \item Integriere einen Schritt $[t_n, t_{n+1}]$ im Modus $\sigma$ mit dichter Ausgabe $\statevec{p}(s)$ ($s \in [0, 1]$).
    \item F\"ur jeden aktiven W\"achter $g_j$ in Modus $\sigma$: unterteile $[0, 1]$ an inneren Extrema (bzw.\ r\"ucke bei Start auf dem W\"achter ab), pr\"ufe auf gerichtetes Durchgangskriterium und bestimme ggf.\ die fr\"uheste Wurzel via \texttt{brentq}.
    \item \textbf{Falls kein Zustandsereignis:} \"ubernimm $(t_{n+1}, \statevec{x}_{n+1})$; bei Erreichen von $\tau_{\mathrm{cal}}$ schalte Zeitereignis.
    \item \textbf{Sonst (fr\"uhestes Ereignis $j_*$ bei $t_* \in (t_n, t_{n+1}]$):}
          Verwirf alle Zust\"ande jenseits $t_*$, werte $\statevec{x}^- = \statevec{p}((t_* - t_n)/\hstep)$ aus, berechne $\statevec{x}^+ = \statevec{R}_{j_*}(t_*, \statevec{x}^-)$ und Zielmodus $\sigma'$, protokolliere HyperTime-Eintrag $(t_*, k)$, setze $(t, \statevec{x}, \sigma) \leftarrow (t_*, \statevec{x}^+, \sigma')$ und verwerfe FSAL- bzw.\ BDF-Historie des alten Modus.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

