# Mathematical Prerequisites: III_4

## Prerequisite Block 1
```latex
\begin{satzbox}[Analytische Erhaltungs- und Referenzwerte von C19R]
\label{satz:III_4_c19r_invariants}
F\"ur verschwindenden Zerfall ($\lambda = 0$) gelten f\"ur die L\"osung \glref{eq:III_4_green} exakt:
\begin{enumerate}
  \item \textbf{Globale Massenerhaltung}: $\eta b \iint_{\R^2} c(x, y, t)\,\dd x\,\dd y = \dot{m}\, t$. F\"ur das Standardszenario nach $t = 10\,\text{d}$ mit $\dot{m} = 172\,800\,\text{mg/d}$ betr\"agt die Gesamtmasse im Aquifer exakt $1\,728\,000\,\text{mg}$.
  \item \textbf{Schwerpunktverschiebung und Querstreuung der Dauerquelle}: Bei kontinuierlicher Injektion~\eqref{eq:III_4_green} ist das Paket\-alter $a$ gleichverteilt auf $[0, t]$ mit $\mathbb{E}[X \mid a] = v_x a$ und $\mathrm{Var}(Y \mid a) = 2 D_y a$. Daher liegen bei $t = 10\,\text{d}$ ($v_x = 0{,}864\,\text{m/d}$, $D_y = 0{,}0432\,\text{m}^2/\text{d}$) der Massenschwerpunkt bei $\mathbb{E}[X] = \frac{1}{2} v_x t = 4{,}32\,\text{m}$ und die Querstreuung bei $\sigma_y = \sqrt{\mathrm{Var}(Y)} = \sqrt{D_y t} = \sqrt{0{,}432}\,\text{m} \approx 0{,}657\,\text{m}$ ($0{,}657267\,\text{m}$); die Werte $v_x t = 8{,}64\,\text{m}$ bzw.\ $\sqrt{2 D_y t} \approx 0{,}930\,\text{m}$ gelten f\"ur einen einzelnen Momentanpuls bei $t = 0$, nicht f\"ur eine fortlaufende Einspeisung.
  \item \textbf{Referenzpunkt $(5\,\text{m},\, 0\,\text{m})$}: Quadratur von \glref{eq:III_4_green} liefert f\"ur die Punktkonzentration exakt $c(5, 0, 10\,\text{d}) = 45\,021{,}6231\,\text{mg/m}^3$.
\end{enumerate}
\end{satzbox}
```

