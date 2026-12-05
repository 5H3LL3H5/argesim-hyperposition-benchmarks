# Mathematical Prerequisites: III_11

## Prerequisite Block 1
```latex
\begin{satzbox}[Station\"are Fehlerfreiheit von Offset-free MPC]
\label{satz:III_11_offset_free}
Sei $(\mat{A}_{\mathrm{aug}}, \mat{C}_{\mathrm{aug}})$ nach dem PBH-Kriterium beobachtbar (notwendig $n_d \le p_{\mathrm{obs}}$), sei der reale station\"are Anlagenversatz durch das St\"ormodell $(\mat{B}_d, \mat{C}_d)$ darstellbar, stimme $\mat{C}_{\mathrm{track}}$ mit der real geregelten Ausgangsgr\"o{\ss}e \"uberein und besitze das station\"are Zielsystem
\begin{equation}
  \begin{bmatrix} \eye_n - \mat{A} & -\mat{B} \\ \mat{C}_{\mathrm{track}} & \zero \end{bmatrix}
  \begin{bmatrix} \statevec{x}_{\mathrm{ss}} \\ \ctrlu_{\mathrm{ss}} \end{bmatrix}
  = \begin{bmatrix} \mat{B}_d \disthat_k \\ \statevec{y}_{\mathrm{ref}} - \mat{C}_d \disthat_k \end{bmatrix}
  \label{eq:III_11_target_calc}
\end{equation}
eine zul\"assige L\"osung mit $\ctrlu_{\mathrm{ss}} \in [\ctrlu_{\min}, \ctrlu_{\max}]$. Ist der geschlossene Regelkreis aus Kalman-Beobachter~\eqref{eq:III_11_augmented} und MPC~\eqref{eq:III_11_mpc_qp} um $(\statevec{x}_{\mathrm{ss}}, \ctrlu_{\mathrm{ss}}, \statevec{c}_{\mathrm{aff}} = \mat{B}_d\disthat_k)$ asymptotisch stabil, dann verschwindet im rauschfreien station\"aren Gleichgewicht der geregelten Ausgangsgr\"o{\ss}e jeder station\"are Versatz exakt: $\lim_{k\to\infty} \statevec{y}_{\mathrm{track}, k} = \statevec{y}_{\mathrm{ref}}$.
\end{satzbox}
```

