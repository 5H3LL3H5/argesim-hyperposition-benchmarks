# Mathematical Prerequisites: III_7

## Prerequisite Block 1
```latex
\begin{definitionbox}[ARX($n_a, n_b$)-Modell und C18-Transferfunktion]
\label{def:III_7_arx}
Ein lineares zeitdiskretes \emph{ARX-Modell} der Ordnungen $(n_a, n_b)$ verkn\"upft den aktuellen Ausgang $y_n$ linear mit $n_a$ vergangenen Ausg\"angen und $n_b$ gegenw\"artigen bzw.\ vergangenen Eing\"angen:
\begin{equation}
  y_n = \sum_{i=1}^{n_a} a_i\, y_{n-i} + \sum_{j=0}^{n_b-1} b_j\, u_{n-j} + e_n
  = \regress_n\transpose \paramvec + e_n,
  \label{eq:III_7_arx}
\end{equation}
mit dem Regressionsvektor $\regress_n = (y_{n-1}, \dots, y_{n-n_a}, u_n, \dots, u_{n-n_b+1})\transpose \in \R^{n_a+n_b}$, dem Parametervektor $\paramvec = (a_1, \dots, a_{n_a}, b_0, \dots, b_{n_b-1})\transpose$ und dem Modellresiduum $e_n$. Speziell f\"ur C18 gilt das Modell zweiter Ordnung ($n_a = 2, n_b = 2$):
\begin{equation}
  \hat{y}_n = a_1 \hat{y}_{n-1} + a_2 \hat{y}_{n-2} + b_0 u_n + b_1 u_{n-1},
  \label{eq:III_7_c18_arx}
\end{equation}
was im $z$-Bereich der rationalen \"Ubertragungsfunktion $G(z) = \frac{b_0 + b_1 z^{-1}}{1 - a_1 z^{-1} - a_2 z^{-2}}$ entspricht \cite{ljung1999system,belic2002c18}.
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Ein-Schritt-T\"auschung vs.\ freie Simulation (Rollout-Stabilit\"at)]
\label{satz:III_7_rollout}
Sei $y_n = g(y_{n-1}, u_n)$ ein dynamisches System und $\hat{g}_\theta$ ein mit Ein-Schritt-Paaren (\emph{Teacher Forcing}) trainiertes Modell mit gleichm\"a{\ss}igem lokalen Approximationsfehler $\abs{\hat{g}_\theta(y, u) - g(y, u)} \le \delta$ und Lipschitz-Konstante $L_{\mathrm{r}} = \sup_y \abs{\partial \hat{g}_\theta / \partial y}$. Im freien geschlossenen Rollout $\hat{y}_n = \hat{g}_\theta(\hat{y}_{n-1}, u_n)$ gen\"ugt der Fehler $e_n = \abs{\hat{y}_n - y_n}$ der Absch\"atzung
\begin{equation}
  e_n \le L_{\mathrm{r}}\, e_{n-1} + \delta
  \implies e_n \le L_{\mathrm{r}}^n e_0 + \delta \sum_{k=0}^{n-1} L_{\mathrm{r}}^k
  = \begin{cases}
    L_{\mathrm{r}}^n e_0 + \delta\,\dfrac{L_{\mathrm{r}}^n - 1}{L_{\mathrm{r}} - 1}, & L_{\mathrm{r}} \neq 1,\\[8pt]
    e_0 + n\,\delta, & L_{\mathrm{r}} = 1.
  \end{cases}
  \label{eq:III_7_rollout_bound}
\end{equation}
\end{satzbox}
```

