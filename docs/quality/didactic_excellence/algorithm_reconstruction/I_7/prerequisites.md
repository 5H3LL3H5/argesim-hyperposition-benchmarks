# Mathematical Prerequisites: I_7

## Prerequisite Block 1
```latex
\begin{definitionbox}[Stabilit\"atsfunktion, Stabilit\"atsgebiet, A- und L-Stabilit\"at]
\label{def:I_7_stability}
F\"ur ein Einschrittverfahren, angewandt auf die skalare Dahlquist-Testgleichung $\tdot{y} = \lambda y$ mit $z = \hstep \lambda \in \Cset$, hei{\ss}t der Faktor $R(z)$ in $y_{n+1} = R(z)\,y_n$ die \emph{Stabilit\"atsfunktion} und
\[
  \mathcal{S} = \bigl\{ z \in \Cset \;:\; \abs{R(z)} \le 1 \bigr\}
\]
das \emph{Stabilit\"atsgebiet} des Verfahrens.
\begin{itemize}
  \item Das Verfahren hei{\ss}t \emph{A-stabil}, wenn die gesamte linke komplexe Halbebene $\Cset^- = \{z \in \Cset : \mathrm{Re}(z) \le 0\}$ in $\mathcal{S}$ liegt ($R(z)$ hat dort keine Pole und erf\"ullt $\abs{R(z)} \le 1$).
  \item Ein A-stabiles Verfahren hei{\ss}t \emph{L-stabil}, wenn zus\"atzlich die unendlich schnellen Moden vollst\"andig ged\"ampft werden:
  \[
    \lim_{\abs{z} \to \infty,\, \mathrm{Re}(z) \le 0} R(z) = 0.
  \]
  \item Ein Verfahren hei{\ss}t \emph{$A(\alpha)$-stabil} ($0 < \alpha \le \pi/2$), wenn der Sektor $\{z \in \Cset : \abs{\arg(-z)} \le \alpha\} \cup \{0\}$ in $\mathcal{S}$ liegt.
\end{itemize}
\end{definitionbox}
```

