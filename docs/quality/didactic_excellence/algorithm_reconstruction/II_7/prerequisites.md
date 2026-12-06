# Mathematical Prerequisites: II_7

## Prerequisite Block 1
```latex
\begin{definitionbox}[QSS1-Quantisierer mit Hysterese]
\label{def:II_7_qss1}
Zu jedem Zustand $i \in \{1, \dots, d\}$ sei ein positives Quantum $\dq_i > 0$ (in der physikalischen Einheit von $x_i$) vorgegeben. Gestartet wird mit $\qstate{i}(\tzero) = x_i(\tzero)$. Solange $\abs{x_i(t) - \qstate{i}(t)} < \dq_i$ gilt, bleibt $\qstate{i}(t)$ unver\"andert. Sobald $\abs{x_i(t) - \qstate{i}(t)} = \dq_i$ an einem Ereigniszeitpunkt $t_k$ eintritt, wird die Meldung aktualisiert:
\[
  \qstate{i}(t_k^+) = x_i(t_k) = \qstate{i}(t_k^-) + \mathrm{sgn}(v_i)\,\dq_i.
\]
Bei konstanter Steigung $v_i \neq 0$ lautet der geplante n\"achste interne Meldetermin ausgehend vom aktuellen Zeitpunkt $t$:
\begin{equation}
  t_i^{\mathrm{next}} = t + \frac{\qstate{i}(t) + \mathrm{sgn}(v_i)\,\dq_i - x_i(t)}{v_i};
  \label{eq:II_7_qss1_next}
\end{equation}
f\"ur $v_i = 0$ gilt $t_i^{\mathrm{next}} = +\infty$.
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{satzbox}[Unzul\"assiger Zeno-Kollaps ohne Hysterese und $4/a$-Periode mit Hysterese]
\label{satz:II_7_hysterese_4a}
Gegeben sei der ged\"ampfte lineare Speicher $\tdot{y} = -a y$ mit $a > 0$ und zugeh\"origer QSS1-Gleichung $\tdot{x} = -a q$.
\begin{enumerate}[label=\alph*)]
  \item \textbf{Ohne Hysterese (Mid-Rise-Schwellenrundung an $x = 0$):} Nimmt die speicherlose Quantisiererfunktion auf $x > 0$ einen positiven Wert $q(0^+) > 0$ und auf $x < 0$ einen negativen Wert $q(0^-) < 0$ an, so zeigen die Ableitungen $\tdot{x}(0^+) = -a q(0^+) < 0$ und $\tdot{x}(0^-) = -a q(0^-) > 0$ auf beiden Seiten auf die Schaltfl\"ache $x = 0$ zu (Filippov-Gleitmodus, \volref[Kap.~I.9]{I}{ch:I_9}). Ein speicherloser Quantisierer f\"uhrt beim \"Uberschreiten der Schwelle unendlich viele Umschaltungen in null simulierter Zeit aus (illegitimes Zeno-Modell). (Bei einer \emph{Mid-Tread}-Rundung mit Nullzelle h\"alt die Bahn bei $q = 0$ zwar an, erzeugt aber bei St\"orungen um eine Zellgrenze $(k+1/2)\dq$ ebenfalls Nullzeit-Chattering, vgl.~\texttt{CQSS1} in \kapref{ch:II_8}.)
  \item \textbf{Mit Hysterese (\defref{def:II_7_qss1}):} Startet der symmetrische Zwei-Zustands-Zyklus bei $x(0) = q(0) = \pm\dq/2$ (oder erreicht $q$ exakt die Werte $\pm\dq/2$), so bleibt $\abs{x(t)} \le \dq$ f\"ur alle $t \ge 0$ beschr\"ankt und der Quantisierer erzeugt eine k\"unstliche Grenzschwingung zwischen $+\dq/2$ und $-\dq/2$ mit der exakten, von $\dq$ unabh\"angigen Periodendauer
  \begin{equation}
    \qssperiod = \frac{4}{a}.
    \label{eq:II_7_4a_period}
  \end{equation}
  Erreicht $q$ allgemeiner im Band $[-\dq, +\dq]$ einen asymmetrischen Wert $q_+ = r\,\dq$ ($0 < r < 1$) bzw.\ $q_- = (r - 1)\dq$, so betr\"agt die exakte Grenzzyklus-Periode
  \[
    \qssperiod(r) = \frac{1}{a}\left(\frac{1}{r} + \frac{1}{1-r}\right) = \frac{1}{a\,r(1-r)} \ge \frac{4}{a},
  \]
  mit Gleichheit genau f\"ur den symmetrischen Fall $r = 1/2$ (z.\,B.\ liefert $r = 0{,}25$ die Periode $16/(3a) \neq 4/a$); f\"allt $q$ hingegen exakt auf $q = 0$, ruht das System wegen $\tdot{x} = 0$ dauerhaft ohne Schwingung.
\end{enumerate}
\end{satzbox}
```

## Prerequisite Block 3
```latex
\begin{satzbox}[Globale QSS-Fehlerschranke f\"ur exponentiell stabile lineare Systeme]
\label{satz:II_7_global_error}
Es gelte f\"ur alle $t \ge 0$, dass die Quantisierungsabweichung $\statevec{\delta}(t) = \statevec{q}(t) - \statevec{x}(t)$ durch $\norm{\statevec{\delta}(t)} \le \dq$ beschr\"ankt bleibt.
\begin{enumerate}[label=\alph*)]
  \item \textbf{Skalarer Speicher ($\tdot{y} = -ay + u(t)$, $\tdot{x} = -aq + u(t)$, $a > 0$):} F\"ur $e = x - y$ gilt
  \begin{equation}
    \abs{e(t)} \le \mathrm{e}^{-at}\abs{e(0)} + \dq\,\bigl(1 - \mathrm{e}^{-at}\bigr).
    \label{eq:II_7_err_scalar}
  \end{equation}
  \item \textbf{Gekoppeltes lineares System ($\tdot{\statevec{y}} = \mat{A}\statevec{y} + \statevec{u}(t)$, $\tdot{\statevec{x}} = \mat{A}\statevec{q} + \statevec{u}(t)$):} Gilt in derselben induzierten Norm $\norm{\mathrm{e}^{\mat{A}t}} \le M\,\mathrm{e}^{-\gamma t}$ mit $\gamma > 0$ und $M \ge 1$, so folgt
  \begin{equation}
    \norm{\statevec{e}(t)} \le M\,\mathrm{e}^{-\gamma t}\norm{\statevec{e}(0)} + \frac{M\,\norm{\mat{A}}\,\dq}{\gamma}\,\bigl(1 - \mathrm{e}^{-\gamma t}\bigr).
    \label{eq:II_7_err_vector}
  \end{equation}
\end{enumerate}
\end{satzbox}
```

