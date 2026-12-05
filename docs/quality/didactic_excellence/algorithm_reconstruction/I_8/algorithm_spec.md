# Blind Algorithm Specification: I_8
Source Chapter: book/canonical/band1/ch08_dae_zwangsbedingungen.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[RATTLE-Kreisintegrator f\"ur ein Pendel mit konsistenter Pr\"ufung]
\label{alg:I_8_rattle}
\textbf{Eingabe:} Anfangszustand $(\statevec{q}_0, \statevec{v}_0) \in \R^2 \times \R^2$, Stab\-l\"ange $\ell > 0$, Schwerkraft $g_0 \ge 0$, Zeithorizont $\tend$, Schrittweite $\hstep > 0$.
\begin{enumerate}
  \item Pr\"ufe Startkonsistenz: $\abs{\frac{1}{2}(\norm{\statevec{q}_0}^2 - \ell^2)}$ und $\abs{\statevec{q}_0\transpose \statevec{v}_0}$ innerhalb der Starttoleranz; setze $t \leftarrow 0$, $(\statevec{q}, \statevec{v}) \leftarrow (\statevec{q}_0, \statevec{v}_0)$.
  \item \textbf{Solange} $t < \tend$:
  \begin{enumerate}
    \item $\hstep_{\mathrm{akt}} \leftarrow \min(\hstep, \tend - t)$, Einheitsnormale $\statevec{n} \leftarrow \statevec{q} / \norm{\statevec{q}}$.
    \item Bilde freien Pr\"adiktor $\statevec{a}_* \leftarrow \statevec{q} + \hstep_{\mathrm{akt}}\statevec{v} + \frac{1}{2}\hstep_{\mathrm{akt}}^2 \statevec{a}$ und Queranteil $\statevec{b} \leftarrow \statevec{a}_* - (\statevec{n}\transpose \statevec{a}_*)\statevec{n}$.
    \item Pr\"ufe Diskriminante $\Delta = \ell^2 - \statevec{b}\transpose \statevec{b}$; falls $\Delta \le 0$, ist der lokale Wurzelast nicht eindeutig erreichbar $\implies$ brich mit Fehler ab (verkleinere $\hstep$).
    \item Setze $\statevec{q}_{\mathrm{neu}} \leftarrow \statevec{b} + \sqrt{\Delta}\,\statevec{n}$.
    \item Bilde $\statevec{w} \leftarrow (\statevec{q}_{\mathrm{neu}} - \statevec{q})/\hstep_{\mathrm{akt}} + \frac{1}{2}\hstep_{\mathrm{akt}}\statevec{a}$ und projiziere gem\"a{\ss} $\statevec{v}_{\mathrm{neu}} \leftarrow \statevec{w} - \frac{\statevec{q}_{\mathrm{neu}}\transpose \statevec{w}}{\statevec{q}_{\mathrm{neu}}\transpose \statevec{q}_{\mathrm{neu}}}\,\statevec{q}_{\mathrm{neu}}$.
    \item Aktualisiere $t \leftarrow \min(\tend, t + \hstep_{\mathrm{akt}})$, $\statevec{q} \leftarrow \statevec{q}_{\mathrm{neu}}$, $\statevec{v} \leftarrow \statevec{v}_{\mathrm{neu}}$.
  \end{enumerate}
\end{enumerate}
\end{algorithmus}
```

