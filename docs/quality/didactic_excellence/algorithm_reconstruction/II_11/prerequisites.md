# Mathematical Prerequisites: II_11

## Prerequisite Block 1
```latex
\begin{definitionbox}[D2Q9-Diskretisierung: Geschwindigkeitsvektoren, Gewichte und Gegenrichtungen]
\label{def:II_11_d2q9}
Das zweidimensionale Neun-Geschwindigkeits-Gitter (D2Q9) mit Einheitsschrittweite $\Delta x = \Delta t = 1$ (Gittergeschwindigkeit $c = \Delta x / \Delta t = 1$) besitzt die diskreten Geschwindigkeitsvektoren $\vec{c}_i = (c_{ix}, c_{iy})\transpose$, Gegenindizes $\bar{\imath}$ (mit $\vec{c}_{\bar{\imath}} = -\vec{c}_i$) und Isotropiegewichte $w_i$ f\"ur $i \in \{0,\dots,8\}$:
\begin{center}
\begin{tabular}{@{}ccccccccc@{}}
\toprule
$i$ & $c_{ix}$ & $c_{iy}$ & $|\vec{c}_i|^2$ & $\bar{\imath}$ & $w_i$ & Rolle \\
\midrule
$0$ & $0$  & $0$  & $0$ & $0$ & $4/9$  & Ruhepopulation \\
$1$ & $+1$ & $0$  & $1$ & $3$ & $1/9$  & Ost (orthogonal) \\
$2$ & $0$  & $+1$ & $1$ & $4$ & $1/9$  & Nord (orthogonal) \\
$3$ & $-1$ & $0$  & $1$ & $1$ & $1/9$  & West (orthogonal) \\
$4$ & $0$  & $-1$ & $1$ & $2$ & $1/9$  & S\"ud (orthogonal) \\
$5$ & $+1$ & $+1$ & $2$ & $7$ & $1/36$ & Nordost (diagonal) \\
$6$ & $-1$ & $+1$ & $2$ & $8$ & $1/36$ & Nordwest (diagonal) \\
$7$ & $-1$ & $-1$ & $2$ & $5$ & $1/36$ & S\"udwest (diagonal) \\
$8$ & $+1$ & $-1$ & $2$ & $6$ & $1/36$ & S\"udost (diagonal) \\
\bottomrule
\end{tabular}
\end{center}
Die Gitterschallgeschwindigkeit betr\"agt $\csound = 1/\sqrt{3}$, also $\csound^2 = 1/3$.
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Kollisionsinvarianz und exakte Navier-Stokes-Viskosit\"at]
\label{satz:II_11_chapman}
F\"ur das D2Q9-BGK-Gleichgewicht \glref{eq:II_11_feq} gelten die exakten Erhaltungseigenschaften
\begin{equation}
  \sum_{i=0}^{8} \feq{i}(\rho,\vec{u}) = \rho, \qquad
  \sum_{i=0}^{8} \feq{i}(\rho,\vec{u})\,c_{i\alpha} = \rho u_\alpha, \qquad
  \sum_{i=0}^{8} \feq{i}(\rho,\vec{u})\,c_{i\alpha}c_{i\beta}
  = \csound^2\rho\,\delta_{\alpha\beta} + \rho u_\alpha u_\beta.
  \label{eq:II_11_eq_moments}
\end{equation}
Im Kollisionsschritt
\begin{equation}
  \fpost{i}(\vec{x}, t) = f_i(\vec{x}, t) + \omega\bigl(\feq{i}(\rho, \vec{u}) - f_i(\vec{x}, t)\bigr),
  \qquad \omega = \frac{1}{\tauL},
  \label{eq:II_11_bgk_collision}
\end{equation}
bleiben Masse und Impuls punktweise exakt erhalten. Im Grenzfall kleiner Knudsen-Zahlen $\varepsilon \ll 1$ und kleiner Mach-Zahlen $\mathrm{Ma} \ll 1$ ergibt die Chapman-Enskog-Entwicklung die Navier-Stokes-Gleichungen mit der kinematischen Gitterviskosit\"at
\begin{equation}
  \nuL = \csound^2 \left(\tauL - \frac{1}{2}\right)\Delta t
       = \frac{1}{3}\left(\tauL - \frac{1}{2}\right)
       = \frac{1}{3}\left(\frac{1}{\omega} - \frac{1}{2}\right)
  \quad\text{(in Gittereinheiten $\Delta x = \Delta t = 1$)}.
  \label{eq:II_11_chapman_nu}
\end{equation}
\end{satzbox}
```

