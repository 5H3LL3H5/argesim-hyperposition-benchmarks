# Blind Algorithm Specification: III_11
Source Chapter: book/canonical/band3/ch33_mpc_kranregelung_c13.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[Offset-free MPC mit Surrogat-Residuenw\"achter]
\label{alg:III_11_mpc}
\textbf{Eingabe:} Diskrete Matrizen $(\mat{A}, \mat{B}, \mat{B}_d, \mat{C}_{\mathrm{obs}}, \mat{C}_{\mathrm{track}})$, Schranken $(\ctrlu_{\min}, \ctrlu_{\max}, \Delta\ctrlu_{\min}, \Delta\ctrlu_{\max})$, optionales Surrogat mit Schwelle $\tau_{\mathrm{MPC}}$.
\begin{enumerate}
  \item \textbf{Erweiterte Beobachter-Aktualisierung:} Pr\"adiziere und korrigiere $\hat{\statevec{x}}_{\mathrm{aug}, k} = (\hat{\statevec{x}}_k\transpose, \disthat_k\transpose)\transpose$ per Joseph-Kalman-Filter~\eqref{eq:III_11_augmented}; im Surrogatmodus l\"auft \texttt{observe\_only(y\_meas, u\_applied)} auf dem tats\"achlichen Stellwert mit.
  \item \textbf{Residuenw\"achter (falls Surrogat aktiv):} Pr\"ufe $e_{\mathrm{surr}, k} = \normt{\hat{\statevec{x}}_k - \hat{\statevec{x}}_{k|k-1}^{\mathrm{surr}}}{2}$; bei $e_{\mathrm{surr}, k} > \tau_{\mathrm{MPC}}$ aktiviere sto{\ss}frei den physikalischen Offset-free MPC.
  \item \textbf{Zielwertberechnung:} L\"ose~\eqref{eq:III_11_target_calc} (per semi-glattem Newton-Verfahren mit Armijo-Suche bei aktiven Eingangs- oder Ausgangsschranken inkl.\ $\mat{C}_d\disthat_k$) f\"ur $(\statevec{x}_{\mathrm{ss}}, \ctrlu_{\mathrm{ss}})$.
  \item \textbf{QP-L\"osung:} L\"ose das kondensierte QP~\eqref{eq:III_11_condensed_qp} mit SDA-DARE-Endgewicht $\pterm$, FISTA und ab der ungeklemmten Iterierten initialisierter Dykstra-Projektion; gib $\ctrlu_k = \ctrlu_0^\ast$ auf die Anlage aus.
\end{enumerate}
\end{algorithmus}
```

