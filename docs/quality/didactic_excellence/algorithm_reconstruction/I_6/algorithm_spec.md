# Blind Algorithm Specification: I_6
Source Chapter: book/canonical/band1/ch06_rk_adaptiv.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Adaptives eingebettetes RK-Verfahren mit PI-Regler und FSAL]
\label{alg:I_6_adaptive_rk}
\textbf{Eingabe:} RHS $\statevec{f}$, Zeitintervall $[t_0, \tend]$, Startwert $\statevec{y}_0$, Anfangsschritt $\hstep_0 > 0$, Tableau $(\statevec{c}, \mat{A}, \statevec{b}, \hat{\statevec{b}}, q)$, Toleranzen $(\atol, \rtol)$, Schrittgrenzen $(\hmin, \hmax)$, Schrittbudget $N_{\max}$.
\begin{enumerate}
  \item Initialisiere $t \leftarrow t_0$, $\statevec{y} \leftarrow \statevec{y}_0$, $n_{\mathrm{acc}} \leftarrow 0$, $n_{\mathrm{rej}} \leftarrow 0$, $E_{\mathrm{alt}} \leftarrow 1$, $\hstep \leftarrow \min(\hmax, \max(\hmin, \hstep_0))$, $\statevec{k}_1 \leftarrow \statevec{f}(t, \statevec{y})$.
  \item \textbf{Solange} $t < \tend$:
  \begin{enumerate}
    \item Pr\"ufe Schrittbudget $n_{\mathrm{acc}} + n_{\mathrm{rej}} < N_{\max}$; setze $\hstep \leftarrow \min(\hstep, \hmax, \tend - t)$.
    \item Pr\"ufe Zeitaufl\"osung: Ist $t + \hstep = t$ oder ($\hstep < \hmin$ und $\hstep < \tend - t$), brich mit Fehler ab.
    \item Berechne Stufen $\statevec{k}_2, \dots, \statevec{k}_s$ nach \glref{eq:I_6_rk_stages}, Endwert $\statevec{y}_{\mathrm{neu}}$ und Fehlersch\"atzer $\statevec{\delta}$ nach \glref{eq:I_6_delta}.
    \item Berechne skalierte Fehlernorm $E$ nach \glref{eq:I_6_rms}; pr\"ufe Endlichkeit.
    \item \textbf{Falls $E \le 1$ (Schritt akzeptiert):}
          Setze $t_{\mathrm{alt}} \leftarrow t$, $\statevec{y}_{\mathrm{alt}} \leftarrow \statevec{y}$, $t \leftarrow \min(\tend, t + \hstep)$, $\statevec{y} \leftarrow \statevec{y}_{\mathrm{neu}}$, $n_{\mathrm{acc}} \leftarrow n_{\mathrm{acc}} + 1$.
          Setze $\statevec{k}_{\mathrm{end}} \leftarrow \statevec{k}_s$ (falls FSAL) bzw.\ $\statevec{k}_{\mathrm{end}} \leftarrow \statevec{f}(t, \statevec{y})$ (falls nicht-FSAL), protokolliere $(t_{\mathrm{alt}}, \hstep, \statevec{y}_{\mathrm{alt}}, \statevec{y}, \statevec{k}_1, \statevec{k}_{\mathrm{end}})$ f\"ur dichte Ausgabe und \"ubernimm $\statevec{k}_1 \leftarrow \statevec{k}_{\mathrm{end}}$.
          Aktualisiere $\hstep$ nach PI-Regel~\eqref{eq:I_6_pi_controller} und $E_{\mathrm{alt}} \leftarrow \max(E, 10^{-14})$.
    \item \textbf{Sonst ($E > 1$, Schritt abgelehnt):}
          Erh\"ohe Ablehnungsz\"ahler $n_{\mathrm{rej}} \leftarrow n_{\mathrm{rej}} + 1$; belasse $t, \statevec{y}, \statevec{k}_1, E_{\mathrm{alt}}$ unver\"andert und verkleinere $\hstep \leftarrow \hstep \cdot \max(0{,}2,\, \min(0{,}9,\, 0{,}9\,E^{-1/q}))$.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

