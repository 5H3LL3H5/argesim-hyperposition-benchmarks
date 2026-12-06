# Mathematical Prerequisites: III_3

## Prerequisite Block 1
```latex
\begin{satzbox}[Abtaststabilit\"at der linearen N\"aherung von C09]
\label{satz:III_3_c09_sampling}
Linearisiert man die Einer-Tank-Bilanz $A_t \dot{H} = u - c\sqrt{H}$ um einen station\"aren Arbeitspunkt $H_0 > 0$, so erf\"ullt die Abweichung $\delta H = H - H_0$ unter einer st\"uckweise konstanten Zero-Order-Hold-P-Regelung $\delta u_k = -K\,\delta H_k$ auf dem Abtastintervall $[t_k, t_k + T_{\text{ab}})$ die lineare ODE $\delta\dot{H} = -\alpha\,\delta H - (K/A_t)\delta H_k$ mit Abklingrate $\alpha = c / (2 A_t \sqrt{H_0}) > 0$. Exakte Integration \"uber ein Abtastintervall $T_{\text{ab}}$ ergibt mit dem dimensionslosen Verst\"arkungsverh\"altnis $\gamma = K / (A_t \alpha)$ die diskrete Abbildung
\begin{equation}
  \delta H_{k+1} = \Bigl[\mathrm{e}^{-\alpha T_{\text{ab}}} - \gamma\bigl(1 - \mathrm{e}^{-\alpha T_{\text{ab}}}\bigr)\Bigr]\delta H_k.
  \label{eq:III_3_c09_zoh}
\end{equation}
F\"ur asymptotische Stabilit\"at muss der diskrete Pol im Betrag unter~$1$ bleiben: F\"ur den Grenzfall der Verst\"arkung $\gamma = 2$ (also $K = 2 A_t \alpha$, sodass $\delta H$ um das Zweifache der offenen R\"uckstellrate gegengesteuert wird) lautet die untere Stabilit\"atsgrenze $\mathrm{e}^{-\alpha T_{\text{ab}}} - 2(1 - \mathrm{e}^{-\alpha T_{\text{ab}}}) > -1 \iff 3\,\mathrm{e}^{-\alpha T_{\text{ab}}} > 1$, also bei $\alpha = 0{,}05\,\text{s}^{-1}$:
\begin{equation}
  T_{\text{ab}} < \frac{\ln 3}{\alpha} = \frac{\ln 3}{0{,}05\,\text{s}^{-1}} \approx 21{,}97\,\text{s}.
  \label{eq:III_3_c09_bound}
\end{equation}
\end{satzbox}
```

