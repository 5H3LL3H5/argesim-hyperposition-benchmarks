# Mathematical Prerequisites: II_2

## Prerequisite Block 1
```latex
\begin{satzbox}[Aufwandsersparnis und Invarianz der FSAL-Eigenschaft]
\label{satz:II_2_fsal}
F\"ur ein $s$-stufiges FSAL-Verfahren sinkt die Zahl der Funktionsauswertungen \"uber $N$ ununterbrochene, akzeptierte Schritte ohne Fehlversuch von $sN$ auf $1 + (s - 1)N$:
\begin{itemize}
  \item \texttt{BS3(2)} ($s = 4$): $1 + 3N$ statt $4N$ Auswertungen (asymptotisch $25\,\%$ Ersparnis);
  \item \texttt{DP5(4)} ($s = 7$): $1 + 6N$ statt $7N$ Auswertungen (asymptotisch $1/7 \approx 14{,}3\,\%$ Ersparnis).
\end{itemize}
Bei einer \textbf{Schrittablehnung} bleiben $(t_n, \statevec{y}_n)$ und der zwischengespeicherte Wert $\statevec{k}_1$ unver\"andert g\"ultig (sofern $\statevec{f}$ den zustandslosen Vertrag aus \kapref{ch:II_1} erf\"ullt). Erst ein Modus- oder Parameterwechsel am Ereignis entwertet den FSAL-Puffer und erzwingt eine Neuauswertung von $\statevec{k}_1$ im neuen Vektorfeld.
\end{satzbox}
```

