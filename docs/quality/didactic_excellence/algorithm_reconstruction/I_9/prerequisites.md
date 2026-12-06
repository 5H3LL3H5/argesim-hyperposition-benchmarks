# Mathematical Prerequisites: I_9

## Prerequisite Block 1
```latex
\begin{definitionbox}[Hybrides dynamisches System (St\"uckweise glattes Modell)]
\label{def:I_9_hybrid}
Ein hybrides System besteht aus einer endlichen Menge diskreter Modi $\sigma \in \Sigma$, einem kontinuierlichen Zustandsvektor $\statevec{x}(t) \in \R^{d_\sigma}$ sowie f\"ur jeden Modus:
\begin{enumerate}
  \item einem glatten Vektorfeld $\tdot{\statevec{x}} = \statevec{f}_\sigma(t, \statevec{x})$ auf einer zul\"assigen Teilmenge des Zustandsraums,
  \item einer Liste aktiver \emph{W\"achterfunktionen} (\emph{Guards}) $g_{\sigma \to \sigma'}(t, \statevec{x}) \in \R$ mit vorgeschriebener Durchtrittsrichtung ($-1$ fallend, $+1$ steigend, $0$ beidseitig),
  \item und f\"ur jeden ausgel\"osten \"Ubergang einer \emph{Reset-Abbildung} $\statevec{x}^+ = \statevec{R}_{\sigma \to \sigma'}(t_*, \statevec{x}^-)$ sowie dem Zielmodus $\sigma'$.
\end{enumerate}
Hierbei bezeichnen $\statevec{x}^-$ und $\statevec{x}^+$ den linksseitigen bzw.\ rechtsseitigen Grenzwert zur exakt selben Ereigniszeit $t_*$.
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Herleitung der Saltationsmatrix $\mat{S}$]
\label{satz:I_9_saltation}
Am nominellen transversalen Ereignis $(t_*, \statevec{x}^-)$ seien $g$, $\statevec{R}$ sowie die einseitigen Felder $\statevec{f}^- = \statevec{f}_{\sigma}(t_*, \statevec{x}^-)$ und $\statevec{f}^+ = \statevec{f}_{\sigma'}(t_*, \statevec{x}^+)$ stetig differenzierbar, mit $\statevec{n} := \nabla_{\statevec{x}} g(t_*, \statevec{x}^-)$ und der Durchtrittsrate $d := \partial_t g(t_*, \statevec{x}^-) + \statevec{n}\transpose \statevec{f}^- \neq 0$. Dann bildet die Saltationsmatrix eine infinitesimale St\"orung $\delta\statevec{x}^-$ vor dem Sprung auf die St\"orung $\delta\statevec{x}^+$ bei gemeinsamer Uhrzeit $t_*$ nach dem Sprung ab durch:
\begin{equation}
  \mat{S} = D_{\statevec{x}}\statevec{R} + \frac{\bigl(\statevec{f}^+ - D_{\statevec{x}}\statevec{R}\,\statevec{f}^- - \partial_t \statevec{R}\bigr)\,\statevec{n}\transpose}{\partial_t g + \statevec{n}\transpose \statevec{f}^-}.
  \label{eq:I_9_saltation}
\end{equation}
\end{satzbox}
```

