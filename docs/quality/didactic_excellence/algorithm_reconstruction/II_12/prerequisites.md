# Mathematical Prerequisites: II_12

## Prerequisite Block 1
```latex
\begin{definitionbox}[AoS- und SoA-Indizierung f\"ur D2Q9-Felder]
\label{def:II_12_aos_soa}
F\"ur ein zweidimensionales Gitter der Ausdehnung $N_x \times N_y$ mit $q = 9$ Populationen pro Gitterzelle unterscheiden sich die linearen Speicherindizes wie folgt:
\begin{align}
  \mathrm{idx}_{\mathrm{AoS}}(x, y, k) &= \bigl(y \cdot N_x + x\bigr) \cdot 9 + k,
  \label{eq:II_12_idx_aos} \\
  \mathrm{idx}_{\mathrm{SoA}}(x, y, k) &= k \cdot (N_x N_y) + \bigl(y \cdot N_x + x\bigr).
  \label{eq:II_12_idx_soa}
\end{align}
Im AoS-Layout betr\"agt der Schrittabstand (Stride) zwischen benachbarten Zellen f\"ur feste Richtung $k$ exakt $9$ Elemente ($72\,\mathrm{Byte}$), im SoA-Layout exakt $1$ Element ($8\,\mathrm{Byte}$).
\end{definitionbox}
```

## Prerequisite Block 2
```latex
\begin{definitionbox}[Strong Scaling, Weak Scaling, Speedup und Effizienz]
\label{def:II_12_scaling}
Sei $\Tser = T(1, N)$ die gemessene Laufzeit auf $p = 1$ Worker f\"ur Problemgr\"o{\ss}e $N$ und $\Tpar(p, N_{\mathrm{run}})$ die Laufzeit auf $p$ Workern. Man unterscheidet zwei Skalierungsprotokolle:
\begin{itemize}
  \item \textbf{Strong Scaling} ($N_{\mathrm{run}} = N$ konstant, feste Gesamtarbeit):
  \begin{equation}
    S_{\mathrm{strong}}(p) = \frac{T(1, N)}{T(p, N)}, \qquad
    E_{\mathrm{strong}}(p) = \frac{S_{\mathrm{strong}}(p)}{p}.
    \label{eq:II_12_strong}
  \end{equation}
  \item \textbf{Weak Scaling} ($N_{\mathrm{run}} = p \cdot N_0$ proportional zu $p$, feste Arbeit pro Worker):
  \begin{equation}
    S_{\mathrm{weak}}(p) = p \cdot \frac{T(1, N_0)}{T(p, p N_0)}, \qquad
    E_{\mathrm{weak}}(p) = \frac{T(1, N_0)}{T(p, p N_0)}.
    \label{eq:II_12_weak}
  \end{equation}
\end{itemize}
Ist $\Speedup(p) < 1$ bei Strong Scaling (bzw.\ $T(p, pN_0) > p\,T(1, N_0)$ bei Weak Scaling), spricht man von \textbf{negativem Speedup}.
\end{definitionbox}
```

## Prerequisite Block 3
```latex
\begin{satzbox}[Amdahl (1967), Gustafson (1988) und Karp-Flatt-Metrik (1990)]
\label{satz:II_12_karp_flatt}
Bezeichnet $f_s \in [0, 1]$ den streng seriellen Programmanteil bei fester Gesamtproblemgr\"o{\ss}e, $T_{\mathrm{ovh}}(p)$ den Synchronisations-/Kommunikations-Overhead und $\alpha = f_s$ den seriellen Zeitanteil der parallelen Ausf\"uhrung auf skaliertem Problem, gelten nach Amdahl~\cite{amdahl1967law} und Gustafson~\cite{gustafson1988reevaluating}:
\begin{align}
  \text{Amdahl (Strong):}\qquad
  S_{\mathrm{Amdahl}}(p) &= \frac{1}{f_s + \frac{1 - f_s}{p} + \frac{T_{\mathrm{ovh}}(p)}{T(1)}} \le \frac{1}{f_s},
  \label{eq:II_12_amdahl} \\
  \text{Gustafson (Weak):}\qquad
  S_{\mathrm{Gustafson}}(p) &= p - \alpha(p - 1) = (1 - \alpha)p + \alpha.
  \label{eq:II_12_gustafson}
\end{align}
Um den tats\"achlichen seriellen/Overhead-Anteil aus gemessenen Speedups $S(p)$ sichtbar zu machen, definierte Karp und Flatt~\cite{karp1990measuring} die \emph{experimentell bestimmte serielle Fraktion} $\karpflatt$:
\begin{equation}
  \karpflatt(p) = \frac{\frac{1}{S_{\mathrm{strong}}(p)} - \frac{1}{p}}{1 - \frac{1}{p}}
  = \frac{\frac{1}{E_{\mathrm{strong}}(p)} - 1}{p - 1}
  \qquad (p > 1).
  \label{eq:II_12_karp_flatt}
\end{equation}
F\"ur das Weak-Scaling-Protokoll im Projektmodul \texttt{compute\_scaling\_metrics} lautet das analoge Effizienzma{\ss} $f_e^{\mathrm{weak}}(p) = \frac{1/E_{\mathrm{weak}}(p) - 1}{p - 1}$.
\end{satzbox}
```

