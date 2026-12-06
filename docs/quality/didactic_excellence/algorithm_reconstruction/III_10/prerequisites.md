# Mathematical Prerequisites: III_10

## Prerequisite Block 1
```latex
\begin{satzbox}[Eckart--Young--Mirsky-Optimalit\"at der POD-Basis]
\label{satz:III_10_eckart_young}
Unter allen Matrizen $\mat{W} \in \R^{n \times r}$ mit orthonormalen Spalten ($\mat{W}\transpose\mat{W} = \eye_r$) minimiert die abgeschnittene SVD-Basis $\podbasis_r = \mat{U}_{:, 1:r}$ den gesamten quadrierten Rekonstruktionsfehler \"uber alle Snapshots in der Frobenius-Norm \cite{eckart1936approximation}:
\begin{equation}
  \min_{\mat{W}\transpose\mat{W}=\eye_r} \normt{\mat{X}_c - \mat{W}\mat{W}\transpose\mat{X}_c}{F}^2
  = \normt{\mat{X}_c - \podbasis_r\podbasis_r\transpose\mat{X}_c}{F}^2
  = \sum_{k=r+1}^{p} \singval_k^2.
  \label{eq:III_10_eym}
\end{equation}
Der beibehaltene relative Energieanteil des Rangs $r$ betr\"agt entsprechend
\begin{equation}
  \eta_r = \frac{\sum_{k=1}^{r} \singval_k^2}{\sum_{k=1}^{p} \singval_k^2}.
  \label{eq:III_10_energy}
\end{equation}
\end{satzbox}
```

