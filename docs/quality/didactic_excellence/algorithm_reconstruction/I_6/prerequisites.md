# Mathematical Prerequisites: I_6

## Prerequisite Block 1
```latex
\begin{definitionbox}[Explizites $s$-stufiges Runge-Kutta-Verfahren und Butcher-Tableau]
\label{def:I_6_butcher}
Gegeben seien eine Knotenliste $\statevec{c} = (c_1, \dots, c_s)\transpose \in \R^s$, eine strikt untere Dreiecksmatrix $\mat{A} = (a_{ij}) \in \R^{s \times s}$ mit $a_{ij} = 0$ f\"ur $j \ge i$ sowie ein Gewichtsvektor $\statevec{b} = (b_1, \dots, b_s)\transpose \in \R^s$. Ein explizites $s$-stufiges Runge-Kutta-Verfahren berechnet aus $(t_n, \statevec{y}_n)$ und der Schrittweite $\hstep > 0$ nacheinander die Stufensteigungen
\begin{equation}
  \statevec{k}_i = \statevec{f}\!\left(t_n + c_i \hstep,\; \statevec{y}_n + \hstep \sum_{j=1}^{i-1} a_{ij} \statevec{k}_j\right),
  \qquad i = 1, \dots, s,
  \label{eq:I_6_rk_stages}
\end{equation}
und bildet daraus den neuen Endzustand
\begin{equation}
  \statevec{y}_{n+1} = \statevec{y}_n + \hstep \sum_{i=1}^{s} b_i \statevec{k}_i.
  \label{eq:I_6_rk_update}
\end{equation}
Die Koeffizienten werden kompakt im \emph{Butcher-Tableau} notiert:
\[
  \begin{array}{c|c}
    \statevec{c} & \mat{A} \\
    \hline
                & \statevec{b}\transpose
  \end{array}
  \qquad \text{mit der Zeilen\-summen\-bedingung} \qquad
  c_i = \sum_{j=1}^{i-1} a_{ij} \quad (i = 1, \dots, s).
\]
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{definitionbox}[FSAL-Eigenschaft (First Same As Last)]
\label{def:I_6_fsal}
Ein eingebettetes Runge-Kutta-Paar mit $c_s = 1$ erf\"ullt die \emph{FSAL-Eigenschaft} (\emph{First Same As Last}), wenn die letzte Zeile der Koeffizientenmatrix $\mat{A}$ mit dem Gewichtsvektor $\statevec{b}\transpose$ des fortgeschriebenen Verfahrens \"ubereinstimmt ($a_{sj} = b_j$ f\"ur $j < s$ und $b_s = 0$). Dann gilt f\"ur die letzte Stufensteigung
\[
  \statevec{k}_s = \statevec{f}\!\left(t_n + \hstep,\; \statevec{y}_n + \hstep \sum_{j=1}^{s-1} b_j \statevec{k}_j\right)
  = \statevec{f}(t_{n+1}, \statevec{y}_{n+1}).
\]
Wird der Schritt akzeptiert, ist $\statevec{k}_s$ identisch mit der ersten Stufe $\statevec{k}_1$ des n\"achsten Schritts.
\end{definitionbox}
```

## Prerequisite Block 3
```latex
\begin{definitionbox}[Komponentenweise Toleranzskala und Fehlerma{\ss}]
\label{def:I_6_error_norm}
Zu vorgegebenen positiven absoluten Toleranzen $\atol_i > 0$ ($i = 1, \dots, d$) und einer relativen Toleranz $\rtol \ge 0$ definieren wir die Skalierung jeder Komponente durch
\begin{equation}
  s_i = \atol_i + \rtol\,\max\bigl(\abs{y_{n,i}},\, \abs{y_{n+1,i}}\bigr) > 0,
  \qquad i = 1, \dots, d.
  \label{eq:I_6_scale}
\end{equation}
Das dimensionslose gewichtete quadratische Mittel (RMS-Fehlernorm) lautet
\begin{equation}
  E_n = \sqrt{\frac{1}{d}\sum_{i=1}^{d} \left(\frac{\delta_{n+1,i}}{s_i}\right)^2}.
  \label{eq:I_6_rms}
\end{equation}
Ein Schrittvorschlag wird genau dann akzeptiert, wenn $E_n \le 1$ gilt. Soll statt des Mittels ausnahmslos jede Einzelkomponente ihr Budget einhalten, w\"ahlt man entsprechend die Maximumsnorm $E_n^{(\infty)} = \max_{1 \le i \le d} \abs{\delta_{n+1,i}} / s_i$.
\end{definitionbox}
```

## Prerequisite Block 4
```latex
\begin{satzbox}[Ordnungsbedingungen expliziter Runge-Kutta-Verfahren bis Ordnung~3]
\label{satz:I_6_ordnung}
Ein explizites Runge-Kutta-Verfahren mit $c_i = \sum_{j<i} a_{ij}$ erreicht bei hinreichend glatter rechter Seite $\statevec{f}$ mindestens die Konsistenzordnung $p$ (lokaler Fehler $\bigO(\hstep^{p+1})$, globaler Fehler $\bigO(\hstep^p)$), wenn folgende algebraische Gleichungen erf\"ullt sind:
\begin{align*}
  p \ge 1:&\quad \sum_{i=1}^s b_i = 1, \\
  p \ge 2:&\quad \sum_{i=1}^s b_i c_i = \frac{1}{2}, \\
  p \ge 3:&\quad \sum_{i=1}^s b_i c_i^2 = \frac{1}{3} \qquad \text{und} \qquad \sum_{i=1}^s \sum_{j=1}^{i-1} b_i a_{ij} c_j = \frac{1}{6}.
\end{align*}
F\"ur Ordnung $p = 4$ kommen vier weitere Bedingungen (insgesamt $8$ Gleichungen) und f\"ur Ordnung $p = 5$ neun zus\"atzliche Bedingungen (insgesamt $17$ Gleichungen) hinzu.
\end{satzbox}
```

