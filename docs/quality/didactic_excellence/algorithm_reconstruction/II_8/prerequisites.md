# Mathematical Prerequisites: II_8

## Prerequisite Block 1
```latex
\begin{definitionbox}[\texttt{LIQSS1}-Auswahlregel und Verallgemeinerung auf Ordnung $p$]
\label{def:II_8_liqss}
Zur Sch\"atzung des Richtungsverlaufs am gegen\"uberliegenden Bandrand $q_{\mathrm{fut}} = x_i(t) + \mathrm{dir}\,\dq_i$ (mit $d_0 = p!\,x_{i,p}$ als aktueller $p$-ter Ableitung von $x_i$ am Ereigniszeitpunkt und $\mathrm{dir} = \mathrm{sgn}(d_0)$) betrachtet \texttt{LIQSS}$p$ die \emph{stetige lokale Fortsetzung} $\tdot{y}_i(s) = a_{ii}\,y_i(s) + u_i(s)$ ab dem Startwert $y_i(0) = q_{\mathrm{fut}}$ bei eingefrorenem Eingangsanteil $u_i(s) = \sum_{k=0}^{p-1} u_{i,k} s^k$. (Bei w\"ortlich konstant gehaltenem $q_i(s) \equiv q_{\mathrm{fut}}$ w\"are $\tddot{x}_i = \sprime{u}_i$ ohne $a_{ii}^2$-Term; erst die stetige Fortsetzung $y_i$ erzeugt die implizite Pr\"adiktor-Kette $\tdot{y}_i(0) = a_{ii} q_{\mathrm{fut}} + u_{i,0}$, $\tddot{y}_i(0) = a_{ii}\tdot{y}_i(0) + u_{i,1} = a_{ii}^2 q_{\mathrm{fut}} + a_{ii} u_{i,0} + u_{i,1}$ und induktiv:)
\begin{equation}
  \hat{d}_{\mathrm{fut}} = y_i^{(p)}(0) = a_{ii}^p\,q_{\mathrm{fut}} + \sum_{m=1}^{p} a_{ii}^{m-1}\,(p - m)!\,u_{i,\,p-m}.
  \label{eq:II_8_dfut}
\end{equation}
Die Auswahlregel pr\"uft das Produkt $d_0 \cdot \hat{d}_{\mathrm{fut}}$:
\begin{enumerate}
  \item \textbf{Gleiches Vorzeichen ($d_0 \cdot \hat{d}_{\mathrm{fut}} > 0$ oder $\abs{a_{ii}} \le \varepsilon_{\mathrm{diag}}$):} F\"ur $p = 1$ mit eingefrorenem $u_i$ schlie{\ss}t dies ein lokales Gleichgewicht zwischen der bisherigen Meldung und $q_{\mathrm{fut}}$ monoton aus; f\"ur $p > 1$ bedeutet dies lediglich, dass die aktuelle Ableitung $d_0$ und der Fortsetzungspr\"adiktor $\hat{d}_{\mathrm{fut}}$ bei $q_{\mathrm{fut}}$ dasselbe Vorzeichen tragen. Es wird wie bei \texttt{QSS} der volle Randwert $q_{\mathrm{fut}}$ (zusammen mit den h\"oheren Koeffizienten $x_{i,1..p-1}$) gew\"ahlt.
  \item \textbf{Vorzeichenwechsel ($d_0 \cdot \hat{d}_{\mathrm{fut}} \le 0$):} F\"ur $p = 1$ bei eingefrorenem $u_i$ (und $a_{ii} < 0$) liegt das lokale Gleichgewicht $\qstate{i}^* = -u_{i,0}/a_{ii}$ zwischen alter Meldung und $q_{\mathrm{fut}}$ (und innerhalb $[x_i - \dq_i,\, x_i + \dq_i]$, sofern $\abs{q_{i,0} - x_i(t)} \le \dq_i$). F\"ur $p > 1$ vergleicht der Test hingegen $d_0$ (am alten Polynom $\qpoly{i}^{\mathrm{alt}}$) mit $\hat{d}_{\mathrm{fut}}$ (bei $q_{\mathrm{fut}}$): Er beweist dort weder eine physikalische Ruhelage von $x_i$ noch zwingend eine Nullstelle des Pr\"adiktors $q \mapsto \hat{d}(q)$ im Intervall (etwa liefert $p=2, a_{ii}=-1, u=0, x_0=2, \dq=0{,}5, q_{\mathrm{alt}}(s)=2{,}5+s$ zwar $d_0 = -1$ und $\hat{d}_{\mathrm{fut}} = +1{,}5$, doch besitzt $\hat{d}(q) = q$ keine Nullstelle auf $[1{,}5;\, 2{,}5]$). Vielmehr bestimmt \texttt{LIQSS}$p$ die Koeffizienten von $\qstate{i}(s) = \sum_{k=0}^{p-1} q_{i,k} s^k$ r\"uckw\"arts aus $a_{ii}\sum_{k=0}^{p-1} q_{i,k} s^k + \sum_{k=0}^{p-1} u_{i,k} s^k \equiv \sum_{k=0}^{p-2} (k+1) q_{i,k+1} s^k$ (sodass die $p$-te Ableitung der lokalen Fortsetzung verschwindet):
  \begin{equation}
    q_{i,\,p-1} = -\frac{u_{i,\,p-1}}{a_{ii}},
    \qquad
    q_{i,k} = \frac{(k+1)\,q_{i,k+1} - u_{i,k}}{a_{ii}} \quad (k = p-2, \dots, 0),
    \label{eq:II_8_liqss_poly}
  \end{equation}
  sofern die ausdr\"uckliche Bandpr\"ufung $\abs{q_{i,0} - x_i(t)} \le \dq_i$ erf\"ullt bleibt (andernfalls R\"uckfall auf $q_{\mathrm{fut}}$).
\end{enumerate}
F\"ur die Band\"uberwachung speichert \texttt{LIQSS} neben $\qstate{i}$ den verschobenen Referenzstart $\qstate{i}^- = [x_i(t), q_{i,1}, \dots, q_{i,p-1}]$ und plant als n\"achstes Ereignis das Minimum aus dem Banddurchtritt $\abs{x_i - q_i^-} = \dq_i$ und dem lokalen Richtungswechsel $\hat{d}(s) = 0$. Da $\abs{q_{i,0} - x_i(t)} \le \dq_i$ am Start des Segments gilt, betr\"agt der tats\"achliche Abstand zwischen Zustand und Meldung gem\"a{\ss} Dreiecksungleichung h\"ochstens $\abs{q_i(t) - x_i(t)} \le \abs{q_i(t) - q_i^-(t)} + \abs{q_i^-(t) - x_i(t)} \le 2\,\dq_i$ (bei $p=1$ mit unver\"anderten h\"oheren Termen $\abs{q_i - x_i} \le 2\dq_i$ bis zum Durchtritt von $q_i^-$).
\end{definitionbox}
```

