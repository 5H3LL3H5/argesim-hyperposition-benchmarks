# Mathematical Prerequisites: III_9

## Prerequisite Block 1
```latex
\begin{satzbox}[OOD-Informationsschranke und orthogonale Modenprojektion]
\label{satz:III_9_ood_bounds}
\begin{enumerate}[label=\alph*)]
  \item \textbf{Parameterwechsel ohne Kennzeichnung:} Erh\"alt ein deterministisches Modell $f(x)$ bei zwei verschiedenen physikalischen Parametern $\mu_1 \neq \mu_2$ denselben Eingang $x$, so erf\"ullt jeder Pr\"adiktor nach der Dreiecksungleichung die unvermeidbare Worst-Case-Schranke
  \begin{equation}
    \max_{i \in \{1, 2\}} \norm{f(x) - \opG_{\mu_i}(x)} \ge \frac{1}{2}\norm{\opG_{\mu_1}(x) - \opG_{\mu_2}(x)}.
    \label{eq:III_9_info_bound}
  \end{equation}
  \item \textbf{Orthogonale Unterrauml\"ucke:} Zerlegen wir ein unbekanntes Ziel $y \neq 0$ gem\"a{\ss} $y = y_\parallel + y_\perp$ orthogonal in einen auf dem Trainingsunterraum $\mathcal{S}$ liegenden Anteil $y_\parallel$ und ein orthogonales Komplement $y_\perp \perp \mathcal{S}$, dann gilt f\"ur jeden auf $\mathcal{S}$ arbeitenden Projektor $\widehat{y} \in \mathcal{S}$:
  \begin{equation}
    \frac{\normt{\widehat{y} - y}{2}}{\normt{y}{2}}
    = \frac{\sqrt{\normt{\widehat{y} - y_\parallel}{2}^2 + \normt{y_\perp}{2}^2}}{\sqrt{\normt{y_\parallel}{2}^2 + \normt{y_\perp}{2}^2}}
    \ge \frac{\normt{y_\perp}{2}}{\normt{y}{2}}
    \label{eq:III_9_subspace_bound}
  \end{equation}
  (bei $y_\parallel = 0$ betr\"agt das Verh\"altnis also mindestens~$1$, und Gleichheit $1$ tritt genau dann ein, wenn $\widehat{y} = 0$).
\end{enumerate}
\end{satzbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Endliche Stichprobengarantie bei Austauschbarkeit]
\label{satz:III_9_conformal}
Sind die Kalibrierpaare $(X_1, Y_1), \dots, (X_n, Y_n)$ und der neue Testpunkt $(X_{n+1}, Y_{n+1})$ \emph{austauschbar} (insbesondere i.i.d.\ aus derselben gemeinsamen Verteilung von Parametern, Anfangszust\"anden und Rauschen nach fester Modell- und Hyperparameterwahl), dann erf\"ullt das mit derselben begrenzten Skala $\hat{\sigma}_{\mathrm{eff}}$ gebildete Vorhersageband $C(X_{n+1}) = [\hat{\mu}(X_{n+1}) - \conformalq\,\hat{\sigma}_{\mathrm{eff}}(X_{n+1}),\; \hat{\mu}(X_{n+1}) + \conformalq\,\hat{\sigma}_{\mathrm{eff}}(X_{n+1})]$:
\begin{equation}
  1 - \alpha \le \mathbb{P}\bigl(Y_{n+1} \in C(X_{n+1})\bigr) \le 1 - \alpha + \frac{1}{n + 1}
  \label{eq:III_9_conformal_cov}
\end{equation}
(die untere Schranke gilt allgemein; die obere Schranke gilt bei stetigen Scores ohne Bindungen; im \texttt{sample\_max}-Modus gilt $Y_{n+1} \in C(X_{n+1})$ simultan f\"ur alle $(\xi, c)$). Unter einer OOD-Verteilungsverschiebung kann die Austauschbarkeit verletzt sein --- die mathematische Garantie~\eqref{eq:III_9_conformal_cov} erlischt (auch wenn die empirische Abdeckung je nach Einzelfall nicht immer unter $1 - \alpha$ sinken muss).
\end{satzbox}
```

