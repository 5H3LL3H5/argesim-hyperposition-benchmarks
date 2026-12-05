# Blind Algorithm Specification: III_10
Source Chapter: book/canonical/band3/ch32_modellreduktion_zustandsschaetzung.tex
Blind textbook-only specification (external reference implementations withheld).

## Algorithm Block 1
```latex
\begin{algorithmus}[POD-Galerkin-ROM-Aufbau und Joseph-Kalman-Filter]
\label{alg:III_10_rom_kf}
\textbf{Teil~A (POD-Galerkin-ROM):}
\begin{enumerate}
  \item Erzeuge Trainings-Snapshots $\mat{X}$ des FOM unter repr\"asentativen Anregungen und ziehe ggf.\ das Trainingsmittel $\podmean$ ab.
  \item Berechne die SVD $\mat{X}_c = \mat{U}\mat{\Sigma}\mat{V}\transpose$ und w\"ahle den kleinsten Rang $r$ mit $\eta_r \ge 1 - \varepsilon_{\mathrm{POD}}$ (\glref{eq:III_10_energy}).
  \item Bilde $\mat{A}_r = \podbasis_r\transpose\mat{A}\podbasis_r$, $\mat{B}_r = \podbasis_r\transpose\mat{B}$, $\statevec{c}_r = \podbasis_r\transpose(\mat{A}\podmean + \statevec{c})$ und \"uberwache w\"ahrend der Integration das FOM-Residuum~\eqref{eq:III_10_fom_res}.
\end{enumerate}
\textbf{Teil~B (Joseph-Kalman-Sch\"atzer):}
\begin{enumerate}
  \item Pr\"ufe vorab die Beobachtbarkeit von $(\mat{A}, \mat{C})$ \"uber die PBH-Minimalsingul\"arwertprobe~\eqref{eq:III_10_pbh}.
  \item Berechne in jedem Takt Pr\"adiktion~\eqref{eq:III_10_kf_predict}, Gain via linearer Gleichung $\mat{S}_k\kalmanK_k\transpose = \mat{C}\covP_{k|k-1}$ (ohne explizite Matrixinverse!) und Joseph-Kovarianz~\eqref{eq:III_10_joseph} mit Symmetrisierung $\frac{1}{2}(\covP + \covP\transpose)$.
\end{enumerate}
\end{algorithmus}
```

